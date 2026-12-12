# 公開ベンチマーク出典
[SWE-bench公式](https://www.swebench.com/) の固定公開結果は5評価盤・323掲載行。モデル単体の順位でなく、ハーネス・評価版付き。原データ4,091,442 Bは取得・SHA確認したが、ログや軌跡参照を含むためリポジトリには再掲載していない。CC BY-NC 4.0、出典とSHAはSWE-RECEIPT.json。検証器は固定原ファイルを再生するだけで、タスク・脆弱性・ログは実行しない。
- [Terminal-Bench](https://www.tbench.ai/)：環境・実行ハーネスと版が必要。評価元版と規約が確定できる前は取得実装に移さない。
- [OSWorld](https://github.com/xlang-ai/OSWorld)：評価セットアップと版依存。GitHubコードはApache-2.0、個別評価素材の権利は別。
- [GPQA](https://huggingface.co/datasets/Idavidrein/gpqa)：CC BY 4.0のデータカードだがアクセスゲートあり。回避・原問題取得なし。
- [ARC-AGI-2](https://github.com/arcprize/ARC-AGI-2)：Apache-2.0。v1とv2の順位を統合しない。
Arena固定ParquetとライブJSONの行照合はNOT_TESTED。LiveBenchは第3次既存物を維持。定期収集はいずれも未設定、週1回候補の費用/保管上限/条件に別承認が必要。
