import os
import sys
import subprocess
import tempfile

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ppm", ".pgm", ".pbm",
    ".webp", ".tif", ".tiff", ".ico", ".svg", ".tga", ".pcx"
}

def render_ascii(img_path, width=56):
    chars = " .:-=+*#%@"
    try:
        # ImageMagickで指定幅に縮小し、ASCII PGM(P2)形式でピクセル値を直接出力
        out = subprocess.check_output(
            ["magick", img_path, "-resize", f"{width}x", "-colorspace", "Gray", "-compress", "none", "pgm:-"],
            text=True, stderr=subprocess.DEVNULL
        )
        tokens = [t for line in out.splitlines() if not line.startswith("#") for t in line.split()]
        if len(tokens) < 4 or tokens[0] != "P2":
            return "(アスキーアート変換不可)"
        w, h, max_val = int(tokens[1]), int(tokens[2]), int(tokens[3])
        pixels = [int(v) for v in tokens[4:4 + w * h]]
        
        lines = []
        # ターミナルの文字縦横比(約1:2)を補正するため縦を2行ごとに間引く
        for y in range(0, h, 2):
            row = ""
            for x in range(w):
                val = pixels[y * w + x]
                idx = min(len(chars) - 1, val * len(chars) // (max_val + 1))
                row += chars[idx]
            lines.append(row)
        return "\n".join(lines)
    except Exception as e:
        return f"(アスキーアートエラー: {e})"

def analyze_single_image(img_path, psm_mode="3", show_ascii=True, ascii_width=56):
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
    if show_ascii:
        print("--- アスキーアートプレビュー ---")
        print(render_ascii(img_path, ascii_width))
    print("")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python3 read_image.py <画像 または フォルダ> [PSMモード: 3/11] [横幅文字数: デフォルト56]")
        sys.exit(1)

    target = sys.argv[1]
    psm = sys.argv[2] if len(sys.argv) >= 3 else "3"
    width = int(sys.argv[3]) if len(sys.argv) >= 4 else 56

    if os.path.isdir(target):
        found = []
        for root, _, files in os.walk(target):
            for fn in sorted(files):
                if os.path.splitext(fn)[1].lower() in IMAGE_EXTS:
                    found.append(os.path.join(root, fn))
        print(f"フォルダ「{target}」内の全画像（計 {len(found)} 件）を解析します\n")
        for fp in found:
            analyze_single_image(fp, psm, True, width)
    elif os.path.isfile(target):
        analyze_single_image(target, psm, True, width)
    else:
        print(f"エラー: '{target}' が見つかりません。")
