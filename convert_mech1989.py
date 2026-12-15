import os
import sys
import glob
import math
import struct
import zipfile
from pathlib import Path
from pygltflib import GLTF2, Scene, Node, Mesh, Primitive, Attributes, Buffer, BufferView, Accessor, Asset

sys.path.insert(0, os.path.expanduser("~/literate-octo-robot/Mech1989-Recoded-main/tools/mech89GL_viewer"))
from mw1989_runtime_shape import parse_runtime_records, iter_runtime_primitives


# パーツ状態指定: ok(元色), warn(黄), crit(赤), lost(部位破壊・腕もぎ消滅)
PART_NAMES = ["RightArm", "LeftArm", "RightLeg", "LeftLeg", "Torso", "Head"]
DAMAGE_TINTS = {
    "warn": (255, 255, 85),  # EGA黄（中破）
    "crit": (255, 50, 50),   # EGA赤（大破）
}

def parse_damage_args():
    # 例: python3 convert_mech1989.py --damage RightArm=lost,LeftArm=crit,Torso=warn
    states = {name: "ok" for name in PART_NAMES}
    if "--damage" in sys.argv:
        idx = sys.argv.index("--damage")
        if idx + 1 < len(sys.argv):
            for item in sys.argv[idx + 1].split(","):
                if "=" in item:
                    k, v = item.strip().split("=", 1)
                    if k in states and v in ("ok", "warn", "crit", "lost"):
                        states[k] = v
    return states

EGA_PALETTE = [
    (0,0,0), (0,0,170), (0,170,0), (0,170,170),
    (170,0,0), (170,0,170), (170,85,0), (170,170,170),
    (85,85,85), (85,85,255), (85,255,85), (85,255,255),
    (255,85,85), (255,85,255), (255,255,85), (255,255,255)
]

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
        pos_bytes, col_bytes = bytearray(), bytearray()
        min_p, max_p = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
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
    gltf.set_binary_blob(bytes(bin_data))
    gltf.save(path)

def get_rgb(prim):
    sb = getattr(prim, "shade_bytes", None)
    if sb and len(sb) > 0:
        return EGA_PALETTE[sb[0] & 0x0F]
    sh = getattr(prim, "shade", None)
    if isinstance(sh, int):
        return EGA_PALETTE[sh & 0x0F]
    return EGA_PALETTE[7]

def main():
    search_roots = [
        os.path.expanduser("/sdcard/Download"),
        os.path.expanduser("~/storage/shared"),
        os.path.expanduser("~/literate-octo-robot"),
    ]
    out_dir = os.path.expanduser("/sdcard/Download/MechWarrior_1989_3D_Output")
    os.makedirs(out_dir, exist_ok=True)

    extract_dir = os.path.join(out_dir, "extracted_source")
    for root in search_roots:
        if not os.path.exists(root): continue
        for zpath in glob.glob(os.path.join(root, "**/*.[zZ][iI][pP]"), recursive=True):
            if "MechWarrior_1989_3D_Output" in zpath: continue
            try:
                with zipfile.ZipFile(zpath, "r") as zf:
                    if any(n.lower().endswith(".tbl") for n in zf.namelist()):
                        os.makedirs(extract_dir, exist_ok=True)
                        zf.extractall(extract_dir)
            except Exception:
                pass

    tbl_files = dict()
    for root in search_roots:
        if not os.path.exists(root): continue
        for p in glob.glob(os.path.join(root, "**/*.[tT][bB][lL]"), recursive=True):
            name = os.path.basename(p).upper()
            if name not in tbl_files:
                tbl_files[name] = p

    if not tbl_files:
        print("エラー: .TBL ファイルが見つかりませんでした。")
        return

    print(f"検出した .TBL ({len(tbl_files)}件): {', '.join(sorted(tbl_files.keys()))}")
    for name, path in sorted(tbl_files.items()):
        base = os.path.splitext(name)[0]
        try:
            records = parse_runtime_records(Path(path))
        except Exception as e:
            print(f"スキップ ({base}): {e}")
            continue
        mech_dir = os.path.join(out_dir, base)
        os.makedirs(mech_dir, exist_ok=True)
        all_tris, part_meshes = list(), list()
        dmg_states = parse_damage_args()
        is_damaged_mode = any(v != "ok" for v in dmg_states.values())
        suffix = "_DAMAGED" if is_damaged_mode else "_FULL"
        for ri, rec in enumerate(records[:6]):
            part_label = PART_NAMES[ri] if ri < len(PART_NAMES) else f"Part{ri}"
            p_state = dmg_states.get(part_label, "ok")
            if p_state == "lost":
                continue  # 部位破壊（腕もぎ・脚もぎ）：3Dメッシュから除外
            if not getattr(rec, "vertices", None):
                continue
            verts = [[float(getattr(v, "x", v[0])) / 64.0, -float(getattr(v, "y", v[1])) / 64.0, float(getattr(v, "z", v[2])) / 64.0] for v in rec.vertices]
            rec_tris, rec_tris_col = list(), list()
            for prim, idxs in iter_runtime_primitives(rec, index_mode="auto"):
                if len(idxs) < 2:
                    continue
                kind = getattr(prim, "kind", "")
                rgb = DAMAGE_TINTS[p_state] if p_state in DAMAGE_TINTS else get_rgb(prim)
                if kind == "line":
                    for li in range(len(idxs) - 1):
                        rv, rq = make_rod_mesh(verts[idxs[li]], verts[idxs[li+1]], 0.04)
                        bi = len(verts)
                        verts.extend(rv)
                        for qf in rq:
                            for k in range(1, len(qf) - 1):
                                tri = (verts[bi + qf[0]], verts[bi + qf[k]], verts[bi + qf[k+1]])
                                rec_tris.append(tri)
                                rec_tris_col.append((tri, rgb))
                elif kind.startswith("polygon") and len(idxs) >= 3:
                    for k in range(1, len(idxs) - 1):
                        tri = (verts[idxs[0]], verts[idxs[k]], verts[idxs[k+1]])
                        rec_tris.append(tri)
                        rec_tris_col.append((tri, rgb))
            if rec_tris:
                if base == "BMAPCK" and ri == 3 and len(records) > 2 and getattr(records[2], "vertices", None):
                    r_verts = [[float(getattr(v, "x", v[0])) / 64.0, -float(getattr(v, "y", v[1])) / 64.0, float(getattr(v, "z", v[2])) / 64.0] for v in records[2].vertices]
                    for prim2, idxs2 in iter_runtime_primitives(records[2], index_mode="auto"):
                        if getattr(prim2, "kind", "").startswith("polygon") and len(idxs2) >= 3:
                            pts2 = [r_verts[i] for i in idxs2]
                            # 足先エリア（Y座標が膝より下の部分）をX軸反転(-x)して左足へ補完
                            if min(p[1] for p in pts2) < -15.0:
                                rgb2 = DAMAGE_TINTS[p_state] if p_state in DAMAGE_TINTS else get_rgb(prim2)
                                m_pts = [[-p[0], p[1], p[2]] for p in pts2]
                                for k in range(1, len(m_pts) - 1):
                                    tf = (m_pts[0], m_pts[k+1], m_pts[k])
                                    tb = (m_pts[0], m_pts[k], m_pts[k+1])
                                    rec_tris.extend((tf, tb))
                                    rec_tris_col.extend(((tf, rgb2), (tb, rgb2)))
                write_stl(os.path.join(mech_dir, f"{base}_part_{ri:02d}.stl"), rec_tris)
                all_tris.extend(rec_tris)
                part_meshes.append((f"{base}_part_{ri:02d}", rec_tris_col))
        if all_tris:
            write_stl(os.path.join(mech_dir, f"{base}{suffix}.stl"), all_tris)
            write_glb(os.path.join(mech_dir, f"{base}{suffix}.glb"), part_meshes)
            print(f"出力完了: {base} ({len(all_tris)} 三角形ポリゴン / アンテナ立体化済み)")

if __name__ == "__main__":
    main()
