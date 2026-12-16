import os
import sys
import math
import struct
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/literate-octo-robot"))
sys.path.insert(0, os.path.expanduser("~/literate-octo-robot/Mech1989-Recoded-main/tools/mech89GL_viewer"))
from mw1989_runtime_shape import parse_runtime_records, _parse_type0_primitives
u8 = lambda b, o: b[o]
u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
s16 = lambda b, o: struct.unpack_from('<h', b, o)[0]
from convert_mech1989_all import record_triangles_colored, write_stl, write_glb, EGA_PALETTE
def normal(a, b, c):
    ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
    l = math.hypot(nx, ny, nz) or 1.0
    return (nx/l, ny/l, nz/l)

BASE_DIR = Path(os.path.expanduser("~/literate-octo-robot/Mech1989-Recoded-main/research/extract/decoded_pck"))
OUT_ROOT = Path("/sdcard/Download/MechWarrior_1989_Props_Output")

OTHPCK_LABELS = {
    0: "Building_Target_00",
    1: "Building_Target_01",
    2: "Missile_Impact_02",
    3: "Missile_Impact_03",
    4: "Missile_Impact_04",
    5: "Missile_Impact_05",
    6: "Missile_Impact_06",
    7: "Missile_Impact_07",
    8: "Explosion_Sphere_08",
    9: "Explosion_Sphere_09",
}

def make_sphere_triangles(center, radius, color_idx, rings=8, sectors=12):
    cx, cy, cz = center
    rgb = EGA_PALETTE[color_idx & 0x0F]
    verts = []
    for r in range(rings + 1):
        phi = math.pi * r / rings
        y = cy + radius * math.cos(phi)
        rr = radius * math.sin(phi)
        for s in range(sectors):
            theta = 2.0 * math.pi * s / sectors
            x = cx + rr * math.cos(theta)
            z = cz + rr * math.sin(theta)
            verts.append((x, y, z))
    tris = []
    for r in range(rings):
        for s in range(sectors):
            sn = (s + 1) % sectors
            v0 = verts[r * sectors + s]
            v1 = verts[(r + 1) * sectors + s]
            v2 = verts[(r + 1) * sectors + sn]
            v3 = verts[r * sectors + sn]
            if r != 0:
                tris.append((normal(v0, v1, v2), v0, v1, v2, rgb))
            if r != rings - 1:
                tris.append((normal(v0, v2, v3), v0, v2, v3, rgb))
    return tris

def parse_decoded_shape_bin(bin_path):
    buf = bin_path.read_bytes()
    pointers = []
    for off in range(0, len(buf) - 3, 4):
        offset = u16(buf, off)
        segment = u16(buf, off + 2)
        if offset == 0 and segment == 0:
            break
        pointers.append((offset, segment, segment * 16 + offset))

    results = []
    for idx, (offset, segment, linear) in enumerate(pointers):
        if linear + 14 > len(buf):
            continue
        segbase = segment * 16
        part_count = u16(buf, linear + 10)
        part_desc_ptr = u16(buf, linear + 12)
        part_desc_abs = segbase + part_desc_ptr
        if part_count == 0 or part_desc_abs + part_count * 8 > len(buf):
            continue
        first_vcnt = u8(buf, part_desc_abs + 1)
        first_vptr = u16(buf, part_desc_abs + 2)
        vertex_abs = segbase + first_vptr
        if vertex_abs + first_vcnt * 6 > len(buf):
            continue
        vertices = []
        for vi in range(first_vcnt):
            v = vertex_abs + vi * 6
            vx, vy, vz = s16(buf, v), s16(buf, v + 2), s16(buf, v + 4)
            vertices.append((vx / 64.0, vz / 64.0, vy / 64.0))

        tris = []
        for pi in range(part_count):
            d = part_desc_abs + pi * 8
            vcount = u8(buf, d + 1)
            vptr = u16(buf, d + 2)
            var_cnt = u16(buf, d + 4)
            var_ptr = u16(buf, d + 6)
            vt_abs = segbase + var_ptr
            if var_cnt == 0 or vt_abs + 4 > len(buf):
                continue
            cmd_cnt = u16(buf, vt_abs)
            cmd_list_ptr = u16(buf, vt_abs + 2)
            cmd_abs = segbase + cmd_list_ptr
            for ci in range(cmd_cnt):
                c = cmd_abs + ci * 8
                if c + 8 > len(buf):
                    break
                ctype = buf[c + 1]
                if ctype == 0:
                    prims = _parse_type0_primitives(buf, segbase, c, pi, 0, ci)
                    for prim in prims:
                        idxs = prim.normalized_indices
                        rgb = EGA_PALETTE[prim.shade_bytes[3] & 0x0F]
                        if prim.kind.startswith("polygon") and len(idxs) >= 3:
                            for j in range(1, len(idxs) - 1):
                                if max(idxs[0], idxs[j], idxs[j+1]) < len(vertices):
                                    v0, v1, v2 = vertices[idxs[0]], vertices[idxs[j]], vertices[idxs[j+1]]
                                    tris.append((normal(v0, v1, v2), v0, v1, v2, rgb))
                elif ctype == 1:
                    rad = u16(buf, c + 2) / 64.0
                    c_idx = u8(buf, c + 4)
                    col = u8(buf, c + 7)
                    if c_idx < len(vertices) and rad > 0:
                        tris.extend(make_sphere_triangles(vertices[c_idx], rad, col))
        if tris:
            results.append((idx, tris))
    return results

def save_item(folder_name, file_stem, tris):
    stl_dir = OUT_ROOT / folder_name / "stl"
    glb_dir = OUT_ROOT / folder_name / "glb"
    stl_dir.mkdir(parents=True, exist_ok=True)
    glb_dir.mkdir(parents=True, exist_ok=True)
    write_stl(stl_dir / f"{file_stem}.stl", file_stem, tris)
    write_glb(glb_dir / f"{file_stem}.glb", tris)

if __name__ == "__main__":
    print(f"出力先フォルダ: {OUT_ROOT}")
    ter_recs = parse_runtime_records(BASE_DIR / "TERPCK_TBL.decoded.bin")
    ter_cnt = 0
    for idx, rec in enumerate(ter_recs):
        tris = record_triangles_colored(rec)
        if tris:
            save_item("TERPCK_Terrain_Objects", f"TERPCK_obj_{idx:02d}", tris)
            ter_cnt += 1
    print(f"TERPCK_TBL（地形・岩・木・山など）: {ter_cnt} 個の STL & GLB を出力完了")

    oth_items = parse_decoded_shape_bin(BASE_DIR / "OTHPCK_TBL.decoded.bin")
    for idx, tris in oth_items:
        label = OTHPCK_LABELS.get(idx, f"OTHPCK_obj_{idx:02d}")
        save_item("OTHPCK_Buildings_Missiles", label, tris)
    print(f"OTHPCK_TBL（建物・ミサイル・爆破球体など）: {len(oth_items)} 個の STL & GLB を出力完了")

    gi_items = parse_decoded_shape_bin(BASE_DIR / "TERPCK_GI.decoded.bin")
    for idx, tris in gi_items:
        save_item("TERPCK_GI_Structures", f"TERPCK_GI_obj_{idx:02d}", tris)
    print(f"TERPCK_GI（戦場建築・構造物）: {len(gi_items)} 個の STL & GLB を出力完了")
    print("=== すべての建物・ミサイル・地形3Dモデルの変換が完了しました！ ===")
