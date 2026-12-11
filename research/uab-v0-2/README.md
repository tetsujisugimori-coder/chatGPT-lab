# UAB 第2次・Prompt Research Lab

操作確認: ブラウザーで `UAB2-public.html` を開く。公開評価、出典と比較条件、独自試験の公開用採点要約、黒魔術技法の未検証カード、プロンプト工房、版の行差分、JSON入出力。ネット接続なし。GitHubのソースプレビューは操作版ではない。所有者向け別ファイルには合成課題の実AI応答原文があり、こちらの公開版には収録しない。

- [親 Draft #18](https://github.com/tetsujisugimori-coder/chatGPT-lab/pull/18) 固定 `98438174aa56aa73d8cec829a1df9d324aa7651a` / `80fde9a3243bebac5dcb06c1e796ebcae4e1e60f`。このDraftは既存ファイル、Stage 1-A、#18 の受入条件に変更を加えない。
- [研究課題 #17](https://github.com/tetsujisugimori-coder/chatGPT-lab/issues/17) に対応。独立部門の設計は PROMPT-LAB、公開データ処理と未登録の運用案は SOURCE-AND-SCHEDULE。
- 取得バイト `evidence/arena-fixed-response.json` は Arena / leaderboard-dataset（CC BY 4.0）の1行の Dataset Viewer 応答。正規化／取得時照合 `arena-fixed-first.json`。掲載日と試験日を同一視しない。再取込で公開歴を上書きしない。
- 独自試験 H-001 は合成事例を実エージェントに1回だけ提示。事前固定の内容5/5・形式1/1。観測は内部モデル名、本体の実操作、ネイティブ原文エクスポートを保証しない。投稿者の私的な過去ログは含まない。
- Python標準ライブラリで `python collector/test_arena.py`, `python pairs/test_pair.py`, `python compare.py`。テストからの外部アクセスなし。ライブは明示起動のみ（SOURCE-AND-SCHEDULE）。公開HTML生成は `python build_portal.py UAB2-public.html`。owner-only素材を含む `--private` は公開GitHubに出さない。
- iPhone実機はNOT_TESTED。実機票では横画面・縦画面、文字サイズ、長文、行差分、手動コピー、JSON保存の扱いを個別に記録。Chromium/WPE携帯幅は実iPhone Safariの代替合格ではない。
