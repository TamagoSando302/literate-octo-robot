import os
import sys
import shutil
import subprocess
import tempfile

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ppm", ".pgm", ".pbm",
    ".webp", ".tif", ".tiff", ".ico", ".svg", ".tga", ".pcx"
}

DENSE_CHARS = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

def get_image_dimensions(img_path):
    out = subprocess.check_output(
        ["magick", "identify", "-format", "%w %h", img_path],
        text=True, stderr=subprocess.DEVNULL
    ).strip()
    w, h = map(int, out.split())
    return w, h

def get_ppm_pixels_exact(img_path, target_w, target_h):
    # 元画像の縦横比を厳密に保ったまま、余計なノイズ処理なしで滑らかに縮小
    cmd = [
        "magick", img_path,
        "-filter", "Lanczos",
        "-resize", f"{target_w}x{target_h}!",
        "-gamma", "1.15",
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

def render_visual(img_path, max_width=None, mode="color"):
    try:
        orig_w, orig_h = get_image_dimensions(img_path)
        term_cols = shutil.get_terminal_size((58, 24)).columns
        # 画面端で折り返さないギリギリ最大幅を自動計算
        width = max_width if max_width else max(20, term_cols - 2)
        
        # Termuxフォントの縦横比(約1:2.05)に合わせて元画像と完全一致する高さを算出
        aspect = orig_h / orig_w
        height = max(2, int(round(width * aspect)))
        if height % 2 != 0:
            height += 1

        data = get_ppm_pixels_exact(img_path, width, height)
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

def analyze_single_image(img_path, psm_mode="3", width=None, art_mode="color"):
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
    print(f"--- 元画像比率フィットプレビュー ({art_mode}) ---")
    print(render_visual(img_path, width, art_mode))
    print("")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python3 read_image.py <画像/フォルダ> [PSM: 3/11] [幅: auto] [表示: color / color_ascii / text]")
        sys.exit(1)

    target = sys.argv[1]
    psm = sys.argv[2] if len(sys.argv) >= 3 else "3"
    width = None if (len(sys.argv) < 4 or sys.argv[3] == "auto") else int(sys.argv[3])
    art_mode = sys.argv[4] if len(sys.argv) >= 5 else "color"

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
