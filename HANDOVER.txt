================================================================================
プロジェクト引き継ぎ書: MechWarrior (1989 MS-DOS) 解析・3D変換・AI開発環境
作成日: 2026-12-15
作業ディレクトリ: ~/literate-octo-robot (GitHub連携済み)
================================================================================

■ 1. Termux 開発環境とコマンド一覧
- AI起動コマンド: `start`（無料LLM + Claude Code を一発起動）
- 外部アプリ連携設定: `~/.termux/termux.properties` に `allow-external-apps = true` および `font-size = 14` を設定済み。
- 導入済み主要ツール:
  - Python 3 + `pygltflib`（3D GLB/STL 生成用）
  - `tesseract` (jpn+eng) + `imagemagick` (`magick`)（画像文字認識・前処理用）
  - `chafa` / `jp2a`（ターミナル内高精細カラーブロック・アスキーアート表示用）

■ 2. 自作スクリプトと用途（すべて ~/literate-octo-robot/ に保存済み）
1) `read_image.py`
   - 機能: 全15種の画像形式に対応した日英高精度OCR ＋ `chafa` による高精細プレビュー表示。
   - 使い方: `python3 ~/literate-octo-robot/read_image.py <画像パスまたはフォルダ> [PSMモード: 3または11]`
   - 単体ドット絵表示コマンド: `chafa --symbols block --dither none --size=56x36 <画像パス>`

2) `convert_mech1989.py`
   - 機能: リポジトリ内の公式パーサー (`Mech1989-Recoded-main/tools/mech89GL_viewer/mw1989_runtime_shape.py`) を呼び出し、1989年版 `.TBL` から直立ポーズ（レコード0〜5の6パーツ合体）の 3D STL と EGAカラー付き GLB を自動生成。
   - 特徴: `opcode == 0x80`（2頂点線分＝アンテナ・細い砲身・背部センサーフレーム）を半径 `0.04` の極細四角柱メッシュ（12三角形）へ自動変換して立体化。
   - 出力先: `/sdcard/Download/MechWarrior_1989_3D_Output/`（機種別サブフォルダに `機種名_FULL.stl` / `機種名_FULL.glb` / 個別パーツSTL）
   - 通常変換: `python3 ~/literate-octo-robot/convert_mech1989.py`
   - ダメージ＆部位破壊（腕もぎ・脚もぎ）変換:
     `python3 ~/literate-octo-robot/convert_mech1989.py --damage RightArm=lost,LeftArm=crit,Torso=warn`
     （部位名: `RightArm`, `LeftArm`, `RightLeg`, `LeftLeg`, `Torso`, `Head` / 状態: `ok`, `warn`(黄), `crit`(赤), `lost`(消滅)）

3) `preview_damage.py`
   - 機能: ミニメック図 (`SM_MECHS.BMP`) に8機種×9部位のダメージ矩形を適用してターミナル表示するシミュレーター。

4) `MEMORY.md`
   - 機能: Claude Code や Graphify Cloud が参照する日本語の共通技術記憶ファイル（本引き継ぎ書と同等の詳細仕様を格納）。

■ 3. 解明した 1989年版『MechWarrior』技術仕様とソースコード位置
※ベースコード: `Mech1989-Recoded-main/`

[A] 全10種の 3Dデータファイル（`.TBL`）内訳
- メック8機種（各 `record 0..5` の6パーツ `identityMatrix()` で直立ポーズ構成、以降のレコードは歩行・転倒アニメ全コマ）:
  - `BMAPCK.TBL`: バトルマスター（機種7）
  - `HAMPCK.TBL`: ウォーハンマー（機種6）
  - `MARPCK.TBL`: マローダー（機種5）
  - `LOCPCK.TBL`: ローカスト（機種0）
  - `RIFPCK.TBL`: ライフルマン（機種4）
  - `JENPCK.TBL`: ジェンナー（機種1）
  - `PHAPCK.TBL`: フェニックスホーク（機種2）
  - `SHAPCK.TBL`: シャドウホーク（機種3 / 全120レコード）
- メック以外の3Dオブジェクト（2種）:
  - `OTHPCK.TBL`（建物・ミサイル・爆破専用パック）:
    - `000..001`: 目標建物（基地ビル・施設）等の静的モデル
    - `002..007`: ミサイル・弾頭・飛翔体モデル（レーザー光線との空中迎撃判定にも使用 `src/battle/battle_world.cpp:13729`）
    - `008..009`: 爆破エフェクト（平面の瞬間エフェクトポリゴン `src/presentation/campaign_battle_gl_viewport.cpp:2251`）
  - `TERPCK.TBL`: 地形・岩・木などの環境3Dモデル
  - ※事前レンダリング済み三面図PNG格納先: `Mech1989-Recoded-main/research/extract/rendered_pck_type0_probe/`
- レーザー・PPC・弾丸: 3Dモデルはなく、発射口から着弾点への直線（Line）や点（Point）としてリアルタイム描画。

[B] 3Dポリゴン・線分（アンテナ）のバイナリ仕様
- 関連コード: `src/legacy3d/shape_parser.cpp` (190-235行 `classifyPrimitive`, 343行 `validIndices`, 590-636行 `buildGpuBatch`), `src/mech3d/mech_catalog.cpp`, `src/mech3d/model_assembly.cpp:643`
- プリミティブ分類: `opcode == 0x80 || indices.size() == 2` が線分（アンテナ・銃身・背部フレーム）。
- 頂点インデックス解決: 機体・レコードにより0始まりと1始まり（`minus1`）が混在するため `index_mode="auto"` で解決必須。
- 3D塗装色: プログラム側に機種別カラーテーブルはなく、各 `.TBL` 内の `primitive.shadeBytes`（`src/mech3d/model_geometry_patch.cpp:40`）にEGAカラー番号（0〜15）が直接格納されている。

[C] ミニメック図（`SM_MECHS.BMP` `56x49 px`）の描画・色変更パイプライン
- 実機アルゴリズム (`BTECH.EXE FUN_1000_6e44`): 枠内クリア後、下地に「部位ごとのダメージ色の四角形」を先にベタ塗りし、上から穴あきマスク状の `SM_MECHS.BMP` を `+1, +1` ずらして重ね貼り（透過ブリット）する。
- 1. 機種選択 (`src/main.cpp:10821`): `campaignCockpitTargetScanSpriteIndex(target->mechPresetId)` でスプライト番号（0〜7、目標建物は8）を決定。
- 2. 4bitパックピクセル展開 (`src/main.cpp:10864-10869`): 偶数Xは `(packed >> 4) & 0x0fu`、奇数Xは `packed & 0x0fu`。
- 3. 部位判定と8機種座標テーブル (`src/main.cpp:10881` -> `src/presentation/campaign_cockpit_compositor.cpp:743, 786`):
  - 並び順 `{x, y, width, height}`: `[0]LeftArm, [1]RightArm, [2]LeftLeg, [3]RightLeg, [4]CenterTorso, [5]CenterRear({0,0,0,0}), [6]LeftTorso, [7]RightTorso, [8]Head`
  - 最後（インデックス8）の `Head` が胴体との重複部分を上書きするルール。
  - 機種0: `{38,3,3,6}, {16,3,3,6}, {31,14,7,33}, {19,14,7,33}, {24,3,9,15}, {0,0,0,0}, {34,4,3,9}, {20,4,3,9}, {26,7,5,2}`
  - 機種1: `{39,6,7,8}, {10,6,7,8}, {31,18,6,28}, {19,18,6,28}, {23,4,10,17}, {0,0,0,0}, {33,4,5,13}, {18,4,5,13}, {23,10,10,4}`
  - 機種2: `{37,11,9,17}, {11,11,9,18}, {30,23,8,24}, {19,23,8,24}, {25,6,7,20}, {0,0,0,0}, {32,4,5,19}, {20,4,5,19}, {26,6,5,6}`
  - 機種3: `{38,7,6,18}, {13,7,6,29}, {28,22,10,25}, {19,22,9,25}, {24,6,9,20}, {0,0,0,0}, {31,4,7,23}, {20,6,7,20}, {26,3,5,6}`
  - 機種4: `{36,8,8,28}, {11,8,8,28}, {29,20,11,27}, {15,20,11,27}, {24,3,7,23}, {0,0,0,0}, {31,6,5,15}, {19,6,5,15}, {25,8,5,6}`
  - 機種5: `{38,10,4,16}, {14,10,4,16}, {28,26,12,21}, {16,26,12,21}, {23,12,11,15}, {0,0,0,0}, {33,7,3,18}, {18,7,5,18}, {23,4,10,8}`
  - 機種6: `{36,15,8,16}, {12,15,8,16}, {30,20,8,27}, {18,20,8,27}, {24,4,8,17}, {0,0,0,0}, {32,8,4,11}, {20,8,4,11}, {25,11,6,5}`
  - 機種7: `{38,7,6,23}, {13,7,6,34}, {30,23,7,24}, {20,23,7,24}, {25,12,7,14}, {0,0,0,0}, {32,3,5,19}, {20,9,5,13}, {26,4,5,8}`
- 4. 元画像色番号変換とダメージ閾値 (`campaign_cockpit_compositor.cpp:906-937`):
  - `sourceColorIndex == 3u`（シアン） -> `0u`（メックの黒い輪郭線へ強制変換）
  - `sourceColorIndex != 0u` -> スキャナー背景・矢印として元の色番号を維持
  - `sourceColorIndex == 0u`（黒シルエット） -> 部位の残存HP（装甲+内部構造の合計 `remaining / maximum`）に応じて差し替え:
    - 無傷 (`remaining >= maximum`): `7u`（白灰）
    - 中破 (`remaining > maximum / 2` / 50%超): `14u`（黄）
    - 大破 (`0 < remaining <= maximum / 2` / 50%以下): `4u`（赤）
    - 破壊 (`remaining == 0` または撃破済み): `0u`（黒）
- 5. 画面出力 (`src/main.cpp:10893`): `campaignBattleMapPalette_.bgra[colorIndex]` でBGRA色へ変換。

[D] 2D大型ドット絵（`152x193 px`）と3D・UIの連動関係
- 8種の大型ドット絵 (`LOC_000`, `JEN_000`, `PHO_000`, `SHA_000`, `RIF_000`, `MAR_000`, `WAR_000`, `BAT_000`) はメックラボ・カタログ専用の静止画でダメージ色変更はなし。
- 戦闘中は共通の部位HPデータを元に、①ミニメック図の色変化、②3Dモデルの腕もぎ・脚もぎ（`part_00`..`part_05` の消滅）、③武装MFDの文字色（白 `0xffffffff` -> 赤 `0xffaa0000` -> 破壊時黒 `0xff000000`）が完全連動する。
================================================================================
