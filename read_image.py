import os
import sys
import struct
import subprocess
import tempfile

if len(sys.argv) < 2:
    print("使い方: python3 read_image.py 画像ファイルパス [モード番号: 3=自動/長文, 6=ブロック, 11=バラバラの文字]")
    sys.exit(1)

img_path = sys.argv[1]
psm_mode = sys.argv[2] if len(sys.argv) >= 3 else "3"

# 1. 画像情報取得
size_info = "不明"
try:
    with open(img_path, "rb") as f:
        head = f.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", head[16:24])
            size_info = f"{w}x{h} px (PNG)"
        else:
            size_info = subprocess.check_output(["file", "-b", img_path], text=True).strip()
except Exception as e:
    size_info = str(e)

# 2. ImageMagickによる高精度化前処理（2倍拡大・白黒強調・余白追加）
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

# 3. Tesseract OCR 実行（日本語＋英語）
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

print(f"=== 高精度画像解析レポート: {img_path} ===")
print(f"画像情報: {size_info} / 解析モード: PSM {psm_mode}")
print("\n--- 読み取られた文字 (OCR) ---")
print(ocr_text if ocr_text else "(文字は検出されませんでした)")
