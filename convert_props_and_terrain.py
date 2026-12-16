import os
import sys
import csv
import tempfile
import struct
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/literate-octo-robot"))
sys.path.insert(0, os.path.expanduser("~/literate-octo-robot/Mech1989-Recoded-main/tools/mech89GL_viewer"))
from mw1989_runtime_shape import parse_runtime_records
from convert_mech1989_all import record_triangles_colored, write_stl, write_glb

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
    write_stl(stl_dir / f"{file_stem}.stl", file_stem, tris)
    write_glb(glb_dir / f"{file_stem}.glb", tris)
    return True

def parse_chunk_via_temp(chunk_bytes):
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
        tf.write(struct.pack("<H", len(chunk_bytes)) + chunk_bytes)
        tmp_path = Path(tf.name)
    try:
        return parse_runtime_records(tmp_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()

def convert_terpck():
    bin_path = BASE_DIR / "decoded_pck" / "TERPCK_TBL.decoded.bin"
    recs = parse_runtime_records(bin_path)
    count = 0
    for idx, rec in enumerate(recs):
        tris = record_triangles_colored(rec)
        if save_item("TERPCK_Terrain_Objects", f"TERPCK_obj_{idx:02d}", tris):
            count += 1
    print(f"TERPCK_TBL（地形・岩・木など）: {count} 個の STL & GLB を出力完了")

def convert_mapped_pack(pack_name, folder_name, label_map=None):
    bin_path = BASE_DIR / "decoded_pck" / f"{pack_name}.decoded.bin"
    csv_path = BASE_DIR / "pck_shape_maps" / f"{pack_name}.objects.csv"
    if not bin_path.exists() or not csv_path.exists():
        return
    data = bin_path.read_bytes()
    offsets = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            offsets.append(int(row["object_offset_hex"], 16))
    offsets.append(len(data))

    count = 0
    for idx in range(len(offsets) - 1):
        chunk = data[offsets[idx]:offsets[idx + 1]]
        try:
            recs = parse_chunk_via_temp(chunk)
            all_tris = []
            for r in recs:
                all_tris.extend(record_triangles_colored(r))
            label = (label_map or {}).get(idx, f"{pack_name}_obj_{idx:02d}")
            if save_item(folder_name, label, all_tris):
                count += 1
        except Exception:
            pass
    print(f"{pack_name}: {count} 個の STL & GLB を出力完了")

if __name__ == "__main__":
    print(f"出力先フォルダ: {OUT_ROOT}")
    convert_terpck()
    convert_mapped_pack("OTHPCK_TBL", "OTHPCK_Buildings_Missiles", OTHPCK_LABELS)
    convert_mapped_pack("TERPCK_GI", "TERPCK_GI_Structures")
    print("=== 建物・ミサイル・地形3Dモデルの変換処理が完了しました！ ===")
