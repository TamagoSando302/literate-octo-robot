import os

guide_path = os.path.expanduser("~/literate-octo-robot/PROJECT_MAP_AND_DATA_GUIDE.txt")

addon_text = """
■ 6. 全8機種の水平衝突半径（catalogHorizontalCollisionRadius）＆3D実測寸法一覧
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
================================================================================
"""

with open(guide_path, "r", encoding="utf-8") as f:
    content = f.read()

if "■ 6. 全8機種の水平衝突半径" not in content:
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(content.rstrip() + "\n" + addon_text)
    print("PROJECT_MAP_AND_DATA_GUIDE.txt への追記が完了しました！")
else:
    print("すでに追記済みです。")
