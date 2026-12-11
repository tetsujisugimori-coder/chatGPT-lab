# UAB v0.1｜比較研究室

研究起点: [#17](https://github.com/tetsujisugimori-coder/chatGPT-lab/issues/17)。「UAB-比較研究室.html」を手元のブラウザーで開き、公開評価→比較、または実操作観察を選ぶ。サーバー、外部APIキー、アカウントは不要。クリックで原資料へ遷移した場合を除き、通信しない設計。試作であり本番公開ではない。

## 比較契約
- 研究系列は自動実測・実操作観察・公開評価。公開評価内も提供元自己評価・独立機関・ベンチ運営者を分離。
- AEP 7軸（モデル／製品／モード／状態／ツールと権限／環境／分業）を独立記録。Chat・Work Cloud／Local／Hybrid・Codex Cloud／Local・API・Dotを別票とする。内部モデル不明はUNKNOWN。実測なしを失敗にしない。
- 同じ名称だけで比較しない。版、範囲、ハーネス、評価設定、試行数、採点、指標、単位・方向、評価者・時期が重要。不明・差異を列挙。比較不能の値は同じ順位に入れず、合算しない。比較可能性だけでは結果の信頼性を保証しない。
- 28分野は起点Issueを維持。登録はサービスの現行提供や使用許可を意味しない。
- SAFETY: 原資料の転載・機密公開・有料API・定期稼働なし。観察票の未審査記録は公開候補にしない。映像なしは一次観察ではない。
- Stage 0/1-Aを置換しない。PR #9の手動パケット・実行来歴・停止契約を参考にし、REAL HOLDを引き継いで解除しない。旧判定と新しい合成Smokeは別。

## 再現
Python 3.12標準ライブラリ。 `python seed.py` → `python build.py` → `python schema_gen.py`。 `python test_core.py`。 `python core.py collect-json public.json --db /tmp/uab-check.sqlite`（Windowsは書き込める新規ファイルを指定）。 `python core.py smoke --db /tmp/uab-check.sqlite --attempt 1`。同じDBで同一試行は拒否。クラッシュ後RUNNINGは勝手に再実行しない。
- 10票のJSON Schemaは型と形の初版。値の照合・候補判定はPythonを使用。真正性・承認・実行証拠は単なる整形済みJSONから認定しない。
- ローカルJSON/CSVアダプターによる初回・再取得・訂正履歴、SHA-256、失敗記録。3出典の実データは出典を確認して手動抽出、実AI測定ではない。ライブAPI/RSS/HTML自動取込は未接続。
- Smoke: 実行器の固定合成対照のみ。AM-3相当（合成の実行＋機械採点）。他Runner、盲検審査、タイムアウト実行制御、承認連携は未実装。
- 実端末票：端末／OS／ブラウザー／版／時刻、起動経路、縦横で見切れ、公開評価検索・0件、条件不一致の比較・グラフ抑止、根拠表示、観察JSONの拒否と生成を個別に記録。iPhone Safari・Windows・Linux実機は今回未実施。エミュレーションを実機へ流用しない。
