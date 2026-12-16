================================================================================
  自作4大スクリプト 超わかりやすい実践コマンド例文＆完全指南書 [決定版]
  ― convert_mech1989_all.py / minimech_template.py / preview_damage.py / read_image.py ―
================================================================================

================================================================================
【1】 convert_mech1989_all.py（3Dモデル STL / GLB 作成スクリプト）
================================================================================
■ どんなスクリプト？
1989年版『MechWarrior』のデータから、全8機種の3Dモデル（単色 .stl と
色付き .glb）を stl/ と glb/ のフォルダに自動整理して作り出すメインツールです。

■ そのままコピペで使える！超わかりやすい実践例文（7パターン）

  ▼ 例文1：まずは基本！全8機種の「無傷・直立ポーズ」をまとめて3D化する
  python3 ~/literate-octo-robot/convert_mech1989_all.py
  → 結果：`/sdcard/Download/MechWarrior_1989_3D_Output/<機種名>/stl/` と `glb/` に
          全8機種の綺麗な立ちポーズ3Dモデルが出来上がります。

  ▼ 例文2：全部入り！全8機種の「立ち・歩行・ジャンプ・撃破」全130コマを一気に作る
  python3 ~/literate-octo-robot/convert_mech1989_all.py --all-frames
  → 結果：`01_Idle`（立ち）、`02_Walk`（歩行8コマ）、`03_Jump`（ジャンプ6コマ）、
          `04_Death`（撃破5コマ）のフォルダに分かれて全コマ一気に出力されます。

  ▼ 例文3：歩いている途中のポーズ（3コマ目）だけピンポイントで作る
  python3 ~/literate-octo-robot/convert_mech1989_all.py --mode walk --frame 3
  → 結果：足を踏み出して歩いている瞬間の3Dモデルが出力されます（frameは 0〜7）。

  ▼ 例文4：ジャンプジェットで空中に飛び上がったポーズ（2コマ目）を作る
  python3 ~/literate-octo-robot/convert_mech1989_all.py --mode jump --frame 2
  → 結果：空中で姿勢を制御している瞬間の3Dモデルが出力されます（frameは 0〜5）。

  ▼ 例文5：ボロボロのダメージ塗装！右腕を真っ赤（大破）、胴体を黄色（中破）にする
  python3 ~/literate-octo-robot/convert_mech1989_all.py --damage RightArm=crit,Torso=warn
  → 結果：GLB（色付き3D）を開くと、右腕が赤色・胴体が黄色に塗装された状態になります。

  ▼ 例文6：部位破壊（腕もぎ・脚もぎ）！右腕と左脚をもぎ取った3Dモデルを作る
  python3 ~/literate-octo-robot/convert_mech1989_all.py --damage RightArm=lost,LeftLeg=lost
  → 結果：右腕と左脚のパーツが3Dモデルから消滅した「片腕・片脚状態」が作れます。

  ▼ 例文7：実戦の激闘再現！「右腕もぎ＋左腕真っ赤」のまま歩く・飛ぶ全130コマを一括作成
  python3 ~/literate-octo-robot/convert_mech1989_all.py --all-frames --damage RightArm=lost,LeftArm=crit
  → 結果：右腕をもぎ取られたまま歩き、ジャンプする全アニメーションが一気に作れます。

  ※使える部位名：RightArm(右腕), LeftArm(左腕), RightLeg(右脚), LeftLeg(左脚), Torso(胴体), Head(頭)
  ※使える状態名：ok(無傷), warn(黄色・中破), crit(赤色・大破), lost(消滅・腕もぎ)

================================================================================
【2】 minimech_template.py（数字を書き換えるだけ！ミニメック図テンプレート）
================================================================================
■ どんなスクリプト？
難しいコマンドを打たずに、ファイルの中の「機種番号（0〜7）」と「パーツの数字（0〜3）」を
書き換えて実行するだけで、好きなダメージ状態のミニメック図を作れるテンプレートです。

■ 使い方と実践例文

  ▼ 例文1：今の設定のまま実行してミニメック図を表示する（原寸PNGも自動保存）
  python3 ~/literate-octo-robot/minimech_template.py
  → 結果：画面にカラーブロック図が表示され、同時に `/sdcard/Download/minimech_preview.png` に
          1ピクセルのボケもない超高画質PNG画像が保存されます。

  ▼ 例文2：保存された超高画質PNGを Android の画像ビューアで大きく開く
  termux-open /sdcard/Download/minimech_preview.png
  → 結果：スマホのギャラリー等の画像アプリが立ち上がり、ドット絵を拡大してくっきり見られます。

  ▼ 例文3：数字を書き換えて自分好みのダメージ図を作る（nanoエディタで開く場合）
  nano ~/literate-octo-robot/minimech_template.py
  → ファイル内の数字を以下のように書き換えて保存（Ctrl+O → Enter → Ctrl+X）します：
    ・MECH_ID = 7（0:ローカスト / 1:ジェンナー / 2:フェニックス / 3:シャドウ / 4:ライフルマン / 5:マローダー / 6:ウォーハンマー / 7:バトルマスター）
    ・パーツの数字：0 = 無傷（白灰） / 1 = 少し傷（黄色） / 2 = ボロボロ（赤色） / 3 = 破壊（黒色）

================================================================================
【3】 preview_damage.py（コマンド1行でミニメック図の色を変えるツール）
================================================================================
■ どんなスクリプト？
テンプレートファイルを書き換えずに、コマンド1行の指定だけで好きな機種・好きな部位の
ミニメック図をその場でサッと表示するツールです。

■ そのままコピペで使える！超わかりやすい実践例文（4パターン）

  ▼ 例文1：バトルマスター（7番）の「頭（コックピット）だけ真っ赤」にする
  python3 ~/literate-octo-robot/preview_damage.py 7 Head=crit

  ▼ 例文2：シャドウホーク（3番）の「右腕を黄色・左脚を赤・右脚を黒（破壊）」にする
  python3 ~/literate-octo-robot/preview_damage.py 3 RightArm=warn,LeftLeg=crit,RightLeg=dead

  ▼ 例文3：ローカスト（0番）を「新品ピカピカ（無傷・全身白灰）」で表示する
  python3 ~/literate-octo-robot/preview_damage.py 0 Head=ok

  ▼ 例文4：全8機種（0〜7番）のダメージ図を一気に連続表示して見比べる
  for i in 0 1 2 3 4 5 6 7; do python3 ~/literate-octo-robot/preview_damage.py $i; done

================================================================================
【4】 read_image.py（＆ chafa）（画像の文字読み取り＆プレビューツール）
================================================================================
■ どんなスクリプト？
画像の中の文字（日本語・英語）を読み取りつつ、Termuxの画面にプレビュー表示するツールです。

■ そのままコピペで使える！超わかりやすい実践例文（4パターン）

  ▼ 例文1：ダウンロードフォルダにある画像の文字を読み取ってプレビューする
  python3 ~/literate-octo-robot/read_image.py /sdcard/Download/test.png

  ▼ 例文2：ゲームの計器やステータス画面など、文字や数字が散らばった画像を読み取る（PSM 11）
  python3 ~/literate-octo-robot/read_image.py /sdcard/Download/cockpit.png 11
  → ポイント：後ろに `11` をつけると、バラバラに配置された数値や英語の認識率がアップします。

  ▼ 例文3：フォルダ内の画像をまとめて連続で読み取る
  python3 ~/literate-octo-robot/read_image.py /sdcard/Download/Images/

  ▼ 例文4：レトロゲームのドット絵を四角ブロックでボソボソさせずに原寸風プレビューする
  chafa --symbols block --dither none --size=56x36 /sdcard/Download/minimech_preview.png
================================================================================

================================================================================
【追記】同時に2つ以上の部位を変える＆任意保存のコマンド例文集
================================================================================
■ 1. `preview_damage.py` で同時に複数部位を変える（カンマ `,` でつなげるだけ！）
  ※通常は画面表示のみ。画像表示後に「画像を保存しますか？ [y/n]: 」と聞いてくるので、`y` を押したときだけ PNG 保存されます。

  ▼ 例A：バトルマスター（7番）の「頭を赤」＋「中央胴を黄色」の2箇所を同時に変える
  python3 ~/literate-octo-robot/preview_damage.py 7 Head=crit,CenterTorso=warn

  ▼ 例B：ウォーハンマー（6番）の「両腕を黄色」＋「左脚を黒（破壊）」の3箇所を同時に変える
  python3 ~/literate-octo-robot/preview_damage.py 6 LeftArm=warn,RightArm=warn,LeftLeg=dead

  ▼ 例C：マローダー（5番）の「右半身3箇所（右腕・右胴・右脚）を同時に真っ赤」にしてPNG保存もする
  python3 ~/literate-octo-robot/preview_damage.py 5 RightArm=crit,RightTorso=crit,RightLeg=crit --save

■ 2. `convert_mech1989_all.py`（3Dモデル）で同時に複数部位を変える（カンマ `,` でつなげるだけ！）
  ▼ 例A：「右腕もぎ（lost）」＋「左腕大破（crit）」＋「胴体中破（warn）」の3箇所を同時に変える
  python3 ~/literate-octo-robot/convert_mech1989_all.py --damage RightArm=lost,LeftArm=crit,Torso=warn

  ▼ 例B：「両腕もぎ（lost）」＋「頭を赤（crit）」にした3Dモデルを作る
  python3 ~/literate-octo-robot/convert_mech1989_all.py --damage RightArm=lost,LeftArm=lost,Head=crit
================================================================================

================================================================================
【最終補遺】知っておくと超便利な小ワザ・トラブル回避術（完結編）
================================================================================
■ 1. `[y/n]` の保存確認をスキップして全8機種を一気に連続表示するワザ
  `yes n |` を先頭につけると、保存確認に自動で `n` と答えて連続表示できます。
  for i in 0 1 2 3 4 5 6 7; do yes n | python3 ~/literate-octo-robot/preview_damage.py $i; done

■ 2. 保存した `minimech_preview.png` がスマホのギャラリーに出てこないとき
  Android のメディアスキャン待ちで一覧に反映されない場合は、以下の1行で直接開けます。
  termux-open /sdcard/Download/minimech_preview.png

■ 3. ターミナルでの最大横幅の鉄則
  `chafa` で画像を表示するときは `--size=56x28`（または `56x36`）を上限にすること。
  `80` などに広げるとスマホ画面の横幅を超えて折り返され、絵が段違いに崩れます。
================================================================================

--------------------------------------------------------------------------------
■ 5. 建物・ミサイル・爆破・地形3D変換ツール (`convert_props_and_terrain.py`)
--------------------------------------------------------------------------------
・役割: メック以外の全51種類の戦場3Dオブジェクト（地形・岩・木・目標建物・ミサイル・爆破）を
        `/sdcard/Download/MechWarrior_1989_Props_Output/` へ STL & GLB 形式で一括出力する。
・実行コマンド:
  python3 ~/literate-octo-robot/convert_props_and_terrain.py
・出力内訳:
  - `TERPCK_Terrain_Objects/` (30個): 地形・山・岩・木・ピラミッドなど
  - `OTHPCK_Buildings_Missiles/` (21個): 目標建物（00〜01）、ミサイル弾頭（02〜07）、爆破球体（08〜）
--------------------------------------------------------------------------------
■ 6. 指南書・アセット管理 ＆ GitHub 同期・会話ログ抽出コマンド集
--------------------------------------------------------------------------------
・最新指南書をスマホのダウンロードフォルダへコピー:
  cp ~/literate-octo-robot/PROJECT_MAP_AND_DATA_GUIDE.txt /sdcard/Download/
  cp ~/literate-octo-robot/ALL_SCRIPTS_GUIDE.txt /sdcard/Download/
・GitHub リポジトリ（TamagoSando302/literate-octo-robot）への一括同期:
  cd ~/literate-octo-robot && git add . && git commit -m "Update guides" && git push
================================================================================
