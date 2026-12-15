import os
import glob
import shutil
import subprocess

repo_dir = os.path.expanduser("~/literate-octo-robot")
download_dir = "/sdcard/Download"
os.chdir(repo_dir)

txt_files = sorted(glob.glob(os.path.join(repo_dir, "*.txt")))
for src in txt_files:
    dst = os.path.join(download_dir, os.path.basename(src))
    shutil.copy2(src, dst)
    print(f"コピー完了: {os.path.basename(src)} -> {download_dir}/")

subprocess.run(["git", "add", "."], check=True)
status = subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()
if status:
    subprocess.run(["git", "commit", "-m", "Sync updated guides and scripts via sync_guides.py"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("GitHub へのプッシュ同期が完了しました！")
else:
    print("変更差分なし（すでに最新状態で同期済みです）。")
