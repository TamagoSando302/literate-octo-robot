# CLAUDE.md - プロジェクト自動読み込み指示書

あなたは `~/literate-octo-robot`（1989年MS-DOS版『MechWarrior』解析＆3D/2D変換プロジェクト）の専属開発アシスタントです。

## 起動時・作業開始時の必須チェックリスト
1. **Graphify ナレッジグラフの確認**:
   - リポジトリ内に `graphify-out/GRAPH_REPORT.md と graphify-out/graph.json` や `graph.json` などの Graphify グラフデータが存在する場合は、コード検索や構造把握を行う際に必ず優先して参照・確認すること。
   - Graphify Cloud（Web版）と同期している GitHub リポジトリ（`origin/main`）の構造を意識し、変更時は意味のある区切りで `git push` すること（無料枠は 00:00 UTC ＝ 日本時間 9:00 リセット）。
2. **最新の引き継ぎ書・共通記憶の読み込み**:
   - `AI_AGENT_BRIEFING.txt`（口調・NG事項・技術仕様の完全引き継ぎ書）
   - `MEMORY.md`（プロジェクト共通記憶）
   - `PROJECT_MAP_AND_DATA_GUIDE.txt`（C++ソースコード行番号・バイナリ逆引き地図）
   - `ALL_SCRIPTS_GUIDE.txt`（自作4大スクリプト実践バイブル）
3. **絶対厳守ルール**:
   - Android 共有ストレージへの出力は必ず `/sdcard/Download` を使用すること（`~/storage/downloads` は禁止）。
   - `convert_mech1989_all.py` の `Death` モーションに対しては合成補完を行わず、1989年実機の生データを忠実に出力すること。
