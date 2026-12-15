import os
import sys
import csv
import struct
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/literate-octo-robot"))
sys.path.insert(0, os.path.expanduser("~/literate-octo-robot/Mech1989-Recoded-main/tools/mech89GL_viewer"))
from mw1989_runtime_shape import parse_runtime_records, decode_runtime_record
from convert_mech1989_all import record_triangles_colored, write_binary_stl, write_colored_glb

BASE_DIR = Path(os.path.expanduser("~/literate-octo-robot/Mech1989-Recoded-main/research/extract"))
OUT_ROOT = Path("/sdcard/Download/MechWarrior_1989_Props_Output")

OTHPCK_LABELS = {
    0: "Building_Target_00",
    1: "Building_Target_01",
    2: "Missile_02",
    3: "Missile_03",
    4: "Missile_04",
    5: "Missile_05",
    6: "Missile_06",
    7: "Missile_07",
    8: "Explosion_08",
    9: "Explosion_09",
}

def save_item(folder_name, file_stem, tris):
    if not tris:
        return False
    stl_dir = OUT_ROOT / folder_name / "stl"
    glb_dir = OUT_ROOT / folder_name / "glb"
    stl_dir.mkdir(parents=True, exist_ok=True)
    glb_dir.mkdir(parents=True, exist_ok=True)
    write_binary_stl(stl_dir / f"{file_stem}.stl", tris)
    write_colored_glb(glb_dir / f"{file_stem}.glb", tris)
    return True

def convert_terpck():
    bin_path = BASE_DIR / "decoded_pck" / "TERPCK_TBL.decoded.bin"
    recs = parse_runtime_records(bin_path)
    count = 0
    for idx, rec in enumerate(recs):
        tris = record_triangles_colored(rec)
        if save_item("TERPCK_Terrain_Objects", f"TERPCK_obj_{idx:02d}", tris):
            count += 1
    print(f"TERPCK_TBL（地形・岩・木など）: {count} 個の STL & GLB を出力完了")

def convert_othpck():
    bin_path = BASE_DIR / "decoded_pck" / "OTHPCK_TBL.decoded.bin"
    csv_path = BASE_DIR / "pck_shape_maps" / "OTHPCK_TBL.objects.csv"
    data = bin_path.read_bytes()
    offsets = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            offsets.append(int(row["object_offset_hex"], 16))
    offsets.append(len(data))

    count = 0
    for idx in range(len(offsets) - 1):
        start_off = offsets[idx]
        end_off = offsets[idx + 1]
        try:
            rec = decode_runtime_record(data, idx, start_off, end_off)
            tris = record_triangles_colored(rec)
            label = OTHPCK_LABELS.get(idx, f"Other_Prop_{idx:02d}")
            if save_item("OTHPCK_Buildings_Missiles", label, tris):
                count += 1
        except Exception:
            pass
    print(f"OTHPCK_TBL（建物・ミサイル・爆破など）: {count} 個の STL & GLB を出力完了")

if __name__ == "__main__":
    print(f"出力先フォルダ: {OUT_ROOT}")
    convert_terpck()
    convert_othpck()
    print("=== 建物・ミサイル・地形3Dモデルの変換がすべて完了しました！ ===")
