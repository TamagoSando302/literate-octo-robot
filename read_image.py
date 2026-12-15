import sys
import struct
import subprocess

if len(sys.argv) < 2:
    print("使い方: python3 read_image.py 画像ファイルパス")
    sys.exit(1)

img_path = sys.argv[1]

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

ocr_text = ""
try:
    res = subprocess.run(
        ["tesseract", img_path, "stdout", "-l", "eng", "--psm", "6"],
        capture_output=True, text=True
    )
    ocr_text = res.stdout.strip()
except Exception as e:
    ocr_text = f"OCRエラー: {e}"

print(f"=== 画像解析レポート: {img_path} ===")
print(f"画像情報: {size_info}")
print("\n--- 読み取られた文字 (OCR) ---")
print(ocr_text if ocr_text else "(文字は検出されませんでした)")
