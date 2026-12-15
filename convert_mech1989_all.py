from pathlib import Path
import argparse
import glob
import os
import struct
import sys
import numpy as np

REPO_ROOT = os.path.expanduser("~/literate-octo-robot")
VIEWER_DIR = os.path.join(REPO_ROOT, "Mech1989-Recoded-main/tools/mech89GL_viewer")
if VIEWER_DIR not in sys.path:
    sys.path.insert(0, VIEWER_DIR)

from mw1989_runtime_shape import parse_runtime_records, iter_runtime_primitives

OUT_BASE = "/sdcard/Download/MechWarrior_1989_3D_Output"

MECH_NAMES = {
    "BMAPCK": "BattleMaster",
    "HAMPCK": "Warhammer",
    "MARPCK": "Marauder",
    "LOCPCK": "Locust",
    "RIFPCK": "Rifleman",
    "JENPCK": "Jenner",
    "PHAPCK": "PhoenixHawk",
    "SHAPCK": "ShadowHawk",
}

PART_NAMES = ["RightArm", "LeftArm", "RightLeg", "LeftLeg", "Torso", "Head"]

EGA_PALETTE = [
    (0.0, 0.0, 0.0), (0.0, 0.0, 0.67), (0.0, 0.67, 0.0), (0.0, 0.67, 0.67),
    (0.67, 0.0, 0.0), (0.67, 0.0, 0.67), (0.67, 0.33, 0.0), (0.67, 0.67, 0.67),
    (0.33, 0.33, 0.33), (0.33, 0.33, 1.0), (0.33, 1.0, 0.33), (0.33, 1.0, 1.0),
    (1.0, 0.33, 0.33), (1.0, 0.33, 1.0), (1.0, 1.0, 0.33), (1.0, 1.0, 1.0),
]

DAMAGE_RGB = {
    "warn": (1.0, 1.0, 0.0),
    "crit": (1.0, 0.0, 0.0),
}

def detect_mech_name(path):
    u = os.path.basename(path).upper()
    for k, name in MECH_NAMES.items():
        if k in u:
            return name, k
    stem = os.path.splitext(u)[0]
    return stem, stem

def find_tbl_files():
    search_dirs = [
        REPO_ROOT,
        os.path.join(REPO_ROOT, "Mech1989-Recoded-main"),
        "/sdcard/Download",
    ]
    found = {}
    for base in search_dirs:
        if not os.path.exists(base):
            continue
        for root, _, files in os.walk(base):
            for fn in files:
                if fn.upper().endswith(".TBL"):
                    full = os.path.join(root, fn)
                    _, key = detect_mech_name(full)
                    if key in MECH_NAMES and key not in found:
                        found[key] = full
    return [found[k] for k in sorted(found.keys())]

def calc_normal(v0, v1, v2):
    ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    length = (nx * nx + ny * ny + nz * nz) ** 0.5
    if length < 1e-9:
        return (0.0, 0.0, 1.0)
    return (nx / length, ny / length, nz / length)

def rod_triangles(p0, p1, radius=0.04):
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = (dx * dx + dy * dy + dz * dz) ** 0.5
    if length < 1e-6:
        return []
    ax, ay, az = dx / length, dy / length, dz / length
    ref = (0.0, 1.0, 0.0) if abs(ay) < 0.9 else (1.0, 0.0, 0.0)
    ux = ref[1] * az - ref[2] * ay
    uy = ref[2] * ax - ref[0] * az
    uz = ref[0] * ay - ref[1] * ax
    ul = (ux * ux + uy * uy + uz * uz) ** 0.5
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    vx = ay * uz - az * uy
    vy = az * ux - ax * uz
    vz = ax * uy - ay * ux

    corners0 = [
        (p0[0] + radius * (ux * cx + vx * cy),
         p0[1] + radius * (uy * cx + vy * cy),
         p0[2] + radius * (uz * cx + vz * cy))
        for cx, cy in [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    ]
    corners1 = [
        (c[0] + dx, c[1] + dy, c[2] + dz)
        for c in corners0
    ]
    tris = []
    for i in range(4):
        ni = (i + 1) % 4
        a, b, c, d = corners0[i], corners0[ni], corners1[ni], corners1[i]
        tris.append((calc_normal(a, b, c), a, b, c))
        tris.append((calc_normal(a, c, d), a, c, d))
    return tris


def _fit_idle_to_posed(idle_tris, posed_tris):
    # 立ちポーズ(idle)の完全パーツを、倒れ込みパーツ(posed)の重心と傾き(主軸)に合わせて回転・移動する
    import math
    def get_pts(tlist):
        pts = list()
        for _, v0, v1, v2, _ in tlist:
            pts.extend((v0, v1, v2))
        return pts

    i_pts = get_pts(idle_tris)
    p_pts = get_pts(posed_tris)
    if not i_pts or not p_pts:
        return idle_tris

    ic = [sum(p[k] for p in i_pts) / len(i_pts) for k in range(3)]
    pc = [sum(p[k] for p in p_pts) / len(p_pts) for k in range(3)]

    # 最も遠い頂点方向（パーツの長手軸）を求めて回転角を合わせる
    def main_dir(pts, c):
        best = [0.0, 1.0, 0.0]
        best_d = -1.0
        for p in pts:
            v = [p[k] - c[k] for k in range(3)]
            d = v[0]*v[0] + v[1]*v[1] + v[2]*v[2]
            if d > best_d:
                best_d = d
                best = v
        ln = math.sqrt(max(best_d, 1e-9))
        return [best[k] / ln for k in range(3)]

    u = main_dir(i_pts, ic)
    v = main_dir(p_pts, pc)
    # ロドリゲスの回転公式でベクトル u を v へ回転
    cx, cy, cz = u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2], u[0]*v[1] - u[1]*v[0]
    dot = max(-1.0, min(1.0, u[0]*v[0] + u[1]*v[1] + u[2]*v[2]))
    s = math.sqrt(cx*cx + cy*cy + cz*cz)

    def rot(pt):
        px, py, pz = pt[0] - ic[0], pt[1] - ic[1], pt[2] - ic[2]
        if s < 1e-6:
            rx, ry, rz = (px, py, pz) if dot > 0 else (-px, -py, -pz)
        else:
            kx, ky, kz = cx / s, cy / s, cz / s
            c_ang = dot
            k_dot_p = kx*px + ky*py + kz*pz
            rx = px*c_ang + (ky*pz - kz*py)*s + kx*k_dot_p*(1.0 - c_ang)
            ry = py*c_ang + (kz*px - kx*pz)*s + ky*k_dot_p*(1.0 - c_ang)
            rz = pz*c_ang + (kx*py - ky*px)*s + kz*k_dot_p*(1.0 - c_ang)
        return [rx + pc[0], ry + pc[1], rz + pc[2]]

    fitted = list()
    for _, v0, v1, v2, rgb in idle_tris:
        nv0, nv1, nv2 = rot(v0), rot(v1), rot(v2)
        fitted.append((calc_normal(nv0, nv1, nv2), nv0, nv1, nv2, rgb))
        fitted.append((calc_normal(nv0, nv2, nv1), nv0, nv2, nv1, rgb))
    return fitted

def patch_death_missing_feet(key, records, rec_ids, p_idx, tris):
    # Deathモーション(rec_ids >= 54)で立ちポーズよりポリゴンが欠損している部位を、
    # 立ちポーズ(records[p_idx])の完全パーツから姿勢フィットさせて補完する
    if rec_ids[p_idx] < 54:
        return tris
    idle_tris = record_triangles_colored(records[p_idx])
    if key == "BMAPCK" and p_idx == 2:
        idle_tris = patch_battlemaster_left_foot(key, records, list(range(6)), 2, idle_tris)
    if len(tris) < len(idle_tris) - 4:
        return _fit_idle_to_posed(idle_tris, tris)
    return tris

def patch_battlemaster_left_foot(key, records, rec_ids, p_idx, tris):
    # p_idx == 2 (Record 2: 左脚) に対して、Record 3 (右脚) の頂点30番目以降の足先データをX軸反転して補完
    if key != "BMAPCK" or p_idx != 2 or rec_ids[p_idx] != 2 or len(records) <= 3:
        return tris
    r2_verts = getattr(records[2], "vertices", list())
    r3_verts = getattr(records[3], "vertices", list())
    if len(r3_verts) <= 30:
        return tris
    # Record 2 の先頭30頂点 + Record 3 の30番目以降の頂点(X座標を反転)を結合
    base_v = [[float(v[0]) / 64.0, float(v[2]) / 64.0, float(v[1]) / 64.0] for v in r2_verts[:30]]
    donor_v = [[-float(v[0]) / 64.0, float(v[2]) / 64.0, float(v[1]) / 64.0] for v in r3_verts[30:]]
    combined_verts = base_v + donor_v
    added_tris = list()
    for prim, idxs in iter_runtime_primitives(records[3], index_mode="auto"):
        if any(i >= 30 for i in idxs) and len(idxs) >= 3:
            shade = 7
            if getattr(prim, "shadeBytes", None):
                sb = prim.shadeBytes
                shade = ((sum(sb[:4]) + 2) // 4) & 0x0F if len(sb) >= 4 else (sb[0] & 0x0F)
            rgb = EGA_PALETTE[shade]
            pts = [combined_verts[i] for i in idxs if i < len(combined_verts)]
            for j in range(1, len(pts) - 1):
                v0, v1, v2 = pts[0], pts[j], pts[j + 1]
                added_tris.append((calc_normal(v0, v2, v1), v0, v2, v1, rgb))
    return tris + added_tris

def record_triangles_colored(record, state="ok"):
    if state == "lost":
        return []
    tris = []
    verts = [[float(v[0]) / 64.0, float(v[2]) / 64.0, float(v[1]) / 64.0] for v in getattr(record, "vertices", list())]
    for prim, idxs in iter_runtime_primitives(record, index_mode="auto"):
        shade = 7
        if getattr(prim, "shadeBytes", None):
            sb = prim.shadeBytes
            shade = ((sum(sb[:4]) + 2) // 4) & 0x0F if len(sb) >= 4 else (sb[0] & 0x0F)
        rgb = DAMAGE_RGB.get(state, EGA_PALETTE[shade])
        pts = [verts[i] for i in idxs if i < len(verts)]
        if (prim.kind == "line" or len(pts) == 2) and len(pts) >= 2:
            for li in range(len(pts) - 1):
                for n, a, b, c in rod_triangles(pts[li], pts[li + 1], radius=0.05):
                    tris.append((n, a, b, c, rgb))
        elif len(pts) >= 3:
            for j in range(1, len(pts) - 1):
                v0, v1, v2 = pts[0], pts[j], pts[j + 1]
                tris.append((calc_normal(v0, v1, v2), v0, v1, v2, rgb))
    return tris

def write_stl(out_path, title, tris):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(title.encode("ascii", errors="ignore").ljust(80, b"\x00"))
        f.write(struct.pack("<I", len(tris)))
        for item in tris:
            n, v0, v1, v2 = item[:4]
            f.write(struct.pack("<3f3f3f3fH", *n, *v0, *v1, *v2, 0))

def write_glb(out_path, tris):
    try:
        from pygltflib import (
            GLTF2, Scene, Node, Mesh, Primitive, Attributes,
            Buffer, BufferView, Accessor, ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER, FLOAT, UNSIGNED_INT
        )
    except ImportError:
        print("注意: pygltflib が未導入のため GLB はスキップしました。")
        return

    pos_list, col_list, idx_list = [], [], []
    v_idx = 0
    for item in tris:
        _, v0, v1, v2, rgb = item
        for p in (v0, v1, v2):
            pos_list.append(p)
            col_list.append(rgb)
        idx_list.extend([v_idx, v_idx + 1, v_idx + 2])
        v_idx += 3

    if not pos_list:
        pos_arr = np.zeros((3, 3), dtype=np.float32)
        col_arr = np.ones((3, 3), dtype=np.float32)
        idx_arr = np.array([0, 1, 2], dtype=np.uint32)
    else:
        pos_arr = np.array(pos_list, dtype=np.float32)
        col_arr = np.array(col_list, dtype=np.float32)
        idx_arr = np.array(idx_list, dtype=np.uint32)

    blob = bytearray()
    def append_arr(arr, target=None):
        raw = arr.tobytes()
        off = len(blob)
        blob.extend(raw)
        while len(blob) % 4 != 0:
            blob.append(0)
        bv = len(gltf.bufferViews)
        gltf.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=len(raw), target=target))
        return bv

    gltf = GLTF2(scene=0)
    gltf.scenes = [Scene(nodes=[0])]
    gltf.nodes = [Node(mesh=0)]
    gltf.bufferViews = []
    gltf.accessors = []

    bv_pos = append_arr(pos_arr, ARRAY_BUFFER)
    bv_col = append_arr(col_arr, ARRAY_BUFFER)
    bv_idx = append_arr(idx_arr, ELEMENT_ARRAY_BUFFER)

    gltf.accessors.append(Accessor(
        bufferView=bv_pos, componentType=FLOAT, count=len(pos_arr), type="VEC3",
        min=pos_arr.min(axis=0).tolist(), max=pos_arr.max(axis=0).tolist()
    ))
    gltf.accessors.append(Accessor(
        bufferView=bv_col, componentType=FLOAT, count=len(col_arr), type="VEC3"
    ))
    gltf.accessors.append(Accessor(
        bufferView=bv_idx, componentType=UNSIGNED_INT, count=len(idx_arr), type="SCALAR"
    ))

    gltf.meshes = [Mesh(primitives=[Primitive(
        attributes=Attributes(POSITION=0, COLOR_0=1),
        indices=2
    )])]
    gltf.buffers = [Buffer(byteLength=len(blob))]
    gltf.set_binary_blob(bytes(blob))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    gltf.save_binary(out_path)

def parse_damage(arg_str):
    states = {p: "ok" for p in PART_NAMES}
    if not arg_str:
        return states, False
    changed = False
    for pair in arg_str.split(","):
        if "=" not in pair:
            continue
        part, st = [x.strip() for x in pair.split("=", 1)]
        if part in states and st in ("ok", "warn", "crit", "lost"):
            states[part] = st
            changed = True
    return states, changed


def export_all_motions(mech_name, key, records, damage_map, is_damaged):
    base_dir = os.path.join("/sdcard/Download/MechWarrior_1989_3D_Output", mech_name)
    is_jump_mech = key in ("JENPCK", "PHAPCK", "SHAPCK")
    tasks = [("01_Idle", "idle", 1)]
    if len(records) >= 54:
        tasks.append(("02_Walk", "walk", 8))
    if is_jump_mech and len(records) >= 90:
        tasks.append(("03_Jump", "jump", 6))
    base_death = 90 if is_jump_mech else 54
    if len(records) >= base_death + 30:
        tasks.append(("04_Death", "death", 5))

    total_files = 0
    for folder, m_type, f_count in tasks:
        sub_dir = os.path.join(base_dir, folder)
        os.makedirs(sub_dir, exist_ok=True)
        for f_idx in range(f_count):
            if m_type == "idle":
                rec_ids = list(range(6))
            elif m_type == "walk":
                rec_ids = [6 + p * 8 + f_idx for p in range(6)]
            elif m_type == "jump":
                rec_ids = [54 + p * 6 + f_idx for p in range(6)]
            else:
                src_f = (4 - f_idx) if is_jump_mech else f_idx
                rec_ids = [base_death + p * 5 + src_f for p in range(6)]

            all_tris = list()
            for p_idx in range(6):
                r_idx = rec_ids[p_idx]
                st = damage_map.get(PART_ORDER[p_idx], "ok") if "PART_ORDER" in globals() else "ok"
                part_tris = record_triangles_colored(records[r_idx], state=st)
                if not part_tris and r_idx != p_idx and st != "lost":
                    part_tris = record_triangles_colored(records[p_idx], state=st)
                part_tris = patch_battlemaster_left_foot(key, records, rec_ids, p_idx, part_tris)
                part_tris = patch_death_missing_feet(key, records, rec_ids, p_idx, part_tris)
                all_tris.extend(part_tris)

            if all_tris:
                dmg_tag = "_DAMAGED" if is_damaged else ""
                fname = f"{mech_name}_{m_type}_f{f_idx}{dmg_tag}"
                write_stl(os.path.join(sub_dir, "stl", f"{fname}.stl"), fname, all_tris)
                write_glb(os.path.join(sub_dir, "glb", f"{fname}.glb"), all_tris)
                total_files += 1
    print(f"全モーション一括出力完了: {mech_name} ({total_files} コマ -> {base_dir}/01_Idle..04_Death)")

def main():
    parser = argparse.ArgumentParser(description="MechWarrior 1989 統合3D変換ツール")
    parser.add_argument("--damage", default="", help="例: RightArm=lost,LeftArm=crit,Torso=warn")
    parser.add_argument("--mode", choices=["idle", "walk", "jump", "death"], default="idle")
    parser.add_argument("--frame", type=int, default=0)
    parser.add_argument("--all-frames", action="store_true", help="全モーション全フレームを一括出力")
    args = parser.parse_args()

    damage_map, is_damaged = parse_damage(args.damage)
    tbl_files = find_tbl_files()
    if not tbl_files:
        print("TBLファイルが見つかりませんでした。/sdcard/Download やリポジトリ内を確認してください。")
        return

    for tbl in tbl_files:
        mech_name, key = detect_mech_name(tbl)
        records = parse_runtime_records(Path(tbl))
        if len(records) < 6:
            continue
        if getattr(args, "all_frames", False):
            export_all_motions(mech_name, key, records, damage_map, is_damaged)
            continue

        is_jump = key in ("JENPCK", "PHAPCK", "SHAPCK")
        if args.mode == "walk" and len(records) >= 54:
            fr = args.frame % 8
            rec_ids = [6 + p * 8 + fr for p in range(6)]
            suffix = f"WALK_F{fr}"
        elif args.mode == "jump" and is_jump and len(records) >= 90:
            fr = args.frame % 6
            rec_ids = [54 + p * 6 + fr for p in range(6)]
            suffix = f"JUMP_F{fr}"
        elif args.mode == "death":
            base = 90 if is_jump else 54
            if len(records) >= base + 30:
                fr = args.frame % 5
                src_f = (4 - fr) if is_jump else fr
                rec_ids = [base + p * 5 + src_f for p in range(6)]
                suffix = f"DEATH_F{fr}"
            else:
                rec_ids = list(range(6))
                suffix = "FULL"
        else:
            rec_ids = list(range(6))
            suffix = "DAMAGED" if is_damaged else "FULL"

        all_tris = []
        for p_idx, r_idx in enumerate(rec_ids):
            if r_idx >= len(records):
                continue
            part_name = PART_NAMES[p_idx]
            st = damage_map.get(part_name, "ok")
            part_tris = record_triangles_colored(records[r_idx], state=st)
            if not part_tris and r_idx != p_idx and st != "lost":
                part_tris = record_triangles_colored(records[p_idx], state=st)
            if st != "lost":
                part_tris = patch_battlemaster_left_foot(key, records, rec_ids, p_idx, part_tris)
                part_tris = patch_death_missing_feet(key, records, rec_ids, p_idx, part_tris)
            all_tris.extend(part_tris)

        out_dir = os.path.join(OUT_BASE, mech_name)
        stl_path = os.path.join(out_dir, f"{mech_name}_{suffix}.stl")
        glb_path = os.path.join(out_dir, f"{mech_name}_{suffix}.glb")
        write_stl(stl_path, f"MW1989 {mech_name} {suffix}", all_tris)
        write_glb(glb_path, all_tris)
        print(f"出力完了: {mech_name} -> {glb_path}")

if __name__ == "__main__":
    main()
