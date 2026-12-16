"""MechWarrior (1989) Complete Reverse-Engineering Atlas (Ch.1-18)."""

class Mech1989SpecAtlas:
    """Structured specification registry generated from PROJECT_MAP_AND_DATA_GUIDE.md."""
    TOTAL_CHAPTERS = 19

    def chapter_01_spec(self) -> str:
        """■ 1. 3Dメックのパーツ定義・アニメーションレコード番号・組み立て"""
        return """■ 1. 3Dメックのパーツ定義・アニメーションレコード番号・組み立て
  - `src/mech3d/mech_catalog.cpp`
    * 30〜45行: `CatalogMechSpec` 構造体定義（`components`, `animationIds`, `deathFirstRecords`, `deathFrameCounts`）。
    * 47〜70行: `BMAPCK.TBL`（バトルマスター）定義（`deathFirstRecords = {{54}}`, `deathFrameCounts = {{5}}`）。
    * 71〜93行: `HAMPCK.TBL`（ウォーハンマー）定義（`deathFirstRecords = {{54}}`）。
    * 94〜116行: `MARPCK.TBL`（マローダー）定義（`deathFirstRecords = {{54}}`）。
    * 117〜139行: `LOCPCK.TBL`（ローカスト）定義（`deathFirstRecords = {{54}}`）。
    * 140〜162行: `RIFPCK.TBL`（ライフルマン）定義（`deathFirstRecords = {{54}}`）。
    * 163〜185行: `JENPCK.TBL`（ジェンナー）定義（`deathFirstRecords = {{54, 90}}`, `deathFrameCounts = {{6, 5}}` ※54=ジャンプ, 90=撃破）。
    * 186〜208行: `PHAPCK.TBL`（フェニックスホーク）定義（`deathFirstRecords = {{54, 90}}`）。
    * 209〜231行: `SHAPCK.TBL`（シャドウホーク）定義（`deathFirstRecords = {{54, 90}}`）。
    * 341〜348行: 全8機種の9部位アーマー＆内部構造（Internal Structure）初期値マスターテーブル。
  - `src/mech3d/model_assembly.cpp`
    * 643行 (`buildModelAssembly`): 6パーツ（`0:右腕, 1:左腕, 2:左脚, 3:右脚, 4:胴体, 5:頭`）の行列組み立て処理。
  - `src/mech3d/model_geometry_patch.cpp`
    * 40行: `.TBL` 内の `primitive.shadeBytes` から EGA 16色パレット番号（0〜15）を抽出する処理。"""

    def chapter_02_spec(self) -> str:
        """■ 2. `.TBL` バイナリ解凍・ポリゴン・線分（opcode 0x80）解析"""
        return """■ 2. `.TBL` バイナリ解凍・ポリゴン・線分（opcode 0x80）解析
  - `src/legacy3d/shape_parser.cpp`
    * 190〜235行 (`classifyPrimitive`): `opcode == 0x80 || indices.size() == 2` を線分（アンテナ・銃身・背部フレーム）として分類。
    * 343行 (`validIndices`): 0始まり（`raw`）と1始まり（`minus1`）の頂点インデックス自動判定。
    * 590〜636行 (`buildGpuBatch`): 頂点座標・色・法線のGPUバッチ生成。
  - `tools/mech89GL_viewer/mw1989_runtime_shape.py`
    * 上記 C++ パーサーを Python 化した公式パーサーモジュール（`convert_mech1989_all.py` が直接インポートして使用）。"""

    def chapter_03_spec(self) -> str:
        """■ 3. コックピット画面・ミニメック図（SM_MECHS.BMP）・ダメージ色変換"""
        return """■ 3. コックピット画面・ミニメック図（SM_MECHS.BMP）・ダメージ色変換
  - `src/main.cpp`
    * 10821行 (`campaignCockpitTargetScanSpriteIndex`): ターゲット機種IDからスプライト番号（0〜7、目標建物は8）を決定。
    * 10845〜10896行: `56x49 px` のピクセル描画ループ。偶数X=`(packed >> 4) & 0x0fu`、奇数X=`packed & 0x0fu` で4bit展開。
  - `src/presentation/campaign_cockpit_compositor.cpp`
    * 743行 (`kTargetScanDamageRects`): 全8機種×9部位（`LeftArm, RightArm, LeftLeg, RightLeg, CenterTorso, CenterRear, LeftTorso, RightTorso, Head`）の矩形座標テーブル。
    * 786行 (`campaignCockpitTargetScanPixelArmorSection`): ピクセル座標から部位を判定（最後に判定される `Head` が胴体重複部を上書き）。
    * 895〜938行 (`campaignCockpitTargetScanDisplayColorIndex`): 元色 `3u`(シアン)を輪郭線 `0u`(黒)へ変換し、元色 `0u`(黒シルエット)を部位HP割合に応じた色番号（無傷=`7u`, 中破=`14u`, 大破=`4u`, 破壊=`0u`）へ差し替え。"""

    def chapter_04_spec(self) -> str:
        """■ 4. 戦闘ロジック（ミサイル空中迎撃・爆破エフェクト）"""
        return """■ 4. 戦闘ロジック（ミサイル空中迎撃・爆破エフェクト）
  - `src/battle/battle_world.cpp`
    * 13729行 (`laser_ray_exact_OTHPCK_missile_model_intersection_`): レーザー光線とミサイル3Dモデル（`OTHPCK` 002..007）の厳密な空中迎撃当たり判定。
  - `src/presentation/campaign_battle_gl_viewport.cpp`
    * 2251行: 爆破エフェクト（`OTHPCK` 008..009 の平面瞬間ポリゴン）の描画制御。

【第3章】リポジトリ内の解析済みお宝データ（そのまま閲覧可能）
--------------------------------------------------------------------------------
- `Mech1989-Recoded-main/research/extract/rendered_pck_type0_probe/OTHPCK_TBL/`
  → 目標建物（000..001）・ミサイル弾頭（002..007）・爆破エフェクト（008..009）の三面図レンダリングPNG。
- `Mech1989-Recoded-main/research/extract/rendered_pck_type0_probe/TERPCK_TBL/`
  → 地形・岩・木などの環境オブジェクト三面図レンダリングPNG。
※ 今後、元の MS-DOS アーカイブから `OTHPCK.TBL` や `TERPCK.TBL` のバイナリ本体を入手して `/sdcard/Download` に保存すれば、
   メック8機種と同じ公式パーサー（`mw1989_runtime_shape.py`）で STL / GLB 化が可能。
================================================================================"""

    def chapter_05_spec(self) -> str:
        """■ 5. 機体当たり判定（射線レイキャスト・胴体3分割・腕もぎ判定消滅）"""
        return """■ 5. 機体当たり判定（射線レイキャスト・胴体3分割・腕もぎ判定消滅）
  - `src/battle/battle_hit_geometry.cpp` (18〜75行 `battleMechHitPose` / `battleMechHitPointToBind`)
    * 歩行アニメーションフレーム（`walkPoses`）と胴体旋回角（`torsoYaw`）をリアルタイム適用した
      3D三角形メッシュ（`posed.triangles`）を生成し、着弾座標は逆行列で立ちポーズ基準（`bindPose`）へ逆変換。
  - `src/battle/battle_world.cpp`
    * 6488〜6528行: 破壊済みパーツ（`hiddenComponentIds` / `disabledComponentIds`）の三角形をスキップ
      （腕もぎ・脚もぎ後は当たり判定も消滅）し、射線と全三角形の最小距離交差（`rayTriangleDistance`）を判定。
    * 6531〜6558行 (`provisionalTorsoSection`): 胴体（`Torso`）ヒット時、横幅（`minimumX..maximumX`）を3等分し、
      左1/3=`RightTorso`、右1/3=`LeftTorso`、中央1/3は射線の前後向き（`localDirection.z > 0.0` で `CenterRear`、
      `<= 0.0` で `CenterTorso`）へ自動振り分け。
    * 6560〜6570行 (`systemRoleForArmorSection`): 命中部位に応じたシステム障害連動（`Head`→`Cockpit`, `Arm`→`Weapons` 等）。
================================================================================"""

    def chapter_06_spec(self) -> str:
        """■ 6. 全8機種の水平衝突半径（catalogHorizontalCollisionRadius）＆3D実測寸法一覧"""
        return """■ 6. 全8機種の水平衝突半径（catalogHorizontalCollisionRadius）＆3D実測寸法一覧
  - `src/mech3d/mech_catalog.cpp` (876〜892行 `catalogHorizontalCollisionRadius`)
    * 計算式: `radius = std::max(width, depth) * 0.5f`
      （立ちポーズ3Dモデルの全幅 X と奥行き Z のうち、大きい方の半分が水平衝突半径になる）
  - 全8機種の実測寸法＆衝突判定半径一覧（1/64スケール基準）:
    * Marauder（マローダー）       : 全幅=8.66 / 全高=14.41 / 奥行=11.59 / 衝突半径=5.80（全機種最大）
    * BattleMaster（バトルマスター）: 全幅=8.44 / 全高=17.22 / 奥行= 4.38 / 衝突半径=4.22（全高最大）
    * Warhammer（ウォーハンマー）   : 全幅=7.50 / 全高=12.67 / 奥行= 3.73 / 衝突半径=3.75
    * Rifleman（ライフルマン）     : 全幅=7.19 / 全高=11.77 / 奥行= 3.64 / 衝突半径=3.59
    * Jenner（ジェンナー）         : 全幅=5.81 / 全高= 8.95 / 奥行= 5.61 / 衝突半径=2.91（全高最小）
    * Locust（ローカスト）         : 全幅=5.00 / 全高= 9.26 / 奥行= 5.81 / 衝突半径=2.91（全幅最小）
    * PhoenixHawk（フェニックス）   : 全幅=5.31 / 全高=10.00 / 奥行= 2.19 / 衝突半径=2.66（半径最小）
    * ShadowHawk（シャドウホーク）  : 全幅=5.31 / 全高= 9.69 / 奥行= 2.41 / 衝突半径=2.66（半径最小）
================================================================================"""

    def chapter_07_spec(self) -> str:
        """■ 7. 建物・地形・ミサイルの当たり判定アルゴリズム"""
        return """■ 7. 建物・地形・ミサイルの当たり判定アルゴリズム
  - `src/battle/battle_world.cpp`
    * 6438〜6454行 (`projectileTerrainContact`): 地面（`y <= 0.0`）との交差を `start.y / (start.y - end.y)` で線形補間して着弾判定。
    * 6455〜6463行 (`segmentConvexTerrainPrismContact`): 山・岩・一般建物（`terrainCollisionObstacles`）を「凸多角柱プリズム」として厳密な線分交差・視線遮蔽（LOS）を判定。
    * 12897〜13009行: ミサイル（`OTHPCK.TBL`）のターゲット追尾・目標喪失時の直進・サブステップごとの地形衝突判定。
    * 13729行 (`laser_ray_exact_OTHPCK_missile_model_intersection_`): レーザーによるミサイル3Dモデル（`OTHPCK` 002..007）の空中迎撃当たり判定。
  - `BattleShotTargetKind::Objective`: ミッション目標建物は通常の地形プリズムとは別枠で専用のHP・破壊判定（`objectiveCanTakeDamage`）を持つ。
================================================================================"""

    def chapter_08_spec(self) -> str:
        """■ 8. 建物・ミサイル・爆破・地形の3Dモデル仕様 (`OTHPCK_TBL` / `TERPCK_TBL`)"""
        return """■ 8. 建物・ミサイル・爆破・地形の3Dモデル仕様 (`OTHPCK_TBL` / `TERPCK_TBL`)
  - `src/legacy3d/shape_parser.cpp` (543〜552行) & `convert_props_and_terrain.py`
    * なぜミサイルと爆破のSTL/GLBが球体なのか:
      1989年MS-DOS実機（80286 CPU / EGA 16色）の処理負荷を極限まで下げるため、飛翔中のミサイル
      （`OTHPCK` 002〜007）や着弾・撃破時の爆発（`008`〜）はポリゴンではなく、中心頂点1つ＋半径（`radius`）
      だけで描画する「球体プリミティブ命令（`commandType == 1`）」で設計されているため。
    * 目標建物（`OTHPCK` 000〜001）および地形・岩・木・ピラミッド（`TERPCK_TBL` 00〜29）は通常の
      ポリゴン（`commandType == 0`）で構成されている。
================================================================================"""

    def chapter_09_spec(self) -> str:
        """■ 9. 全10武器の数値スペック・発射演出・サウンド（BGM/SE）仕様"""
        return """■ 9. 全10武器の数値スペック・発射演出・サウンド（BGM/SE）仕様
  - `src/mech3d/mech_catalog.cpp` (290〜320行 `originalWeaponDefinitionFields` / `BTECH.EXE DS:0EEC`)
    * 即時着弾型（`Immediate`、`battle_world.cpp:13074-13095`）:
      - `small_laser`  : 威力=3  / 基準値=80  / 発熱=1 / レンジ閾値={0, 2, 3, 4}
      - `medium_laser` : 威力=5  / 基準値=240 / 発熱=1 / レンジ閾値={0, 4, 7, 10}
      - `large_laser`  : 威力=8  / 基準値=640 / 発熱=2 / レンジ閾値={0, 6, 11, 16}
      - `machine_gun`  : 威力=2  / 基準値=0   / 発熱=1 / レンジ閾値={0, 2, 3, 4}（専用銃口フラッシュ）
      - `ppc`          : 威力=10 / 基準値=800 / 発熱=3 / レンジ閾値={3, 7, 13, 19}（最短射程3以下ペナルティ）
    * 飛翔体型（`OTHPCK 000`=砲弾、`OTHPCK 001`=ミサイル、`battle_module.cpp:457-461`）:
      - `ac5`          : 威力=5  / 基準値=800 / 発熱=4 / レンジ閾値={3, 7, 13, 19}（最短射程3以下ペナルティ）
      - `lrm5`         : 威力=5  / 基準値=160 / 発熱=1 / レンジ閾値={6, 8, 15, 22}（最短射程6以下ペナルティ）
      - `srm2`         : 威力=2  / 基準値=160 / 発熱=1 / レンジ閾値={0, 4, 7, 10}
      - `srm4`         : 威力=4  / 基準値=240 / 発熱=1 / レンジ閾値={0, 4, 7, 10}
      - `srm6`         : 威力=6  / 基準値=320 / 発熱=2 / レンジ閾値={0, 4, 7, 10}
  - サウンド＆BGM (`src/presentation/battle_audio.cpp` & `src/audio/original_music.cpp`)
    * 武器SEトークン: `ppc`=4, `ac5`=2, `lrm5/srm2/srm4/srm6`=3, `lasers/machine_gun`=1
    * 歩行SE: `180ms` × 8コマ（1440ms周期）の第3・第7コマ着地時に足音トークン `11` を再生
    * オリジナルBGM 5曲: `MECH.MUS`, `LAUNCH.MUS`, `MECHBAR.MUS`, `VICTORY.MUS`, `DEATH.MUS`
================================================================================"""

    def chapter_10_spec(self) -> str:
        """■ 10. プレイヤーのカメラ位置・視点揺れ＆機体の武器・ミサイル発射位置"""
        return """■ 10. プレイヤーのカメラ位置・視点揺れ＆機体の武器・ミサイル発射位置
  - プレイヤーのカメラ位置（`src/battle/battle_world.cpp` 6022〜6033行 `crosshairAimRay`）:
    * 向き: `heading = attacker.transform.headingRadians + torsoYawRadians`
    * X座標: `transform.x + sin(heading) * cockpitCameraForwardOffset`
    * Y座標: `transform.y + profile.aimOriginHeight + battleCockpitBobOffsetWorldUnits(...)`
      （`battle_hit_geometry.cpp` 70〜78行: 歩行時は `sin(2π * elapsed / cycleMs) * maxWorldUnits * speedRatio` で上下揺れ）
    * Z座標: `transform.z + cos(heading) * cockpitCameraForwardOffset`（中心より少し前方に配置）
  - 機体の武器・ミサイル発射位置（`src/battle/battle_module.cpp` 248〜270行）:
    * 当たり判定の基準射線（`shot.aimOrigin`）はカメラ（照準）起点から発射。
    * 見た目の発射位置は装備部位名（`locationId`）の先頭1文字で左右振り分け:
      - `L`（左腕・左胴）: `lateralSign = -1.0` / `R`（右腕・右胴）: `lateralSign = +1.0` / 中央: `0.0`
      - 機体向きの真横方向へ `kProvisionalMountLateralOffset = 70.0` だけずらした位置から射出。
================================================================================"""

    def chapter_11_spec(self) -> str:
        """■ 11. 全8機種ごとの武装発射位置（ハードポイント）・装甲・機動力・攻撃時挙動"""
        return """■ 11. 全8機種ごとの武装発射位置（ハードポイント）・装甲・機動力・攻撃時挙動
  - `src/mech3d/mech_catalog.cpp` (321〜420行 `kCatalogWeaponLoadouts` / `kCatalogDamageProfiles` / `kCatalogMobility`)
    * 攻撃モーションの有無: 全8機種とも専用の攻撃アニメーションフレームは存在せず（`Idle 1コマ` / `Walk 8コマ` /
      `Jump 6コマ` / `Death 5コマ` のみ）、現在の姿勢のまま上半身（`torsoYawRadians`）を照準へ旋回し、
      下記の搭載部位（`RA`/`LA`/`RT`/`LT`/`CT`/`HD`）の左右オフセット（`L=-70.0`, `R=+70.0`, `CT/HD=0.0`）から射出する。
    * 全8機種の武装搭載位置（発射位置）一覧:
      - Locust（3門）       : RA=MG×1, LA=MG×1, CT=Medium Laser×1
      - Jenner（5門）       : RA=Medium Laser×2, LA=Medium Laser×2, CT=SRM-4×1
      - Phoenix Hawk（5門） : RA=Large Laser×1 + Medium Laser×1, LA=Medium Laser×1 + MG×2
      - Shadow Hawk（4門）  : RA=Medium Laser×1, RT=LRM-5×1, LT=AC/5×1, HD=SRM-2×1（LA武装なし）
      - Rifleman（6門）     : RA=Large Laser×1 + AC/5×1, LA=Large Laser×1 + AC/5×1, RT=Medium Laser×1, LT=Medium Laser×1
      - Warhammer（9門）    : RA=PPC×1, LA=PPC×1, RT=SRM-6+M.Las+S.Las+MG, LT=M.Las+S.Las+MG
      - Marauder（5門）     : RA=PPC×1 + Medium Laser×1, LA=PPC×1 + Medium Laser×1, RT=AC/5×1
      - BattleMaster（10門）: RA=PPC×1, LA=MG×2, RT=Medium Laser×2, LT=SRM-6×1 + Medium Laser×4
================================================================================"""

    def chapter_12_spec(self) -> str:
        """■ 12. 機種ごとのプレイヤーアイレベル（カメラ高さ）＆コックピット窓サイズの違い"""
        return """■ 12. 機種ごとのプレイヤーアイレベル（カメラ高さ）＆コックピット窓サイズの違い
  - `src/mech3d/mech_catalog.cpp` (848〜873行 `catalogCockpitCameraHeight`)
    * アイレベルは全機種共通の固定値ではなく、機種ごとの3Dモデル実寸から自動算出される:
      `height = cockpit->worldBounds.center.y - instance.assembly.bounds.min.y`
      （足裏の接地面 `bounds.min.y` から、各機種のコックピット部位 `catalogCockpitComponentId` の
       上下中心 `worldBounds.center.y` までの実測高さがそのままプレイヤー視点高さになる）
  - `src/battle/battle_module.cpp` (603〜608行)
    * コックピット窓の横幅（`cockpitViewportWidth`）も重量級クラスごとに変化する:
      - 軽量級（Light: Locust, Jenner）        : `297 px`
      - 中量級（Medium: Phoenix Hawk, Shadow Hawk）: `301 px`
      - 重量・強襲級（Heavy / Assault 4機種）  : `320 px`
================================================================================"""

    def chapter_13_spec(self) -> str:
        """■ 13. レーザー＆PPCビームの描画・持続時間・空中迎撃仕様"""
        return """■ 13. レーザー＆PPCビームの描画・持続時間・空中迎撃仕様
  - `src/battle/battle_module.cpp` (200〜270行 `immediateBeamFromSnapshot`)
    * 対象武器: `small_laser`, `medium_laser`, `large_laser`, `ppc` の4種（`machine_gun` は銃口フラッシュのみ）。
    * 表示時間: `kProvisionalLifetimeTicks = 2u`（発射後 `1〜2` シミュレーションティックの間だけ表示）。
  - `src/presentation/campaign_battle_gl_viewport.cpp` (470〜510行 `mountedBeamForScene`)
    * 四角柱の3Dビームシェルとして描画。コックピット視点で銃口がカメラ後方にある場合は、左右・上下位置を
      維持したまま奥行きだけをニアクリップ前方（`25.0 + 5.0 = 30.0`）へ押し出して分裂表示を防止。
  - `src/battle/battle_world.cpp` (13722〜13741行)
    * レーザーの命中優先順位: ① 飛来ミサイル（空中迎撃） → ② 敵メック（3Dポリゴン） → ③ 目標建物。
================================================================================"""

    def chapter_14_spec(self) -> str:
        """■ 14. 全8機種の外部装甲9部位・内部構造8部位HP・速度・ジャンプジェット・弾薬・リロード完全表"""
        return """■ 14. 全8機種の外部装甲9部位・内部構造8部位HP・速度・ジャンプジェット・弾薬・リロード完全表
  - `src/mech3d/mech_catalog.cpp` (271〜408行 `BTECH.EXE DS:1178` & `MW_MAIN.EXE 0x00B865`)
    * 外部装甲9部位順: `LA, RA, LL, RL, CT, rear-CT, LT, RT, HD`
    * 内部構造8部位順: `LA, RA, LL, RL, CT, LT, RT, HD`
    * 全8機種 装甲・内部構造HP:
      - Locust       : 外部={4,4,8,8,10,6,8,8,16}       / 内部={3,3,4,4,6,5,5,6}
      - Jenner       : 外部={4,4,6,6,10,11,8,8,14}      / 内部={6,6,8,8,11,8,8,6}
      - Phoenix Hawk : 外部={10,10,15,15,23,13,18,18,18} / 内部={7,7,11,11,14,11,11,9}
      - Shadow Hawk  : 外部={16,16,16,16,23,20,18,18,27} / 内部={3,3,4,4,6,5,5,9}
      - Rifleman     : 外部={15,15,12,12,22,8,15,15,24}  / 内部={10,10,14,14,20,14,14,12}
      - Warhammer    : 外部={20,20,15,15,22,25,17,17,36} / 内部={11,11,15,15,22,15,15,12}
      - Marauder     : 外部={22,22,18,18,35,26,17,17,36} / 内部={12,12,16,16,23,16,16,12}
      - BattleMaster : 外部={24,24,26,26,40,27,28,28,36} / 内部={14,14,18,18,27,18,18,12}
    * 全8機種 速度・ジャンプジェット（容量 / 基数）・搭載弾薬（`AC5, LRM5, SRM2, SRM4, SRM6, MG`）:
      - Locust       : 速度=129 / JJ=なし (0/0基)   / 弾薬={0, 0, 0, 0, 0, 200}
      - Jenner       : 速度=118 / JJ=150 (3基)      / 弾薬={0, 0, 0, 25, 0, 0}
      - Phoenix Hawk : 速度=97  / JJ=180 (6基)      / 弾薬={0, 0, 0, 0, 0, 200}
      - Shadow Hawk  : 速度=86  / JJ=90 (3基)       / 弾薬={20, 24, 50, 0, 0, 0}
      - Rifleman     : 速度=64  / JJ=なし (0/0基)   / 弾薬={20, 0, 0, 0, 0, 0}
      - Warhammer    : 速度=64  / JJ=なし (0/0基)   / 弾薬={0, 0, 0, 0, 15, 200}
      - Marauder     : 速度=64  / JJ=なし (0/0基)   / 弾薬={20, 0, 0, 0, 0, 0}
      - BattleMaster : 速度=64  / JJ=なし (0/0基)   / 弾薬={0, 0, 0, 0, 30, 200}
    * 武器リロード（クールダウンティック数）: `machine_gun`=2 / `ac5, lrm5, srm2, srm4, srm6`=15 / `lasers, ppc`=30
================================================================================"""

    def chapter_15_spec(self) -> str:
        """■ 15. 開発ログ・AI会話履歴のバックアップ＆抽出レシピ（Google Takeout / Termux）"""
        return """■ 15. 開発ログ・AI会話履歴のバックアップ＆抽出レシピ（Google Takeout / Termux）
- Google データエクスポート（Takeout）で「マイ アクティビティ ＞ AI モード」をエクスポート（`002.zip` 側の `マイアクティビティ.html`）。
- 特定スレッドのみを `.txt` 抽出するワンライナー:
  `python3 -c 'import glob,re,html,zipfile; z=sorted(glob.glob("/sdcard/Download/takeout-*.zip"))[-1]; raw=zipfile.ZipFile(z).read([n for n in zipfile.ZipFile(z).namelist() if n.endswith(".html") and "アーカイブ概要" not in n][0]).decode("utf-8","ignore"); t=html.unescape(re.sub(r"<[^>]+>","\n",re.sub(r"<(script|style)[^>]*>.*?</\1>","",raw,flags=re.S|re.I))); c="\n".join(l.strip() for l in t.splitlines() if l.strip()); m=[x for x in re.split(r"(?=AI モード\n「|「[^」]+」を検索しました)",c) if re.search(r"f[lr]eellmapi\s+claude\s+導入",x[:200],re.I)]; open("/sdcard/Download/Freellmapi_Claude_Chat.txt","w",encoding="utf-8").write(m[0].split("="*40)[0].strip())'`
================================================================================"""

    def chapter_16_spec(self) -> str:
        """■ 16. ミニメック図（コックピットHUDダメージ表示）の正面視・左右対応ルール"""
        return """■ 16. ミニメック図（コックピットHUDダメージ表示）の正面視・左右対応ルール
  - 1989年実機のコックピット左下ダメージ図は「メックを正面から見た図」であるため、画面上の左右と
    機体部位配列（`[0:LA, 1:RA, 2:LL, 3:RL, 4:CT, 5:rCT, 6:LT, 7:RT, 8:HD]`）の左右が逆転する:
    * 画面の左側（負のX方向）＝ 機体の右半身: `1:RA`（右腕）, `7:RT`（右胴）, `3:RL`（右脚）
    * 画面の右側（正のX方向）＝ 機体の左半身: `0:LA`（左腕）, `6:LT`（左胴）, `2:LL`（左脚）
    * 画面の中央               ＝ `8:HD`（頭）, `4:CT`（中央胴）
  - 誤って画面左に `0:LA`、画面右に `1:RA` を割り当てると、被弾部位や武器喪失の左右表示が逆になるため注意。
- 3D空間の着弾座標 `(hitX, hitY, hitZ)` から左右・上下の9部位を正確に判定する計算式:
    * 機体向き `yaw = target.heading + torsoYaw`（前方ベクトル `(sin(yaw), cos(yaw))`）に対し、
      機体にとっての右方向内積を `rightDot = (hitX - target.x) * cos(yaw) - (hitZ - target.z) * sin(yaw)` とする。
    * `rightDot > 0` なら機体の右半身（`1:RA`, `7:RT`, `3:RL`）、`rightDot < 0` なら左半身（`0:LA`, `6:LT`, `2:LL`）。
    * 着弾高さ `hitY` の割合（全高比）で脚部（下半分）・胴体および腕（上半分・外側が腕）・頭部（最上部中央）へ
      振り分けることで、狙撃部位とミニメックHUDの変色が100%一致する。
- 3Dメッシュのパーツ非表示・欠損表示における左右紐づけの注意点:
    * 内部データ（`LL` / `RL`, `LA` / `RA`）とミニメック正面図（画面右側が `LL`/`LA`、画面左側が `RL`/`RA`）が
      一致していても、3Dモデル描画側で `left_leg` と `right_leg`（または左右の X 符号）が逆転していると、
      `LL` 破壊時に画面上で反対側の脚メッシュが消える現象が起きる。
    * 実装時は「正面から向かい合った状態で、画面右側にある3Dパーツ＝`LL`/`LA`、画面左側にある3Dパーツ＝`RL`/`RA`」
      となるよう 3D メッシュ名と部位コード（`LA`/`RA`/`LL`/`RL`）の対応を必ず統一すること。
================================================================================"""

    def chapter_17_spec(self) -> str:
        """■ 17. キャンペーン戦略・経済・修理・サルベージ・傭兵雇用（MW_MAIN.EXE DS=0x8d00）"""
        return """■ 17. キャンペーン戦略・経済・修理・サルベージ・傭兵雇用（MW_MAIN.EXE DS=0x8d00）
  - `src/battle/campaign_market.cpp` (31〜149行 `decodeOriginalMarketTables`)
    * メック基本価格テーブル: `MW_MAIN.EXE` `ds + 0x305f + i*2`（`ds = 0x8d00`）。
    * マーケット出品抽選: 惑星ランク `tier` に応じ最大 `12 / tier` 機を抽選（`roll<60`: light, `<90`: heavy, `>=90`: junk）。
  - `src/battle/campaign_repair.cpp` (5〜95行 `originalRepairTotalCost`)
    * シャーシ別修理単価ポインタ: `ds + 0x3c1b + chassis * 2`。
    * 修理単価補正: `adjusted = base + (base * factor / 100u)`（装甲・内部構造・損傷セクション合計に乗算）。
  - `src/battle/campaign_salvage.cpp` (47〜86行 `originalSalvageAward`)
    * シャーシID対応（`BTECH DS:09CC`）: `{0:Locust, 2:Jenner, 3:Phoenix Hawk, 4:Shadow Hawk, 6:Rifleman, 7:Warhammer, 8:Marauder, 9:BattleMaster}`。
    * 戦利品査定式: 残存状態 `condition <= 35` はスクラップ売却（`scrapTons * 10`）、`> 35` は機体売却（`((priceCoeff[tier-1]-1) * condition * basePrice + 500) / 1000`）。
  - `src/battle/campaign_recruitment.cpp` (25〜48行)
    * 全41名のパイロットプールから経済ランク `economyTier` に応じ `rng(9 - 2 * economyTier) + 1` 名を求人提示。
================================================================================"""

    def chapter_18_spec(self) -> str:
        """■ 18. 星系データ（146惑星）・歴史カレンダー進行・ダークウィング最終エンディング条件"""
        return """■ 18. 星系データ（146惑星）・歴史カレンダー進行・ダークウィング最終エンディング条件
  - `src/battle/campaign_contracts.cpp` (`kData = 0x8d00`)
    * 星系総数: 全 `146` 星系（`targetRatings[146]` は `kData + word(exe, kData + 0x6570 + i * 2) + 3`）。
    * 敵対部隊規模の上限: `opposition[0] + opposition[1] + opposition[2] <= 12`（最大3ランス12機）。
    * 歴史カレンダー閾値（`originalContractCalendarPolicy`）:
      - `3028年7月 dayCounter >= 40` 以降: 情勢変化ポリシー `{50, true}` へ移行。
      - `3030年` 以降（`year >= 3030`）: 終盤リミットポリシー `{75, false}` へ移行。
  - `src/battle/campaign_ending.h` (`MW_MAIN 1CF0..1D01`, `2317..2418`)
    * ダークウィング（Dark Wing）最終エンディング判定: `originalDarkWingEnding(result, context)` で `result == 0 && context == 99` のとき通常精算をバイパスしてエンディングへ突入。
    * エンディングデモ構成（`originalDarkWingEndingFrame`）: 全45フレーム（0〜4: 車両接近 / 5〜44: 群衆歓声＆トロフィー掲揚ループ）。
================================================================================"""


    def chapter_19_spec(self) -> str:
        """■ 19. 全8機種初期弾薬数・2D6被弾部位確率テーブル・敵AI射撃間隔"""
        return """
■ 19. 全8機種初期弾薬数・2D6被弾部位確率テーブル・敵AI射撃間隔（第19章・実機解析）
  1) 2D6 被弾部位確率テーブル（`battle_world.cpp:9825-9837` `originalAiLocation`）
     - 命中時は 2D6（出目 `2〜12` -> インデックス `0〜10`）を振り、攻撃方向（4方向）に応じ以下で決定:
       * 前面（Front） : `[4(CT), 1(RA), 1(RA), 3(RL), 7(RT), 4(CT), 6(LT), 2(LL), 0(LA), 0(LA), 8(HD)]`
         -> 出目7(16.7%)=CT, 出目6(13.9%)=RT, 出目8(13.9%)=LT, 出目12(2.8%)=HD, 両腕計約22.2%, 両脚計約19.4%
       * 背面（Rear）  : `[5(rCT), 1(RA), 1(RA), 3(RL), 7(RT), 5(rCT), 6(LT), 2(LL), 0(LA), 0(LA), 8(HD)]`
       * 右側面（Right）: `[6(LT), 2(LL), 0(LA), 0(LA), 2(LL), 6(LT), 4(CT), 5(rCT), 1(RA), 3(RL), 8(HD)]`
       * 左側面（Left） : `[7(RT), 3(RL), 1(RA), 1(RA), 3(RL), 7(RT), 4(CT), 5(rCT), 0(LA), 2(LL), 8(HD)]`
  2) 敵AIの2D6命中判定＆射撃間隔（`battle_world.cpp:9869-9914`, `13152-13215`）
     - 距離修正 `kRangeModifiers = {6, 2, 4, 6, 12}`、基本目標値 `target = (7 - gunnery) + rangeMod - 4`
       + 射手移動修正（最大+2）+ 標的移動修正（最大+3、静止標的 -1、建物 -2）を 2D6 で判定。
     - 射撃間隔（クールダウン）:
       * battle_world.h:2547: uint64_t weaponCooldownTicks = 3;
       * battle_world.h:2880: uint64_t weaponCooldownTicksRemaining = 0;
       * battle_world.h:2950: uint64_t weaponCooldownTicksRemaining = 0;
       * main.cpp:6935: pendingBattleStartParams_->weaponCooldownTicks = 3;
       * main.cpp:13887: params.weaponCooldownTicks = 3;
       * main.cpp:13993: params.weaponCooldownTicks = 3;
       * battle_world.cpp:1975: if (combatant.weaponCooldownTicksRemaining == 0 &&
       * battle_world.cpp:3294: snapshot.weaponCooldownTicksRemaining = combatant.weaponCooldownTicksRemaining;
       * battle_world.cpp:3366: weapon.cooldownTicksOnFire = params.weaponCooldownTicks;
       * battle_world.cpp:3403: combatant.weaponCooldownTicksRemaining =
  3) 全8機種・弾薬プール最大容量（`catalogAmmunitionProfile` / 6プール: `[0:MG, 1:AC2, 2:AC5, 3:SRM2, 4:LRM5, 5:Reserve]`）
     catalogAmmunitionProfile(
         const std::string& presetId) {
         const auto it = std::find_if(
             kCatalogAmmunitionProfiles.begin(),
             kCatalogAmmunitionProfiles.end(),
             [&presetId](const CatalogAmmunitionProfileSpec& spec) {
                 return matchesPreset(presetId, spec.presetId);
             });
         if (it == kCatalogAmmunitionProfiles.end()) {
             throw std::runtime_error(
                 "unknown mech ammunition profile: " + presetId);
         }
         return it->profile;
     }

  4) 全8機種別・初期＆最大弾薬数テーブル（`kCatalogAmmunitionProfiles` 実機データ）
     kCatalogAmmunitionProfiles{{
             {"locust", {{{0, 0, 0, 0, 0, 200}}}},
             {"jenner", {{{0, 0, 0, 25, 0, 0}}}},
             {"phoenix_hawk", {{{0, 0, 0, 0, 0, 200}}}},
             {"shadow_hawk", {{{20, 24, 50, 0, 0, 0}}}},
             {"rifleman", {{{20, 0, 0, 0, 0, 0}}}},
             {"warhammer", {{{0, 0, 0, 0, 15, 200}}}},
             {"marauder", {{{20, 0, 0, 0, 0, 0}}}},
             {"battlemaster", {{{0, 0, 0, 0, 30, 200}}}},
         }};
================================================================================
"""

class LocustSpec(Mech1989SpecAtlas):
    """Locust 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "Locust"

class JennerSpec(Mech1989SpecAtlas):
    """Jenner 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "Jenner"

class PhoenixHawkSpec(Mech1989SpecAtlas):
    """PhoenixHawk 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "PhoenixHawk"

class ShadowHawkSpec(Mech1989SpecAtlas):
    """ShadowHawk 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "ShadowHawk"

class RiflemanSpec(Mech1989SpecAtlas):
    """Rifleman 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "Rifleman"

class WarhammerSpec(Mech1989SpecAtlas):
    """Warhammer 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "Warhammer"

class MarauderSpec(Mech1989SpecAtlas):
    """Marauder 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "Marauder"

class BattleMasterSpec(Mech1989SpecAtlas):
    """BattleMaster 1989 BTECH.EXE armor, weapons, eye-level, and hitbox specification."""
    def get_chassis_name(self) -> str:
        return "BattleMaster"
