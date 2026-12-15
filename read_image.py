import os
import sys
import subprocess
import tempfile

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ppm", ".pgm", ".pbm",
    ".webp", ".tif", ".tiff", ".ico", ".svg", ".tga", ".pcx"
}

def analyze_single_image(img_path, psm_mode="3"):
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
    print(f"OCR文字: {ocr_text if ocr_text else '(文字なし)'}\n")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python3 read_image.py <画像ファイル または フォルダパス> [PSMモード: 3=自動, 11=UI/散在文字]")
        sys.exit(1)

    target = sys.argv[1]
    psm = sys.argv[2] if len(sys.argv) >= 3 else "3"

    if os.path.isdir(target):
        found = []
        for root, _, files in os.walk(target):
            for fn in sorted(files):
                if os.path.splitext(fn)[1].lower() in IMAGE_EXTS:
                    found.append(os.path.join(root, fn))
        print(f"フォルダ「{target}」内の全画像（計 {len(found)} 件）を解析します（モード: PSM {psm}）\n")
        for fp in found:
            analyze_single_image(fp, psm)
    elif os.path.isfile(target):
        analyze_single_image(target, psm)
    else:
        print(f"エラー: '{target}' が見つかりません。")
