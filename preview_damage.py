import os
import sys
import glob
import subprocess
import tempfile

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

COLORS = {
    "ok": (200, 200, 200),   # 無傷（白灰）
    "warn": (255, 255, 85),  # 中破（黄）
    "crit": (255, 40, 40),   # 大破（赤）
    "dead": (20, 20, 20),    # 破壊（黒）
}

imgs = sorted(glob.glob("Mech1989-Recoded-main/**/*SM_MECHS*.png", recursive=True))
if not imgs:
    print("リポジトリ内に抽出済みの SM_MECHS*.png が見つかりませんでした。")
    sys.exit(1)

mech_idx = int(sys.argv[1]) if len(sys.argv) >= 2 else 7
target_img = imgs[min(mech_idx, len(imgs)-1)]

part_map = {"LeftArm":0, "RightArm":1, "LeftLeg":2, "RightLeg":3, "CenterTorso":4, "CenterRear":5, "LeftTorso":6, "RightTorso":7, "Head":8}
states = ["ok"] * 9
if len(sys.argv) >= 3:
    for item in sys.argv[2].split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            if k in part_map and v in COLORS:
                states[part_map[k]] = v
else:
    states[8] = "crit"

out = subprocess.check_output(["magick", target_img, "-compress", "none", "ppm:-"], text=True)
tokens = [t for line in out.splitlines() if not line.startswith("#") for t in line.split()]
w, h, max_val = int(tokens[1]), int(tokens[2]), int(tokens[3])
vals = [int(v) * 255 // max_val for v in tokens[4:4 + w * h * 3]]
grid = [[(vals[(y*w+x)*3], vals[(y*w+x)*3+1], vals[(y*w+x)*3+2]) for x in range(w)] for y in range(h)]

sx, sy = w / 56.0, h / 49.0
for part_i, (rx, ry, rw, rh) in enumerate(RECTS[mech_idx % 8]):
    col = COLORS[states[part_i]]
    x0, y0 = int((rx - 1) * sx), int((ry - 1) * sy)
    x1, y1 = int((rx - 1 + rw) * sx), int((ry - 1 + rh) * sy)
    for py in range(max(0, y0), min(h, y1)):
        for px in range(max(0, x0), min(w, x1)):
            r0, g0, b0 = grid[py][px]
            # 緑背景(g0 > r0+40 and g0 > b0+40)と黒い輪郭線(max < 70)以外の装甲ピクセルを塗り替える
            is_green_bg = (g0 > r0 + 40 and g0 > b0 + 40)
            is_black_line = (max(r0, g0, b0) < 70)
            if not is_green_bg and not is_black_line:
                grid[py][px] = col

tmp_fd, tmp_ppm = tempfile.mkstemp(suffix=".ppm")
os.close(tmp_fd)
tmp_png = tmp_ppm + ".png"
with open(tmp_ppm, "w") as f:
    f.write(f"P3\n{w} {h}\n255\n")
    for row in grid:
        f.write(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")

subprocess.run(["magick", tmp_ppm, tmp_png], check=True)
print(f"=== 機種 {mech_idx} ({os.path.basename(target_img)}) ダメージ色変更シミュレーション ===")
subprocess.run(["chafa", "--symbols", "block", "--dither", "none", "--size=56x28", tmp_png])
os.remove(tmp_ppm)
ans = input("画像を保存しますか？ [y/n]: ").strip().lower()
if ans == "y":
    import shutil
    shutil.copy(tmp_png, "/sdcard/Download/minimech_preview.png")
    print("高画質PNG保存先: /sdcard/Download/minimech_preview.png")
else:
    print("保存せずに終了しました。")
os.remove(tmp_png)
