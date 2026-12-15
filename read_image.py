import os
import sys
import subprocess
import tempfile

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ppm", ".pgm", ".pbm",
    ".webp", ".tif", ".tiff", ".ico", ".svg", ".tga", ".pcx"
}

DENSE_CHARS = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

# 点字ブロック(2x4ピクセル)のビット配置
BRAILLE_BITS = [
    (0, 0, 0x01), (0, 1, 0x02), (0, 2, 0x04), (0, 3, 0x40),
    (1, 0, 0x08), (1, 1, 0x10), (1, 2, 0x20), (1, 3, 0x80)
]

def get_ppm_pixels(img_path, width):
    cmd = ["magick", img_path, "-resize", f"{width}x", "-unsharp", "0x1+1.5+0.05", "-modulate", "110,130,100", "-compress", "none", "ppm:-"]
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

def render_visual(img_path, width=56, mode="braille"):
    try:
        if mode == "braille":
            # 背景色を使わず点字(2x4=8ドット)と前景色だけで描くため行間の縞模様がゼロになる
            data = get_ppm_pixels(img_path, width * 2)
            if not data:
                return "(画像変換不可)"
            w, h, pixels = data
            lines = []
            for y in range(0, h - 3, 4):
                row_str = ""
                for x in range(0, w - 1, 2):
                    code = 0x2800
                    active_cols = []
                    for dx, dy, bit in BRAILLE_BITS:
                        r, g, b = pixels[y + dy][x + dx]
                        lum = 0.299 * r + 0.587 * g + 0.114 * b
                        if lum > 35:
                            code |= bit
                            active_cols.append((r, g, b))
                    if active_cols:
                        ar = sum(c[0] for c in active_cols) // len(active_cols)
                        ag = sum(c[1] for c in active_cols) // len(active_cols)
                        ab = sum(c[2] for c in active_cols) // len(active_cols)
                        row_str += f"\033[38;2;{ar};{ag};{ab}m{chr(code)}"
                    else:
                        row_str += " "
                lines.append(row_str + "\033[0m")
            return "\n".join(lines)

        data = get_ppm_pixels(img_path, width)
        if not data:
            return "(画像変換不可)"
        w, h, pixels = data
        lines = []
        for y in range(0, h, 2):
            row_str = ""
            for x in range(w):
                r, g, b = pixels[y][x]
                lum = int(0.299 * r + 0.587 * g + 0.114 * b)
                ch = DENSE_CHARS[min(len(DENSE_CHARS) - 1, lum * len(DENSE_CHARS) // 256)]
                if mode == "color_ascii":
                    row_str += f"\033[38;2;{r};{g};{b}m{ch}"
                else:
                    row_str += ch
            lines.append(row_str + ("\033[0m" if mode == "color_ascii" else ""))
        return "\n".join(lines)
    except Exception as e:
        return f"(描画エラー: {e})"

def analyze_single_image(img_path, psm_mode="3", width=56, art_mode="braille"):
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
        print("使い方: python3 read_image.py <画像/フォルダ> [PSM: 3/11] [幅: 56] [表示: braille / color_ascii / text]")
        sys.exit(1)

    target = sys.argv[1]
    psm = sys.argv[2] if len(sys.argv) >= 3 else "3"
    width = int(sys.argv[3]) if len(sys.argv) >= 4 else 56
    art_mode = sys.argv[4] if len(sys.argv) >= 5 else "braille"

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
