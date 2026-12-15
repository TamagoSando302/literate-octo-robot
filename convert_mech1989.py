import os, glob, shutil, zipfile

search_roots = [
    os.path.expanduser('~/storage/downloads'),
    os.path.expanduser('~/storage/shared'),
    os.path.expanduser('~/literate-octo-robot'),
]

# 1. ZIPファイルがあれば自動解凍（MechWarrior関連ZIPを優先）
extract_dir = os.path.expanduser('~/storage/downloads/MechWarrior_1989_AutoExtracted')
for root in search_roots:
    if not os.path.exists(root): continue
    for zpath in glob.glob(os.path.join(root, '**/*.[zZ][iI][pP]'), recursive=True):
        if 'Output' in zpath or '3D' in zpath: continue
        try:
            with zipfile.ZipFile(zpath, 'r') as zf:
                names = zf.namelist()
                if any(n.lower().endswith('.tbl') for n in names):
                    print(f"ZIPを発見して自動解凍中: {os.path.basename(zpath)}")
                    os.makedirs(extract_dir, exist_ok=True)
                    zf.extractall(extract_dir)
        except Exception:
            pass

# 2. 全フォルダから .TBL ファイルを自動収集
found_tbls = []
for root in search_roots:
    if not os.path.exists(root): continue
    for p in glob.glob(os.path.join(root, '**/*.[tT][bB][lL]'), recursive=True):
        dst = os.path.basename(p).upper()
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
        found_tbls.append(dst)

if not found_tbls:
    print("エラー: スマホ内に .TBL ファイルも、.TBL を含む .ZIP ファイルも見つかりませんでした。")
    print("ブラウザ等で元データの ZIP または .TBL を「ダウンロード」フォルダに保存してから再実行してください。")
    raise SystemExit(1)

print(f"検出された .TBL ファイル ({len(set(found_tbls))}件): {', '.join(sorted(set(found_tbls)))}")
os.makedirs(os.path.expanduser('~/storage/downloads/MechWarrior_1989_3D_Output'), exist_ok=True)

def make_rod_mesh(p0, p1, radius=0.025):
    ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
    length = (ux*ux + uy*uy + uz*uz) ** 0.5
    if length < 1e-6: return [], []
    dx, dy, dz = ux/length, uy/length, uz/length
    ax, ay, az = (0.0, 1.0, 0.0) if abs(dy) < 0.9 else (1.0, 0.0, 0.0)
    vx, vy, vz = dy*az - dz*ay, dz*ax - dx*az, dx*ay - dy*ax
    vl = (vx*vx + vy*vy + vz*vz) ** 0.5
    vx, vy, vz = (vx/vl)*radius, (vy/vl)*radius, (vz/vl)*radius
    wx, wy, wz = (dy*vz - dz*vy), (dz*vx - dx*vz), (dx*vy - dy*vx)
    offs = [(vx+wx,vy+wy,vz+wz), (-vx+wx,-vy+wy,-vz+wz), (-vx-wx,-vy-wy,-vz-wz), (vx-wx,vy-wy,vz-wz)]
    verts = [[p0[0]+ox, p0[1]+oy, p0[2]+oz] for ox, oy, oz in offs] + [[p1[0]+ox, p1[1]+oy, p1[2]+oz] for ox, oy, oz in offs]
    quads = [[0,3,2,1], [4,5,6,7], [0,1,5,4], [1,2,6,5], [2,3,7,6], [3,0,4,7]]
    return verts, quads




out_dir = os.path.expanduser('~/storage/downloads/MechWarrior_1989_3D_Output')
for z in glob.glob('MechWarrior_1989_*.zip'):
    dst_z = os.path.join(out_dir, z)
    shutil.move(z, dst_z)
    with zipfile.ZipFile(dst_z, 'r') as zf:
        zf.extractall(os.path.join(out_dir, os.path.splitext(z)[0]))
print("完了！保存先: Androidのダウンロード/MechWarrior_1989_3D_Output")
