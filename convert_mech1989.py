import os
import glob
import math
import struct
import zipfile
from pygltflib import GLTF2, Scene, Node, Mesh, Primitive, Attributes, Buffer, BufferView, Accessor, Asset

EGA_PALETTE = [
    (0,0,0), (0,0,170), (0,170,0), (0,170,170),
    (170,0,0), (170,0,170), (170,85,0), (170,170,170),
    (85,85,85), (85,85,255), (85,255,85), (85,255,255),
    (255,85,85), (255,85,255), (255,255,85), (255,255,255)
]

def unpack_dynamix(buf):
    if len(buf) < 5:
        return buf
    ctype = buf[0]
    exp_size = struct.unpack("<I", buf[1:5])[0]
    if ctype not in (0, 1, 2) or exp_size == 0 or exp_size > 64 * 1024 * 1024:
        return buf
    payload = buf[5:]
    if ctype == 0:
        return payload[:exp_size]
    elif ctype == 1:
        out = bytearray()
        i = 0
        while i < len(payload) and len(out) < exp_size:
            ctrl = payload[i]; i += 1
            if ctrl & 0x80:
                cnt = (ctrl & 0x7F) + 1
                if i < len(payload):
                    out.extend([payload[i]] * cnt); i += 1
            else:
                cnt = ctrl + 1
                out.extend(payload[i:i+cnt]); i += cnt
        return bytes(out[:exp_size])
    elif ctype == 2:
        out = bytearray()
        nbits = 9
        next_code = 258
        dictionary = {i: bytes([i]) for i in range(256)}
        bit_buf = 0
        bits_in_buf = 0
        byte_idx = 0
        prev_entry = None
        while len(out) < exp_size:
            while bits_in_buf < nbits and byte_idx < len(payload):
                bit_buf |= payload[byte_idx] << bits_in_buf
                bits_in_buf += 8
                byte_idx += 1
            if bits_in_buf < nbits:
                break
            code = bit_buf & ((1 << nbits) - 1)
            bit_buf >>= nbits
            bits_in_buf -= nbits
            if code == 256:
                nbits = 9
                next_code = 258
                dictionary = {i: bytes([i]) for i in range(256)}
                prev_entry = None
                continue
            if code == 257:
                break
            if code in dictionary:
                entry = dictionary[code]
            elif code == next_code and prev_entry is not None:
                entry = prev_entry + prev_entry[:1]
            else:
                break
            out.extend(entry)
            if prev_entry is not None and next_code < 4096:
                dictionary[next_code] = prev_entry + entry[:1]
                next_code += 1
                if next_code >= (1 << nbits) and nbits < 12:
                    nbits += 1
            prev_entry = entry
        return bytes(out[:exp_size])
    return buf

def make_rod_mesh(p0, p1, radius=0.025):
    ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
    length = math.sqrt(ux*ux + uy*uy + uz*uz)
    if length < 1e-6:
        return list(), list()
    dx, dy, dz = ux/length, uy/length, uz/length
    ax, ay, az = (0.0, 1.0, 0.0) if abs(dy) < 0.9 else (1.0, 0.0, 0.0)
    vx, vy, vz = dy*az - dz*ay, dz*ax - dx*az, dx*ay - dy*ax
    vl = math.sqrt(vx*vx + vy*vy + vz*vz)
    vx, vy, vz = (vx/vl)*radius, (vy/vl)*radius, (vz/vl)*radius
    wx, wy, wz = (dy*vz - dz*vy), (dz*vx - dx*vz), (dx*vy - dy*vx)
    offs = [
        ( vx+wx,  vy+wy,  vz+wz),
        (-vx+wx, -vy+wy, -vz+wz),
        (-vx-wx, -vy-wy, -vz-wz),
        ( vx-wx,  vy-wy,  vz-wz),
    ]
    verts = [[p0[0]+ox, p0[1]+oy, p0[2]+oz] for ox, oy, oz in offs] + \
            [[p1[0]+ox, p1[1]+oy, p1[2]+oz] for ox, oy, oz in offs]
    quads = [[0,3,2,1], [4,5,6,7], [0,1,5,4], [1,2,6,5], [2,3,7,6], [3,0,4,7]]
    return verts, quads

def parse_tbl_records(raw_data):
    data = unpack_dynamix(raw_data)
    if len(data) < 4:
        return list()
    first_off = struct.unpack("<H", data[0:2])[0]
    num_entries = first_off // 4
    if num_entries == 0 or num_entries * 4 > len(data):
        return list()
    records = list()
    for idx in range(num_entries):
        off, seg = struct.unpack("<HH", data[idx*4:(idx+1)*4])
        base = seg * 16 + off
        if base + 8 > len(data):
            records.append(None)
            continue
        cmd_ptr = struct.unpack("<H", data[base:base+2])[0]
        vtx_ptr = struct.unpack("<H", data[base+2:base+4])[0]
        vtx_cnt = struct.unpack("<H", data[base+4:base+6])[0]
        vtx_abs = seg * 16 + vtx_ptr
        cmd_abs = seg * 16 + cmd_ptr
        if vtx_cnt == 0 or vtx_abs + vtx_cnt * 6 > len(data) or cmd_abs + 8 > len(data):
            records.append(None)
            continue
        vertices = list()
        for vi in range(vtx_cnt):
            vx, vy, vz = struct.unpack("<hhh", data[vtx_abs+vi*6:vtx_abs+(vi+1)*6])
            vertices.append([vx / 64.0, -vy / 64.0, vz / 64.0])
        prim_cnt = struct.unpack("<H", data[cmd_abs+2:cmd_abs+4])[0]
        desc_ptr = struct.unpack("<H", data[cmd_abs+4:cmd_abs+6])[0]
        desc_abs = seg * 16 + desc_ptr
        faces = list()
        for pi in range(prim_cnt):
            d = desc_abs + pi * 8
            if d + 8 > len(data):
                break
            opcode = data[d]
            shade = data[d+1] & 0x0F
            rgb = EGA_PALETTE[shade]
            idx_off = struct.unpack("<H", data[d+6:d+8])[0]
            q = seg * 16 + idx_off
            raw_idx = list()
            while q < len(data) and data[q] != 0xFF:
                raw_idx.append(data[q])
                q += 1
            valid = [i & 0x7F for i in raw_idx if (i & 0x7F) < len(vertices)]
            if (opcode == 0x80 or len(valid) == 2) and len(valid) >= 2:
                for li in range(len(valid) - 1):
                    rv, rq = make_rod_mesh(vertices[valid[li]], vertices[valid[li+1]], 0.025)
                    bi = len(vertices)
                    vertices.extend(rv)
                    for qf in rq:
                        faces.append(([bi + qi for qi in qf], rgb))
            elif len(valid) >= 3:
                faces.append((valid, rgb))
        records.append((vertices, faces))
    return records

def write_stl(path, triangles):
    with open(path, "wb") as f:
        f.write(b"MechWarrior 1989 3D STL".ljust(80, b"\x00"))
        f.write(struct.pack("<I", len(triangles)))
        for p0, p1, p2 in triangles:
            ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
            vx, vy, vz = p2[0]-p0[0], p2[1]-p0[1], p2[2]-p0[2]
            nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
            nl = math.sqrt(nx*nx + ny*ny + nz*nz)
            if nl > 1e-8:
                nx, ny, nz = nx/nl, ny/nl, nz/nl
            f.write(struct.pack("<3f3f3f3fH", nx, ny, nz, *p0, *p1, *p2, 0))

def write_glb(path, part_meshes):
    gltf = GLTF2(asset=Asset(version="2.0"), scenes=[Scene(nodes=list())], nodes=list(), meshes=list(), buffers=list(), bufferViews=list(), accessors=list())
    bin_data = bytearray()
    for name, tris_with_col in part_meshes:
        if not tris_with_col:
            continue
        pos_bytes = bytearray()
        col_bytes = bytearray()
        min_p = [1e9, 1e9, 1e9]
        max_p = [-1e9, -1e9, -1e9]
        for (p0, p1, p2), (r, g, b) in tris_with_col:
            for p in (p0, p1, p2):
                pos_bytes.extend(struct.pack("<3f", *p))
                col_bytes.extend(struct.pack("<3f", r/255.0, g/255.0, b/255.0))
                for k in range(3):
                    min_p[k] = min(min_p[k], p[k])
                    max_p[k] = max(max_p[k], p[k])
        v_count = len(tris_with_col) * 3
        pos_off = len(bin_data); bin_data.extend(pos_bytes)
        col_off = len(bin_data); bin_data.extend(col_bytes)
        bv_pos = len(gltf.bufferViews); gltf.bufferViews.append(BufferView(buffer=0, byteOffset=pos_off, byteLength=len(pos_bytes), target=34962))
        bv_col = len(gltf.bufferViews); gltf.bufferViews.append(BufferView(buffer=0, byteOffset=col_off, byteLength=len(col_bytes), target=34962))
        acc_pos = len(gltf.accessors); gltf.accessors.append(Accessor(bufferView=bv_pos, componentType=5126, count=v_count, type="VEC3", min=min_p, max=max_p))
        acc_col = len(gltf.accessors); gltf.accessors.append(Accessor(bufferView=bv_col, componentType=5126, count=v_count, type="VEC3"))
        m_idx = len(gltf.meshes); gltf.meshes.append(Mesh(name=name, primitives=[Primitive(attributes=Attributes(POSITION=acc_pos, COLOR_0=acc_col))]))
        n_idx = len(gltf.nodes); gltf.nodes.append(Node(name=name, mesh=m_idx))
        gltf.scenes[0].nodes.append(n_idx)
    if not bin_data:
        return
    while len(bin_data) % 4 != 0:
        bin_data.append(0)
    gltf.buffers.append(Buffer(byteLength=len(bin_data)))
    gltf.set_binary_buffer(bytes(bin_data))
    gltf.save(path)

def main():
    search_roots = [
        os.path.expanduser('~/storage/downloads'),
        os.path.expanduser('~/storage/shared'),
        os.path.expanduser('~/literate-octo-robot'),
    ]
    out_dir = os.path.expanduser('~/storage/downloads/MechWarrior_1989_3D_Output')
    os.makedirs(out_dir, exist_ok=True)

    extract_dir = os.path.join(out_dir, 'extracted_source')
    for root in search_roots:
        if not os.path.exists(root): continue
        for zpath in glob.glob(os.path.join(root, '**/*.[zZ][iI][pP]'), recursive=True):
            if 'MechWarrior_1989_3D_Output' in zpath: continue
            try:
                with zipfile.ZipFile(zpath, 'r') as zf:
                    if any(n.lower().endswith('.tbl') for n in zf.namelist()):
                        os.makedirs(extract_dir, exist_ok=True)
                        zf.extractall(extract_dir)
            except Exception:
                pass

    tbl_files = dict()
    for root in search_roots:
        if not os.path.exists(root): continue
        for p in glob.glob(os.path.join(root, '**/*.[tT][bB][lL]'), recursive=True):
            name = os.path.basename(p).upper()
            if name not in tbl_files:
                tbl_files[name] = p

    if not tbl_files:
        print("エラー: .TBL ファイルが見つかりませんでした。")
        return

    print(f"検出した .TBL ({len(tbl_files)}件): {', '.join(sorted(tbl_files.keys()))}")
    for name, path in sorted(tbl_files.items()):
        base = os.path.splitext(name)[0]
        with open(path, "rb") as f:
            records = parse_tbl_records(f.read())
        valid_recs = [r for r in records if r and r[1]]
        if not valid_recs:
            continue
        mech_dir = os.path.join(out_dir, base)
        os.makedirs(mech_dir, exist_ok=True)
        all_tris = list()
        part_meshes = list()
        for ri, rec in enumerate(records):
            if not rec or not rec[1]:
                continue
            verts, faces = rec
            rec_tris = list()
            rec_tris_col = list()
            for face_idx, rgb in faces:
                for k in range(1, len(face_idx) - 1):
                    tri = (verts[face_idx[0]], verts[face_idx[k]], verts[face_idx[k+1]])
                    rec_tris.append(tri)
                    rec_tris_col.append((tri, rgb))
            if rec_tris:
                write_stl(os.path.join(mech_dir, f"{base}_part_{ri:02d}.stl"), rec_tris)
                all_tris.extend(rec_tris)
                part_meshes.append((f"{base}_part_{ri:02d}", rec_tris_col))
        if all_tris:
            write_stl(os.path.join(mech_dir, f"{base}_FULL.stl"), all_tris)
            write_glb(os.path.join(mech_dir, f"{base}_FULL.glb"), part_meshes)
            print(f"出力完了: {base} ({len(all_tris)} 三角形ポリゴン / アンテナ立体化済み)")

if __name__ == "__main__":
    main()
