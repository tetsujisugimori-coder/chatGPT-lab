# 公開評価の実収集・差分（CC〜CE）
2026-12-12、Dot Cloud（Python 3.12.16 / Git 2.56.1）。八兵衛 → ベンチマーク研究担当。使用したのは発表済み集計のみ。提出の修正コード・ログ・軌跡・問題本文を別に取得したり実行したりしていない。公開版は集計の小規模サンプル13行のみ。配信／実課金／定期収集はなし。

- [SWE-bench Website](https://www.swebench.com/) / [集計データの固定コミット](https://github.com/SWE-bench/swe-bench.github.io/tree/193160a463a435d05cf44a1fa9dc5eac832113c3) / [CC BY-NC 4.0、ウェブサイトリポジトリのLICENSE](https://github.com/SWE-bench/swe-bench.github.io/blob/193160a463a435d05cf44a1fa9dc5eac832113c3/LICENSE)。帰属 SWE-bench、非商用研究向け。上流集計列を13/24/180/84/22、合計323掲載件として正規化。公開ポータルへは各区分最初の2掲載を抜粋・日本語注記（順位や全件ランキングではない）。運営が直接実行または確認したか、掲載のみか、不明かを区別。モデル＋エージェント＋実行条件で測る公開評価であり、モデル単体やUI製品の比較ではない。固定Gitと別HTTPのファイル全バイト一致。
- [Arena leaderboard-dataset](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset) は CC BY 4.0、帰属 Arena / lmarena-ai。公式のDataset Viewer公開JSONから text/latest の先頭3掲載だけを取得。上流が示す対象日は2026-11-22で「現在の全順位」ではない。提示範囲の変換は日本語注記と項目選択。Dataset Viewerの可変エンドポイントなので、取得日時とバイトハッシュが個別の固定証拠。作者のAIサービス全体を比較していない。

取得時刻、出典、刊行日フィールド、サイズ・SHA-256、使用権表示は provenance.json。両ソースはUAB6の既知SHAと一致（データ変化は観測せず、上流全体が更新されなかったという主張ではない）。SWEは first HTTP 18:18:22 JST、固定Git 18:20:24 JST、Arena 18:19:19 JST。通信タイムアウトの経路もあり、公式の別の正規URL・Git読取りで補った。SWE rawには上流の個別判定項目識別子もあるためGitHubに同梱せず、原証拠が必要なら固定URLから取得する。

`python collect.py --source swe --history <隔離ディレクトリ>` は標準でこの固定版を再取得。新版は提供元の完全なGit SHAを `--swe-ref` に明示。Arenaは `--source arena`。一種類につき1GET、時間／バイト上限、失敗時は非ゼロで終了、上流への書込みなし。履歴は元ハッシュ別の正規化スナップショット、既存同一バイトを上書きしない。過去原本を `--previous <元JSON>` で指定した場合だけ、追加・削除・変更の差分を算出する。公開ポータルには原本の内容を無条件に複製しない。合成差分の追加・削除・変更はテストで検証、取得した両時点の比較はSHA一致、同日のSWE HTTP/Gitも再処理差分なし。中断の永続性やローカルデータの提供元署名は保証外。
