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
