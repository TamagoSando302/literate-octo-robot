import os
import sys
import subprocess
import tempfile

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ppm", ".pgm", ".pbm",
    ".webp", ".tif", ".tiff", ".ico", ".svg", ".tga", ".pcx"
}

DENSE_CHARS = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

# 2x2ピクセルの明暗パターンに対応する16種のクォーターブロック文字
QUAD_BLOCKS = [
    " ", "▘", "▝", "▀",
    "▖", "▌", "▞", "▛",
    "▗", "▚", "▐", "▜",
    "▄", "▙", "▟", "█"
]

def get_ppm_pixels(img_path, width, sharpen=True):
    cmd = ["magick", img_path, "-resize", f"{width}x"]
    if sharpen:
        cmd += ["-unsharp", "0x1+1.2+0.05", "-modulate", "105,120,100"]
    cmd += ["-compress", "none", "ppm:-"]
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

def render_visual(img_path, width=96, mode="hd"):
    try:
        if mode == "hd":
            # 横2倍・縦2倍の解像度(2x2クォーターブロック)で輪郭を極限までシャープに描画
            data = get_ppm_pixels(img_path, width * 2, sharpen=True)
            if not data:
                return "(画像変換不可)"
            w, h, pixels = data
            lines = []
            for y in range(0, h - 1, 2):
                row_str = ""
                for x in range(0, w - 1, 2):
                    tl = pixels[y][x]
                    tr = pixels[y][x+1]
                    bl = pixels[y+1][x]
                    br = pixels[y+1][x+1]
                    quads = [tl, tr, bl, br]
                    lums = [0.299*r + 0.587*g + 0.114*b for r, g, b in quads]
                    avg_lum = sum(lums) / 4.0
                    mask = 0
                    fg_cols, bg_cols = [], []
                    for i, (col, lum) in enumerate(zip(quads, lums)):
                        if lum >= avg_lum:
                            mask |= (1 << i)
                            fg_cols.append(col)
                        else:
                            bg_cols.append(col)
                    if not fg_cols: fg_cols = quads
                    if not bg_cols: bg_cols = fg_cols
                    fr = sum(c[0] for c in fg_cols) // len(fg_cols)
                    fg = sum(c[1] for c in fg_cols) // len(fg_cols)
                    fb = sum(c[2] for c in fg_cols) // len(fg_cols)
                    br_c = sum(c[0] for c in bg_cols) // len(bg_cols)
                    bg_c = sum(c[1] for c in bg_cols) // len(bg_cols)
                    bb_c = sum(c[2] for c in bg_cols) // len(bg_cols)
                    row_str += f"\033[38;2;{fr};{fg};{fb}m\033[48;2;{br_c};{bg_c};{bb_c}m{QUAD_BLOCKS[mask]}"
                lines.append(row_str + "\033[0m")
            return "\n".join(lines)

        data = get_ppm_pixels(img_path, width, sharpen=True)
        if not data:
            return "(画像変換不可)"
        w, h, pixels = data
        lines = []

        if mode == "color":
            for y in range(0, h, 2):
                row_str = ""
                for x in range(w):
                    r1, g1, b1 = pixels[y][x]
                    r2, g2, b2 = pixels[y+1][x] if y + 1 < h else (0, 0, 0)
                    row_str += f"\033[38;2;{r1};{g1};{b1}m\033[48;2;{r2};{g2};{b2}m▀"
                lines.append(row_str + "\033[0m")
        elif mode == "color_ascii":
            for y in range(0, h, 2):
                row_str = ""
                for x in range(w):
                    r, g, b = pixels[y][x]
                    lum = int(0.299 * r + 0.587 * g + 0.114 * b)
                    ch = DENSE_CHARS[min(len(DENSE_CHARS) - 1, lum * len(DENSE_CHARS) // 256)]
                    row_str += f"\033[38;2;{r};{g};{b}m{ch}"
                lines.append(row_str + "\033[0m")
        else:
            for y in range(0, h, 2):
                row_str = ""
                for x in range(w):
                    r, g, b = pixels[y][x]
                    lum = int(0.299 * r + 0.587 * g + 0.114 * b)
                    ch = DENSE_CHARS[min(len(DENSE_CHARS) - 1, lum * len(DENSE_CHARS) // 256)]
                    row_str += ch
                lines.append(row_str)

        return "\n".join(lines)
    except Exception as e:
        return f"(描画エラー: {e})"

def analyze_single_image(img_path, psm_mode="3", width=96, art_mode="hd"):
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
    print(f"--- プレビュー ({art_mode} / 幅{width}) ---")
    print(render_visual(img_path, width, art_mode))
    print("")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python3 read_image.py <画像/フォルダ> [PSM: 3/11] [幅: 96] [表示: hd / color / color_ascii / text]")
        sys.exit(1)

    target = sys.argv[1]
    psm = sys.argv[2] if len(sys.argv) >= 3 else "3"
    width = int(sys.argv[3]) if len(sys.argv) >= 4 else 96
    art_mode = sys.argv[4] if len(sys.argv) >= 5 else "hd"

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
