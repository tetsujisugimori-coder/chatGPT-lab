# UAB 第3次・公開評価収集（AK–AM）

## 実取得・適用範囲
2026-12-12 01:06:10 UTC に統括担当が無認証の公開 GET を手動実行。取得原文はこのディレクトリーの `arena-0.json`、`arena-3.json`、`livebench.csv`。定期ジョブ、有料 API、資格情報は未使用。実験担当 uab3_collect（親 /root、Dot Cloud 読取専用環境）が別に既存原文を読み、Python 3.12.16 / SQLite 3.53.1 で照合・故障対照を実行。以下を測定し、別担当による独立審査はこの実装試験とは区別する。

| 原物 | バイト数 | SHA-256 |
|---|---:|---|
| `arena-0.json` | 2012 | `cf7f7d2e20e77ce3d711fb022afde036e934f8624d333dfeb8ccfcf5baa20e3e` |
| `arena-3.json` | 2022 | `4567c413d5c05b0442621fb33f247307d6aabf8fe3e945007c7481aa9cba9a71` |
| `livebench.csv` | 11910 | `09d810986777c92b75b40a58a1829e0318e34cb5693ecae970b3145852271ba7` |

- Arena（lmarena-ai、[原資料・ライセンス](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset)）：`text/latest` のオフセット 0 と 3 を各 3 行。取得した 6 行は overall、公開日 2026-11-22、API が報告した母数 11,320 は split 全体であり overall のモデル総数ではない。提供元の順位値を保持するだけで、全順位、評価日、内部モデル版は未検証。投票数は独自実測の試行数ではない。URL の dataset=lmarena-ai%2Fleaderboard-dataset、config=text、split=latest、offset、length で限定するが revision の固定はできていない。同じ公開日・スキーマ・総行数と保存原文の SHA-256 は取得中の原子的スナップショットを保証しない。
- LiveBench（LiveBench、[v1 原資料](https://livebench.ai/v1/)／[元CSV](https://livebench.ai/v1/table_2026_06_25.csv)／[結果の許諾](https://github.com/LiveBench/LiveBench#license)）：版ラベル 2026-06-25、71 モデル行 × 23 小課題列（欠損は null）。版ラベルは評価日時でも Git の revision でもない。0–100 の元列を保存し、平均・順位の再計算や Arena との合成は行わない。採点方式、課題構成、推論構成の差を無視した比較は不可。
- 両データとも [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) で各生成者に帰属。元データは改変なし。正規化の変更は、列名・数値・来歴のマッピング、Arena 指標名・行位置・投票数の明示、欠損の null 化、版・評価日が判明しない項目の null 化のみ。再配布時は各提供者と原資料へリンクする。モデルの個別ライセンス欄とデータのライセンスを混同しない。

## 手動起動
Python 3.12 と curl を用意する。以下は手動のみ。試行 ID と取得計画が同じなら、再開時は保存済みページを再取得してバイトを照合し、不一致は HOLD にする。新しい試行を明示することで、古い取得物やその判定を上書きせず別件として蓄積する。正常化結果は取込候補であって正式な昇格を行わない。

```sh
python collector3.py arena --attempt manual-20261212 --journal uab3.sqlite --page-count 2 --page-size 3
python collector3.py livebench --attempt manual-20261212 --journal uab3.sqlite
python -m unittest -v test_collector3.py
```

SQLite に原バイト SHA-256 単位で保存、同一 BLOB の重複保存を抑止。同一試行再取得を `REPLAY_VERIFIED_NO_PROMOTION`、初回/再開成功を `CAPTURED_NO_PROMOTION` と区別する。取得失敗、途中停止、スキーマ変更、欠損、同一行重複、高すぎる数値、上限超過、破損済みチェックポイントを閉じる側に判定する。別試行の増加や元資料訂正は候補履歴に残し、訂正ラベルと承認は人が決定する。中断行の外部手続・GitHub・正式保全は未実施。実行コードはネットワークを使うが、同梱オフライン unittest は実取得原バイトのリプレイと合成対照のみ（21/21）。

## 定期収集案（未承認、未稼働）
週 1 回、例：月曜 07:10 JST / 同時起動 1。Arena 最大 4 ページ × 5 行、LiveBench 版変更は調査して変更承認を受けてから（現版の照合のみなら更新収集ではない）。URL を生成元に固定し、HTTPS・HTTP 200 のみ、リダイレクトなし、1 回 10 秒、1 ページ 512 KiB・1 試行 2 MiB。権限・規約・総保存量・運用コストを別途確認。暫定目安 32 MiB または 12 回、いずれか到達で停止し保全判断を確認する（総容量・90日保全ポリシーは外部運用でゲート、現 CLI に未実装）。失敗の自動再試行は原則 0、復旧後の手動再開のみ。ネット障害 2 回連続、仕様不一致、出典・ライセンス変更、容量上限、未承認訂正で停止。匿名・非機密の候補差分とエラーだけ通知し、解除はタスク停止と照合履歴保持。ここではタイマーなし。
