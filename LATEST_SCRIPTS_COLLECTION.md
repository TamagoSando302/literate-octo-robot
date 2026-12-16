================================================================================
  最新完成版スクリプト完全収録集 (LATEST_SCRIPTS_COLLECTION.txt)
  ※途中の試作版を除外した、現在稼働中の最新ソースコードのみを収録
================================================================================

【1】 convert_mech1989_all.py
・役割: 完全完成版：全8機種対応・正面向き・左右武装一致・表裏法線正常化・アンテナ立体化・バトルマスター左足先ミラー補完・歩行/ジャンプ/撃破/ダメージ腕もぎ対応
・実行コマンド:
python3 ~/literate-octo-robot/convert_mech1989_all.py
# モーション・ダメージ指定例:
python3 ~/literate-octo-robot/convert_mech1989_all.py --mode walk --frame 0
python3 ~/literate-octo-robot/convert_mech1989_all.py --damage RightArm=lost,LeftArm=crit,Torso=warn
--------------------------------------------------------------------------------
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

def patch_battlemaster_left_foot(key, records, rec_ids, p_idx, tris):
    # p_idx == 2 (Record 2: 左脚) に対して、Record 3 (右脚) の頂点30番目以降の足先データをX軸反転して補完
    if key != "BMAPCK" or p_idx != 2 or len(records) <= 3:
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

def main():
    parser = argparse.ArgumentParser(description="MechWarrior 1989 統合3D変換ツール")
    parser.add_argument("--damage", default="", help="例: RightArm=lost,LeftArm=crit,Torso=warn")
    parser.add_argument("--mode", choices=["idle", "walk", "jump", "death"], default="idle")
    parser.add_argument("--frame", type=int, default=0)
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
            if st != "lost":
                part_tris = patch_battlemaster_left_foot(key, records, rec_ids, p_idx, part_tris)
            all_tris.extend(part_tris)

        out_dir = os.path.join(OUT_BASE, mech_name)
        stl_path = os.path.join(out_dir, f"{mech_name}_{suffix}.stl")
        glb_path = os.path.join(out_dir, f"{mech_name}_{suffix}.glb")
        write_stl(stl_path, f"MW1989 {mech_name} {suffix}", all_tris)
        write_glb(glb_path, all_tris)
        print(f"出力完了: {mech_name} -> {glb_path}")

if __name__ == "__main__":
    main()
================================================================================

【2】 read_image.py
・役割: 全15種画像対応 日英高精度OCR ＋ chafa 高精細プレビュー表示ツール
・実行コマンド:
python3 ~/literate-octo-robot/read_image.py <画像またはフォルダパス> [PSM: 3/11]
--------------------------------------------------------------------------------
import os
import sys
import shutil
import subprocess
import tempfile

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ppm", ".pgm", ".pbm",
    ".webp", ".tif", ".tiff", ".ico", ".svg", ".tga", ".pcx"
}

# 明るさ(0〜255)に応じて繊細に変化する70種の英字・数字・記号
ASCII_CHARS = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

def get_image_dimensions(img_path):
    out = subprocess.check_output(
        ["magick", "identify", "-format", "%w %h", img_path],
        text=True, stderr=subprocess.DEVNULL
    ).strip()
    w, h = map(int, out.split())
    return w, h

def get_ppm_pixels_exact(img_path, target_w, target_h):
    cmd = [
        "magick", img_path,
        "-filter", "Lanczos",
        "-resize", f"{target_w}x{target_h}!",
        "-gamma", "1.35",
        "-modulate", "115,130,100",
        "-compress", "none", "ppm:-"
    ]
    out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    tokens = [t for line in out.splitlines() if not line.startswith("#") for t in line.split()]
    if len(tokens) < 4 or tokens[0] != "P3":
        return None
    w, h, max_val = int(tokens[1]), int(tokens[2]), int(tokens[3])
    vals = [int(v) * 255 // max_val for v in tokens[4:4 + w * h * 3]]
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            idx = (y * w + x) * 3
            row.append((vals[idx], vals[idx+1], vals[idx+2]))
        pixels.append(row)
    return w, h, pixels

def render_visual(img_path, max_width=None, mode="color_ascii"):
    try:
        orig_w, orig_h = get_image_dimensions(img_path)
        term_cols = shutil.get_terminal_size((58, 24)).columns
        width = max_width if max_width else max(20, term_cols - 2)

        # フォント1文字の縦横比(約1:2.05)に合わせて高さを計算し、元画像と完全同じ比率にする
        aspect = orig_h / orig_w
        height = max(1, int(round(width * aspect * 0.48)))

        data = get_ppm_pixels_exact(img_path, width, height)
        if not data:
            return "(画像変換不可)"
        w, h, pixels = data
        lines = []

        for y in range(h):
            row_str = ""
            for x in range(w):
                r, g, b = pixels[y][x]
                lum = int(0.299 * r + 0.587 * g + 0.114 * b)
                if lum < 18:
                    row_str += " "
                    continue
                # 黒背景に溶け込まないよう文字色の最低輝度を底上げする
                boost = max(1.0, 110.0 / max(1, lum))
                dr = min(255, int(r * boost))
                dg = min(255, int(g * boost))
                db = min(255, int(b * boost))
                # 密度の高い記号・英数字（後半35文字）を優先して輪郭をクッキリさせる
                dense_set = ASCII_CHARS[35:]
                ch = dense_set[min(len(dense_set) - 1, lum * len(dense_set) // 256)]
                if mode == "color_ascii":
                    row_str += f"\033[38;2;{dr};{dg};{db}m{ch}"
                else:
                    row_str += ch
            lines.append(row_str + ("\033[0m" if mode == "color_ascii" else ""))

        return "\n".join(lines)
    except Exception as e:
        return f"(描画エラー: {e})"

def analyze_single_image(img_path, psm_mode="3", width=None, art_mode="color_ascii"):
    size_info = "不明"
    try:
        size_info = subprocess.check_output(["magick", "identify", "-format", "%wx%h px (%m)", img_path], text=True).strip()
    except Exception:
        try:
            size_info = subprocess.check_output(["file", "-b", img_path], text=True).strip()
        except Exception as e:
            size_info = str(e)

    tmp_fd, tmp_img = tempfile.mkstemp(suffix=".png")
    os.close(tmp_fd)
    target_img = img_path

    try:
        subprocess.run(
            [
                "magick", img_path,
                "-resize", "200%",
                "-colorspace", "Gray",
                "-contrast-stretch", "2%x2%",
                "-bordercolor", "White", "-border", "10x10",
                tmp_img
            ],
            check=True, capture_output=True
        )
        target_img = tmp_img
    except Exception:
        pass

    ocr_text = ""
    try:
        res = subprocess.run(
            ["tesseract", target_img, "stdout", "-l", "jpn+eng", "--psm", psm_mode],
            capture_output=True, text=True
        )
        ocr_text = res.stdout.strip()
    except Exception as e:
        ocr_text = f"OCRエラー: {e}"
    finally:
        if os.path.exists(tmp_img):
            os.remove(tmp_img)

    print(f"=== {img_path} ===")
    print(f"形式・サイズ: {size_info}")
    print(f"OCR文字: {ocr_text if ocr_text else '(文字なし)'}")
    print(f"--- カラーアスキーアート ({art_mode}) ---")
    subprocess.run(["chafa", "--size=56x28", img_path])
    print("")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python3 read_image.py <画像/フォルダ> [PSM: 3/11] [幅: auto] [表示: color_ascii / text]")
        sys.exit(1)

    target = sys.argv[1]
    psm = sys.argv[2] if len(sys.argv) >= 3 else "3"
    width = None if (len(sys.argv) < 4 or sys.argv[3] == "auto") else int(sys.argv[3])
    art_mode = sys.argv[4] if len(sys.argv) >= 5 else "color_ascii"

    if os.path.isdir(target):
        found = []
        for root, _, files in os.walk(target):
            for fn in sorted(files):
                if os.path.splitext(fn)[1].lower() in IMAGE_EXTS:
                    found.append(os.path.join(root, fn))
        print(f"フォルダ「{target}」内の全画像（計 {len(found)} 件）を解析します\n")
        for fp in found:
            analyze_single_image(fp, psm, width, art_mode)
    elif os.path.isfile(target):
        analyze_single_image(target, psm, width, art_mode)
    else:
        print(f"エラー: '{target}' が見つかりません。")
================================================================================

【3】 preview_damage.py
・役割: ミニメック図 (SM_MECHS.BMP) の8機種×9部位ダメージ色シミュレーション表示
・実行コマンド:
python3 ~/literate-octo-robot/preview_damage.py [機種番号: 0〜7]
--------------------------------------------------------------------------------
import os
import sys
import glob
import subprocess
import tempfile

# 8機種×9部位のダメージ矩形座標 {x, y, w, h}
# 並び順: [0]左腕, [1]右腕, [2]左脚, [3]右脚, [4]中央胴, [5]背面(0), [6]左胴, [7]右胴, [8]頭
RECTS = [
    [(38,3,3,6), (16,3,3,6), (31,14,7,33), (19,14,7,33), (24,3,9,15), (0,0,0,0), (34,4,3,9), (20,4,3,9), (26,7,5,2)],
    [(39,6,7,8), (10,6,7,8), (31,18,6,28), (19,18,6,28), (23,4,10,17), (0,0,0,0), (33,4,5,13), (18,4,5,13), (23,10,10,4)],
    [(37,11,9,17), (11,11,9,18), (30,23,8,24), (19,23,8,24), (25,6,7,20), (0,0,0,0), (32,4,5,19), (20,4,5,19), (26,6,5,6)],
    [(38,7,6,18), (13,7,6,29), (28,22,10,25), (19,22,9,25), (24,6,9,20), (0,0,0,0), (31,4,7,23), (20,6,7,20), (26,3,5,6)],
    [(36,8,8,28), (11,8,8,28), (29,20,11,27), (15,20,11,27), (24,3,7,23), (0,0,0,0), (31,6,5,15), (19,6,5,15), (25,8,5,6)],
    [(38,10,4,16), (14,10,4,16), (28,26,12,21), (16,26,12,21), (23,12,11,15), (0,0,0,0), (33,7,3,18), (18,7,5,18), (23,4,10,8)],
    [(36,15,8,16), (12,15,8,16), (30,20,8,27), (18,20,8,27), (24,4,8,17), (0,0,0,0), (32,8,4,11), (20,8,4,11), (25,11,6,5)],
    [(38,7,6,23), (13,7,6,34), (30,23,7,24), (20,23,7,24), (25,12,7,14), (0,0,0,0), (32,3,5,19), (20,9,5,13), (26,4,5,8)],
]

# EGAダメージカラー（緑・黄・赤・黒）
COLORS = {
    "ok": (0, 170, 0),       # 無傷（EGA緑）
    "warn": (255, 255, 85),  # 中破（EGA黄）
    "crit": (170, 0, 0),     # 大破（EGA赤）
    "dead": (30, 30, 30),    # 破壊（暗黒）
}

# 抽出済みの SM_MECHS 画像を検索
imgs = sorted(glob.glob("Mech1989-Recoded-main/**/*SM_MECHS*.png", recursive=True))
if not imgs:
    print("リポジトリ内に抽出済みの SM_MECHS*.png が見つかりませんでした。")
    print("元データの SM_MECHS.BMP を bmp_extract.py で PNG 化してから実行できます。")
    sys.exit(1)

mech_idx = int(sys.argv[1]) if len(sys.argv) >= 2 else 7
target_img = imgs[min(mech_idx, len(imgs)-1)]

# PPM(P3)としてピクセルを読み込む
out = subprocess.check_output(["magick", target_img, "-compress", "none", "ppm:-"], text=True)
tokens = [t for line in out.splitlines() if not line.startswith("#") for t in line.split()]
w, h, max_val = int(tokens[1]), int(tokens[2]), int(tokens[3])
vals = [int(v) * 255 // max_val for v in tokens[4:4 + w * h * 3]]
grid = [[(vals[(y*w+x)*3], vals[(y*w+x)*3+1], vals[(y*w+x)*3+2]) for x in range(w)] for y in range(h)]

# デモ用ダメージ状態（左腕=大破赤、右胴=中破黄、頭=無傷緑、他=無傷緑）
states = ["crit", "ok", "ok", "warn", "ok", "dead", "ok", "warn", "ok"]

# 9部位の矩形順に黒ピクセル(0,0,0)だけをダメージ色で上書き（後ろのHeadが胴体を上書き）
for part_i, (rx, ry, rw, rh) in enumerate(RECTS[mech_idx % 8]):
    col = COLORS[states[part_i]]
    for dy in range(rh):
        for dx in range(rw):
            px, py = rx + dx - 1, ry + dy - 1
            if 0 <= px < w and 0 <= py < h:
                if grid[py][px] == (0, 0, 0):
                    grid[py][px] = col

# 一時PPMに書き出して chafa で四角ブロック表示
tmp_fd, tmp_ppm = tempfile.mkstemp(suffix=".ppm")
os.close(tmp_fd)
with open(tmp_ppm, "w") as f:
    f.write(f"P3\n{w} {h}\n255\n")
    for row in grid:
        f.write(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")

print(f"=== 機種 {mech_idx} ({os.path.basename(target_img)}) ダメージ色変更シミュレーション ===")
subprocess.run(["chafa", "--symbols", "block", "--dither", "none", "--size=56x26", tmp_ppm])
os.remove(tmp_ppm)
================================================================================

