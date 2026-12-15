====================================================================
MechWarrior (1989) 3DCGデータ(.TBL) 抽出・STL / GLB変換 完全再現ガイド
（静止STL一括出力版 ＋ ループ再生アニメーション付きGLB出力版 統合ガイド）
====================================================================

■ 1. 必要なURLリンク一覧（元データ・参考解析・実行環境・アプリ）
※将来同じ手順をゼロから再現する際は、以下のリンクから必要なファイルと環境を取得できます。

1. 元ゲームデータ（MS-DOS版 MechWarrior 1989 一式）
   - URL: https://archive.org/details/msdos_MechWarrior_1989
   - 入手手順: ページ内の「DOWNLOAD OPTIONS」にある「ZIP」（msdos_MechWarrior_1989.zip / 約4.2MB）をダウンロードして解凍します。

2. 3Dモデル構造の解析元プロジェクト（Mech1989: Recoded）
   - URL: https://github.com/madcatse/Mech1989-Recoded
   - 参照した解析ソースファイル名:
     * src/legacy3d/shape_parser.h
     * src/legacy3d/shape_parser.cpp
     * src/mech3d/mech_catalog.h
     * src/mech3d/mech_catalog.cpp
     * src/mech3d/model_geometry_patch.h
     * src/mech3d/model_geometry_patch.cpp
     * src/mech3d/model_assembly.h
     * src/mech3d/model_assembly.cpp

3. クラウドPython実行環境（Android対応・インストール不要）
   - URL: https://colab.research.google.com/

4. Android用3Dビューアアプリ（STL/GLB閲覧・アニメ再生用）
   - 3D Viewer (STL, OBJ, 3DS, GLB): https://play.google.com/store/apps/details?id=com.prograpps.viewer3d
   - Fast STL Viewer: https://play.google.com/store/apps/details?id=com.esap.stlviewer
   - Webブラウザ版 glTF/GLB ビューア: https://gltf-viewer.donmccurdy.com/

5. 続編『MechWarrior 2 (1995)』の抽出済みローポリゴン3Dモデル（比較・参考用）
   - URL: https://www.printables.com/model/541582-mechwarrior-2-mech-models


■ 2. 解凍したゲームフォルダ内の対象ファイル名（.TBL）とレコード構造
解凍したフォルダ内にある以下の8つの .TBL ファイルに、各バトルメックのローポリゴン3Dモデルと
各種アニメーションデータが格納されています。

【84レコード構成の5機種（ジャンプ機能なし）】
- BMAPCK.TBL : BattleMaster（バトルマスター）※左足欠損の自動修復（BattleMasterBindFeet）に対応
- HAMPCK.TBL : Warhammer（ウォーハンマー）
- MARPCK.TBL : Marauder（マローダー）
- LOCPCK.TBL : Locust（ローカスト）
- RIFPCK.TBL : Rifleman（ライフルマン）
  * レコード  0〜5  : 立ちポーズ（0:右腕 / 1:左腕 / 2:右脚 / 3:左脚 / 4:胴体 / 5:コックピット）
  * レコード  6〜53 : 歩行アニメーション（6パーツ × 各8フレーム ＝ 計48レコード）
  * レコード 54〜83 : 撃破・転倒アニメーション（6パーツ × 各5フレーム ＝ 計30レコード）

【120レコード構成の3機種（ジャンプジェット搭載機）】
- JENPCK.TBL : Jenner（ジェンナー）
- PHAPCK.TBL : Phoenix Hawk（フェニックスホーク）
- SHAPCK.TBL : Shadow Hawk（シャドウホーク）
  * レコード  0〜5  : 立ちポーズ（6パーツ）
  * レコード  6〜53 : 歩行アニメーション（6パーツ × 各8フレーム ＝ 計48レコード）
  * レコード 54〜89 : ジャンプアニメーション（6パーツ × 各6フレーム ＝ 計36レコード）
  * レコード 90〜119: 撃破・転倒アニメーション（6パーツ × 各5フレーム ＝ 計30レコード）


■ 3. Androidスマホ単体での再現手順（Google Colabを使用）

【ステップ1：Google Colab を開く】
1. スマホのブラウザ（Chromeなど）で https://colab.research.google.com/ を開きます。
2. 「ノートブックを新規作成」をタップします。

【ステップ2：元データ（.TBL）をアップロードする】
1. コード入力欄に以下の2行を貼り付けて、左側の再生ボタン（▶）を押します。

from google.colab import files
uploaded = files.upload()

2. 枠の下に表示される「ファイル選択」ボタンをタップし、CXファイルエクスプローラーなどから
   上記の .TBL ファイル（最大8個まで複数選択可）を選んでアップロードします。

【ステップ3：目的に合わせてコードを実行してダウンロードする】
- 「STL形式（静止コマ単位）」で欲しい場合 → 下記の【コード1】を実行します。
  出力ZIP: MechWarrior_1989_ALL_STL_PACK.zip（01_Idle / 02_Walk / 03_Jump / 04_Death フォルダ分け）
- 「GLB形式（色付き＆ループアニメーション再生）」で欲しい場合 → 下記の【コード2】を実行します。
  出力ZIP: MechWarrior_1989_Animated_GLB_Pack.zip（Walk / Jump / Death クリップ内蔵の .glb ファイル）


====================================================================
■ 【コード1】STL統合版：全4種類（立ち・歩行・ジャンプ・撃破）を一括STL出力
※ZIP内部で「01_Idle」「02_Walk」「03_Jump」「04_Death」のフォルダに自動整理されます。
====================================================================

import os
import struct
import zipfile
from google.colab import files

def u8(buf, off): return buf[off]
def u16le(buf, off): return struct.unpack_from('<H', buf, off)[0]
def s16le(buf, off): return struct.unpack_from('<h', buf, off)[0]
def u32le(buf, off): return struct.unpack_from('<I', buf, off)[0]

class LsbBitReader:
    def __init__(self, payload):
        self.payload, self.pos, self.current, self.bit = payload, 0, 0, 8
    def read_bits(self, nbits):
        val = 0
        for out_bit in range(nbits):
            if self.bit == 8:
                if self.pos >= len(self.payload): raise EOFError("End")
                self.current, self.pos, self.bit = self.payload[self.pos], self.pos + 1, 0
            if (self.current & (1 << self.bit)) != 0: val |= (1 << out_bit)
            self.bit += 1
        return val

def unpack_rle(payload, expected_size):
    out, pos = bytearray(), 0
    while pos < len(payload) and len(out) < expected_size:
        ctrl = payload[pos]; pos += 1
        if (ctrl & 0x80) != 0:
            count = payload[pos]; pos += 1
            out.extend([ctrl & 0x7F] * count)
        else:
            out.extend(payload[pos:pos+ctrl]); pos += ctrl
    return bytes(out[:expected_size])

def unpack_lzw(payload, expected_size):
    reader, table, out = LsbBitReader(payload), [None] * 4096, bytearray()
    nbits, free_code, old_code, last_byte, codes_at_width = 9, 257, -1, 0, 0
    while len(out) < expected_size:
        try:
            code = reader.read_bits(nbits); codes_at_width += 1
        except EOFError: break
        if code == 256:
            while (codes_at_width % 8) != 0:
                try: reader.read_bits(nbits); codes_at_width += 1
                except EOFError: break
            nbits, free_code, old_code, last_byte, codes_at_width = 9, 257, -1, 0, 0
            continue
        if old_code < 0:
            out.append(code & 0xFF); old_code = code; last_byte = code & 0xFF; continue
        decode_code, stack = code, []
        if decode_code >= free_code:
            stack.append(last_byte); decode_code = old_code
        while decode_code >= 256:
            entry = table[decode_code]
            if entry is None: break
            stack.append(entry[1]); decode_code = entry[0]
        stack.append(decode_code & 0xFF); last_byte = decode_code & 0xFF
        while stack and len(out) < expected_size: out.append(stack.pop())
        if free_code < 4096:
            table[free_code] = (old_code, last_byte); free_code += 1
            if free_code >= (1 << nbits) and nbits < 12: nbits += 1; codes_at_width = 0
        old_code = code
    return bytes(out)

def unpack_dynamix(data):
    if len(data) < 5: return data
    ctype, expected_size = data[0], u32le(data, 1)
    if ctype not in (0, 1, 2) or expected_size == 0 or expected_size > 64 * 1024 * 1024: return data
    payload = data[5:]
    return payload[:expected_size] if ctype == 0 else (unpack_rle(payload, expected_size) if ctype == 1 else unpack_lzw(payload, expected_size))

def parse_tbl_records(filepath):
    with open(filepath, 'rb') as f: raw = f.read()
    buf = unpack_dynamix(raw)
    pointers, off = [], 0
    while off + 3 < len(buf):
        p_off, p_seg = u16le(buf, off), u16le(buf, off + 2); off += 4
        if p_off == 0 and p_seg == 0: break
        pointers.append((p_off, p_seg, p_seg * 16 + p_off))
    records = []
    for idx, (p_off, p_seg, linear) in enumerate(pointers):
        if linear + 14 > len(buf): continue
        seg_base = p_seg * 16
        part_count, part_desc_ptr = u16le(buf, linear + 10), u16le(buf, linear + 12)
        part_desc_abs = seg_base + part_desc_ptr
        first_v_count, first_v_ptr = u8(buf, part_desc_abs + 1), u16le(buf, part_desc_abs + 2)
        v_abs = seg_base + first_v_ptr
        vertices = [[s16le(buf, v_abs + vi*6)*0.01, -s16le(buf, v_abs + vi*6 + 4)*0.01, s16le(buf, v_abs + vi*6 + 2)*0.01] for vi in range(first_v_count)]
        faces = []
        for pi in range(part_count):
            d = part_desc_abs + pi * 8
            var_count, var_ptr = u16le(buf, d + 4), u16le(buf, d + 6)
            if var_count == 0: continue
            vt_abs = seg_base + var_ptr
            cmd_count, cmd_abs = u16le(buf, vt_abs), seg_base + u16le(buf, vt_abs + 2)
            for ci in range(cmd_count):
                c = cmd_abs + ci * 8
                if u8(buf, c + 1) == 0:
                    prim_count, desc_abs = u16le(buf, c + 2), seg_base + u16le(buf, c + 4)
                    for pri in range(prim_count):
                        pd = desc_abs + pri * 8
                        opcode, q = u8(buf, pd), seg_base + u16le(buf, pd + 6)
                        raw_idx = []
                        while q < len(buf) and buf[q] != 0xFF: raw_idx.append(buf[q]); q += 1
                        if len(raw_idx) >= 2 and raw_idx[0] == raw_idx[1]: raw_idx = raw_idx[1:]
                        valid = [i for i in raw_idx if 0 <= i < len(vertices)]
                        if opcode != 0x80 and len(valid) >= 3: faces.append(valid)
        records.append({'vertices': vertices, 'faces': faces})
    return records

def calc_normal(v0, v1, v2):
    ux, uy, uz = v1[0]-v0[0], v1[1]-v0[1], v1[2]-v0[2]
    vx, vy, vz = v2[0]-v0[0], v2[1]-v0[1], v2[2]-v0[2]
    nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
    l = (nx*nx + ny*ny + nz*nz) ** 0.5
    return (nx/l, ny/l, nz/l) if l > 1e-9 else (0.0, 0.0, 1.0)

MECH_NAMES = {"BMAPCK":"BattleMaster","HAMPCK":"Warhammer","MARPCK":"Marauder","LOCPCK":"Locust","RIFPCK":"Rifleman","JENPCK":"Jenner","PHAPCK":"PhoenixHawk","SHAPCK":"ShadowHawk"}
def detect_mech_name(fn):
    u = os.path.basename(fn).upper()
    for k, n in MECH_NAMES.items():
        if k in u: return n, k
    s = os.path.splitext(u)[0]; return s, s

def build_triangles(records, rec_indices):
    tris = []
    for rec_idx in rec_indices:
        verts = records[rec_idx]['vertices']
        for face in records[rec_idx]['faces']:
            for j in range(1, len(face) - 1):
                v0, v1, v2 = verts[face[0]], verts[face[j]], verts[face[j+1]]
                tris.append((calc_normal(v0, v1, v2), v0, v1, v2))
    return tris

def write_stl(fp, title, tris):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "wb") as out:
        out.write(title.encode('ascii', errors='ignore').ljust(80, b'\x00'))
        out.write(struct.pack('<I', len(tris)))
        for n, v0, v1, v2 in tris:
            out.write(struct.pack('<3f3f3f3fH', n[0],n[1],n[2], v0[0],v0[1],v0[2], v1[0],v1[1],v1[2], v2[0],v2[1],v2[2], 0))

tbl_files = [f for f in os.listdir('.') if f.lower().endswith('.tbl')]
if not tbl_files:
    print("エラー: .TBLファイルが見つかりません。先に files.upload() でアップロードしてください。")

processed_keys = set()
export_items = []

for tbl in sorted(tbl_files):
    mech_name, key = detect_mech_name(tbl)
    if key in processed_keys: continue
    try:
        records = parse_tbl_records(tbl)
        if len(records) < 6: continue

        # 1. 立ちポーズ (レコード 0〜5) + BattleMaster左足欠損修復
        if key == "BMAPCK" and len(records[3]['vertices']) > 30:
            donor_verts = [[-v[0], v[1], v[2]] for v in records[3]['vertices'][30:]]
            records[2]['vertices'] = records[2]['vertices'][:30] + donor_verts
            for f in records[3]['faces']:
                if any(idx >= 30 for idx in f):
                    records[2]['faces'].append(list(reversed(f)))

        idle_path = f"out_stl/01_Idle/1989_{mech_name}_idle.stl"
        write_stl(idle_path, f"MW1989 {mech_name} Idle", build_triangles(records, range(6)))
        export_items.append((idle_path, f"01_Idle/1989_{mech_name}_idle.stl"))

        # 2. 歩行アニメーション (レコード 6〜53 / 全8フレーム)
        if len(records) >= 54:
            for frame in range(8):
                rec_indices = [6 + p * 8 + frame for p in range(6)]
                walk_path = f"out_stl/02_Walk/{mech_name}/1989_{mech_name}_walk_frame_{frame}.stl"
                write_stl(walk_path, f"MW1989 {mech_name} Walk {frame}", build_triangles(records, rec_indices))
                export_items.append((walk_path, f"02_Walk/{mech_name}/1989_{mech_name}_walk_frame_{frame}.stl"))

        # 3. ジャンプアニメーション (120レコード機のみ / レコード 54〜89 / 全6フレーム)
        is_jump_mech = key in ("JENPCK", "PHAPCK", "SHAPCK")
        if is_jump_mech and len(records) >= 90:
            for frame in range(6):
                rec_indices = [54 + p * 6 + frame for p in range(6)]
                jump_path = f"out_stl/03_Jump/{mech_name}/1989_{mech_name}_jump_frame_{frame}.stl"
                write_stl(jump_path, f"MW1989 {mech_name} Jump {frame}", build_triangles(records, rec_indices))
                export_items.append((jump_path, f"03_Jump/{mech_name}/1989_{mech_name}_jump_frame_{frame}.stl"))

        # 4. 撃破・転倒アニメーション (全5フレーム)
        base_death = 90 if is_jump_mech else 54
        if len(records) >= base_death + 30:
            for frame in range(5):
                src_frame = (4 - frame) if is_jump_mech else frame
                rec_indices = [base_death + p * 5 + src_frame for p in range(6)]
                death_path = f"out_stl/04_Death/{mech_name}/1989_{mech_name}_death_frame_{frame}.stl"
                write_stl(death_path, f"MW1989 {mech_name} Death {frame}", build_triangles(records, rec_indices))
                export_items.append((death_path, f"04_Death/{mech_name}/1989_{mech_name}_death_frame_{frame}.stl"))

        processed_keys.add(key)
        print(f"全モーションSTL抽出完了: {mech_name} (総レコード数: {len(records)})")
    except Exception as e:
        print(f"エラー ({tbl}): {e}")

if export_items:
    zip_name = "MechWarrior_1989_ALL_STL_PACK.zip"
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
        for local_path, arcname in export_items:
            zf.write(local_path, arcname)
    print(f"\n完了！合計 {len(processed_keys)} 機種 / {len(export_items)} 個のSTLファイルを {zip_name} にまとめました。")
    files.download(zip_name)


====================================================================
■ 【コード2】GLBアニメーション版：色付き＆ループ再生対応3Dファイル(.glb)一括生成
※1ファイルの中に「Walk」「Jump」「Death」の全モーションクリップとEGAカラーを収録します。
====================================================================

!pip install -q pygltflib

import os
import struct
import zipfile
import numpy as np
from google.colab import files
from pygltflib import (
    GLTF2, Scene, Node, Mesh, Primitive, Attributes,
    Buffer, BufferView, Accessor, Animation, AnimationSampler, AnimationChannel, AnimationChannelTarget,
    ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER, FLOAT, UNSIGNED_INT
)

def u8(buf, off): return buf[off]
def u16le(buf, off): return struct.unpack_from('<H', buf, off)[0]
def s16le(buf, off): return struct.unpack_from('<h', buf, off)[0]
def u32le(buf, off): return struct.unpack_from('<I', buf, off)[0]

class LsbBitReader:
    def __init__(self, payload):
        self.payload, self.pos, self.current, self.bit = payload, 0, 0, 8
    def read_bits(self, nbits):
        val = 0
        for out_bit in range(nbits):
            if self.bit == 8:
                if self.pos >= len(self.payload): raise EOFError("End")
                self.current, self.pos, self.bit = self.payload[self.pos], self.pos + 1, 0
            if (self.current & (1 << self.bit)) != 0: val |= (1 << out_bit)
            self.bit += 1
        return val

def unpack_rle(payload, expected_size):
    out, pos = bytearray(), 0
    while pos < len(payload) and len(out) < expected_size:
        ctrl = payload[pos]; pos += 1
        if (ctrl & 0x80) != 0:
            count = payload[pos]; pos += 1
            out.extend([ctrl & 0x7F] * count)
        else:
            out.extend(payload[pos:pos+ctrl]); pos += ctrl
    return bytes(out[:expected_size])

def unpack_lzw(payload, expected_size):
    reader, table, out = LsbBitReader(payload), [None] * 4096, bytearray()
    nbits, free_code, old_code, last_byte, codes_at_width = 9, 257, -1, 0, 0
    while len(out) < expected_size:
        try:
            code = reader.read_bits(nbits); codes_at_width += 1
        except EOFError: break
        if code == 256:
            while (codes_at_width % 8) != 0:
                try: reader.read_bits(nbits); codes_at_width += 1
                except EOFError: break
            nbits, free_code, old_code, last_byte, codes_at_width = 9, 257, -1, 0, 0
            continue
        if old_code < 0:
            out.append(code & 0xFF); old_code = code; last_byte = code & 0xFF; continue
        decode_code, stack = code, []
        if decode_code >= free_code:
            stack.append(last_byte); decode_code = old_code
        while decode_code >= 256:
            entry = table[decode_code]
            if entry is None: break
            stack.append(entry[1]); decode_code = entry[0]
        stack.append(decode_code & 0xFF); last_byte = decode_code & 0xFF
        while stack and len(out) < expected_size: out.append(stack.pop())
        if free_code < 4096:
            table[free_code] = (old_code, last_byte); free_code += 1
            if free_code >= (1 << nbits) and nbits < 12: nbits += 1; codes_at_width = 0
        old_code = code
    return bytes(out)

def unpack_dynamix(data):
    if len(data) < 5: return data
    ctype, expected_size = data[0], u32le(data, 1)
    if ctype not in (0, 1, 2) or expected_size == 0 or expected_size > 64 * 1024 * 1024: return data
    payload = data[5:]
    return payload[:expected_size] if ctype == 0 else (unpack_rle(payload, expected_size) if ctype == 1 else unpack_lzw(payload, expected_size))

EGA_PALETTE = [
    (0.0, 0.0, 0.0), (0.0, 0.0, 0.67), (0.0, 0.67, 0.0), (0.0, 0.67, 0.67),
    (0.67, 0.0, 0.0), (0.67, 0.0, 0.67), (0.67, 0.33, 0.0), (0.67, 0.67, 0.67),
    (0.33, 0.33, 0.33), (0.33, 0.33, 1.0), (0.33, 1.0, 0.33), (0.33, 1.0, 1.0),
    (1.0, 0.33, 0.33), (1.0, 0.33, 1.0), (1.0, 1.0, 0.33), (1.0, 1.0, 1.0),
]

def parse_tbl_records_colored(filepath):
    with open(filepath, 'rb') as f: raw = f.read()
    buf = unpack_dynamix(raw)
    pointers, off = [], 0
    while off + 3 < len(buf):
        p_off, p_seg = u16le(buf, off), u16le(buf, off + 2); off += 4
        if p_off == 0 and p_seg == 0: break
        pointers.append((p_off, p_seg, p_seg * 16 + p_off))
    records = []
    for idx, (p_off, p_seg, linear) in enumerate(pointers):
        if linear + 14 > len(buf): continue
        seg_base = p_seg * 16
        part_count, part_desc_ptr = u16le(buf, linear + 10), u16le(buf, linear + 12)
        part_desc_abs = seg_base + part_desc_ptr
        first_v_count, first_v_ptr = u8(buf, part_desc_abs + 1), u16le(buf, part_desc_abs + 2)
        v_abs = seg_base + first_v_ptr
        vertices = [[s16le(buf, v_abs + vi*6)*0.01, -s16le(buf, v_abs + vi*6 + 4)*0.01, s16le(buf, v_abs + vi*6 + 2)*0.01] for vi in range(first_v_count)]
        faces = []
        for pi in range(part_count):
            d = part_desc_abs + pi * 8
            var_count, var_ptr = u16le(buf, d + 4), u16le(buf, d + 6)
            if var_count == 0: continue
            vt_abs = seg_base + var_ptr
            cmd_count, cmd_abs = u16le(buf, vt_abs), seg_base + u16le(buf, vt_abs + 2)
            for ci in range(cmd_count):
                c = cmd_abs + ci * 8
                if u8(buf, c + 1) == 0:
                    prim_count, desc_abs = u16le(buf, c + 2), seg_base + u16le(buf, c + 4)
                    for pri in range(prim_count):
                        pd = desc_abs + pri * 8
                        opcode = u8(buf, pd)
                        shade = ((u8(buf, pd+1) + u8(buf, pd+2) + u8(buf, pd+3) + u8(buf, pd+4) + 2) // 4) & 0x0F
                        rgb = EGA_PALETTE[shade]
                        q = seg_base + u16le(buf, pd + 6)
                        raw_idx = []
                        while q < len(buf) and buf[q] != 0xFF: raw_idx.append(buf[q]); q += 1
                        if len(raw_idx) >= 2 and raw_idx[0] == raw_idx[1]: raw_idx = raw_idx[1:]
                        valid = [i for i in raw_idx if 0 <= i < len(vertices)]
                        if opcode != 0x80 and len(valid) >= 3:
                            faces.append((valid, rgb))
        records.append({'vertices': vertices, 'faces': faces})
    return records

def build_frame_mesh_data(records, rec_indices):
    pos_list, col_list, idx_list = [], [], []
    v_count = 0
    for rec_idx in rec_indices:
        verts = records[rec_idx]['vertices']
        for face, rgb in records[rec_idx]['faces']:
            start_v = v_count
            for vi in face:
                pos_list.append(verts[vi])
                col_list.append(rgb)
                v_count += 1
            for j in range(1, len(face) - 1):
                idx_list.extend([start_v, start_v + j, start_v + j + 1])
    if not pos_list:
        return np.zeros((3, 3), dtype=np.float32), np.ones((3, 3), dtype=np.float32), np.array([0, 1, 2], dtype=np.uint32)
    return np.array(pos_list, dtype=np.float32), np.array(col_list, dtype=np.float32), np.array(idx_list, dtype=np.uint32)

def create_animated_glb(out_path, records, anim_clips):
    gltf = GLTF2(scene=0)
    gltf.scenes = [Scene(nodes=[0])]
    root_node = Node(name="MechRoot", children=[])
    gltf.nodes = [root_node]
    gltf.meshes = []
    gltf.accessors = []
    gltf.bufferViews = []
    gltf.animations = []

    binary_blob = bytearray()

    def add_buffer_data(arr, target=None):
        raw_bytes = arr.tobytes()
        offset = len(binary_blob)
        binary_blob.extend(raw_bytes)
        while len(binary_blob) % 4 != 0:
            binary_blob.append(0)
        bv_idx = len(gltf.bufferViews)
        gltf.bufferViews.append(BufferView(buffer=0, byteOffset=offset, byteLength=len(raw_bytes), target=target))
        return bv_idx

    clip_node_groups = []
    for clip_name, frame_rec_lists, dt in anim_clips:
        frame_nodes = []
        for f_idx, rec_list in enumerate(frame_rec_lists):
            pos_arr, col_arr, idx_arr = build_frame_mesh_data(records, rec_list)
            bv_pos = add_buffer_data(pos_arr, ARRAY_BUFFER)
            bv_col = add_buffer_data(col_arr, ARRAY_BUFFER)
            bv_idx = add_buffer_data(idx_arr, ELEMENT_ARRAY_BUFFER)

            acc_pos = len(gltf.accessors)
            gltf.accessors.append(Accessor(
                bufferView=bv_pos, componentType=FLOAT, count=len(pos_arr), type="VEC3",
                min=pos_arr.min(axis=0).tolist(), max=pos_arr.max(axis=0).tolist()
            ))
            acc_col = len(gltf.accessors)
            gltf.accessors.append(Accessor(
                bufferView=bv_col, componentType=FLOAT, count=len(col_arr), type="VEC3"
            ))
            acc_idx = len(gltf.accessors)
            gltf.accessors.append(Accessor(
                bufferView=bv_idx, componentType=UNSIGNED_INT, count=len(idx_arr), type="SCALAR"
            ))

            mesh_idx = len(gltf.meshes)
            gltf.meshes.append(Mesh(primitives=[Primitive(
                attributes=Attributes(POSITION=acc_pos, COLOR_0=acc_col),
                indices=acc_idx
            )]))

            node_idx = len(gltf.nodes)
            gltf.nodes.append(Node(name=f"{clip_name}_f{f_idx}", mesh=mesh_idx, scale=[0.0, 0.0, 0.0]))
            root_node.children.append(node_idx)
            frame_nodes.append(node_idx)
        clip_node_groups.append((clip_name, frame_nodes, dt))

    all_frame_nodes = [n for _, nodes, _ in clip_node_groups for n in nodes]

    for clip_name, active_nodes, dt in clip_node_groups:
        n_frames = len(active_nodes)
        times = np.array([i * dt for i in range(n_frames + 1)], dtype=np.float32)
        bv_time = add_buffer_data(times)
        acc_time = len(gltf.accessors)
        gltf.accessors.append(Accessor(
            bufferView=bv_time, componentType=FLOAT, count=len(times), type="SCALAR",
            min=[float(times[0])], max=[float(times[-1])]
        ))

        samplers = []
        channels = []
        for node_idx in all_frame_nodes:
            scales = np.zeros((n_frames + 1, 3), dtype=np.float32)
            if node_idx in active_nodes:
                active_f = active_nodes.index(node_idx)
                scales[active_f] = [1.0, 1.0, 1.0]
                if active_f == 0:
                    scales[n_frames] = [1.0, 1.0, 1.0]
            bv_scale = add_buffer_data(scales)
            acc_scale = len(gltf.accessors)
            gltf.accessors.append(Accessor(
                bufferView=bv_scale, componentType=FLOAT, count=len(scales), type="VEC3"
            ))
            s_idx = len(samplers)
            samplers.append(AnimationSampler(input=acc_time, output=acc_scale, interpolation="STEP"))
            channels.append(AnimationChannel(
                sampler=s_idx, target=AnimationChannelTarget(node=node_idx, path="scale")
            ))

        gltf.animations.append(Animation(name=clip_name, samplers=samplers, channels=channels))

    gltf.buffers = [Buffer(byteLength=len(binary_blob))]
    gltf.set_binary_blob(bytes(binary_blob))
    gltf.save_binary(out_path)

MECH_NAMES = {"BMAPCK":"BattleMaster","HAMPCK":"Warhammer","MARPCK":"Marauder","LOCPCK":"Locust","RIFPCK":"Rifleman","JENPCK":"Jenner","PHAPCK":"PhoenixHawk","SHAPCK":"ShadowHawk"}
def detect_mech_name(fn):
    u = os.path.basename(fn).upper()
    for k, n in MECH_NAMES.items():
        if k in u: return n, k
    s = os.path.splitext(u)[0]; return s, s

tbl_files = [f for f in os.listdir('.') if f.lower().endswith('.tbl')]
if not tbl_files:
    print("エラー: .TBLファイルが見つかりません。先に files.upload() でアップロードしてください。")

processed_keys, generated_glbs = set(), []

for tbl in sorted(tbl_files):
    mech_name, key = detect_mech_name(tbl)
    if key in processed_keys: continue
    try:
        records = parse_tbl_records_colored(tbl)
        if len(records) < 54: continue

        # BattleMasterの左足欠損修復
        if key == "BMAPCK" and len(records[3]['vertices']) > 30:
            donor_verts = [[-v[0], v[1], v[2]] for v in records[3]['vertices'][30:]]
            records[2]['vertices'] = records[2]['vertices'][:30] + donor_verts
            for f, rgb in records[3]['faces']:
                if any(idx >= 30 for idx in f):
                    records[2]['faces'].append((list(reversed(f)), rgb))

        anim_clips = []
        # 1. 歩行アニメーション (8フレーム / 0.18秒間隔)
        walk_frames = [[6 + p * 8 + f for p in range(6)] for f in range(8)]
        anim_clips.append(("Walk", walk_frames, 0.18))

        # 2. ジャンプアニメーション (対応3機種のみ / 6フレーム / 0.15秒間隔)
        is_jump_mech = key in ("JENPCK", "PHAPCK", "SHAPCK")
        if is_jump_mech and len(records) >= 90:
            jump_frames = [[54 + p * 6 + f for p in range(6)] for f in range(6)]
            anim_clips.append(("Jump", jump_frames, 0.15))

        # 3. 撃破・転倒アニメーション (5フレーム / 0.25秒間隔)
        base_death = 90 if is_jump_mech else 54
        if len(records) >= base_death + 30:
            death_frames = []
            for f in range(5):
                src_f = (4 - f) if is_jump_mech else f
                death_frames.append([base_death + p * 5 + src_f for p in range(6)])
            anim_clips.append(("Death", death_frames, 0.25))

        out_glb = f"1989_{mech_name}_Animated.glb"
        create_animated_glb(out_glb, records, anim_clips)
        generated_glbs.append(out_glb)
        processed_keys.add(key)
        print(f"アニメーション付きGLB生成完了: {out_glb} (収録クリップ: {[c[0] for c in anim_clips]})")
    except Exception as e:
        print(f"エラー ({tbl}): {e}")

if generated_glbs:
    zip_name = "MechWarrior_1989_Animated_GLB_Pack.zip"
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
        for glb in generated_glbs:
            zf.write(glb)
    print(f"\n完了！全 {len(generated_glbs)} 機種のアニメーション付き3Dファイルを {zip_name} にまとめました！")
    files.download(zip_name)
