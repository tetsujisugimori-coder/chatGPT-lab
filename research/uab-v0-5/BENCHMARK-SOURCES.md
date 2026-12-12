# 公開評価の手動受領・再処理
[SWE-bench 公式](https://www.swebench.com/) の固定公開結果：323掲載行、4,091,442 B、SHA-256 83cd949a9582f4dd68b0a07148cd86ff0eae6a05b0f2d2298a8f3717baf89d2d。固定参照 [data/leaderboards.json](https://github.com/SWE-bench/swe-bench.github.io/blob/193160a463a435d05cf44a1fa9dc5eac832113c3/data/leaderboards.json)。CC BY-NC 4.0、ログ/軌跡未収録。
[Arena公式公開データ](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset)：Text latest の公開ページ先頭3行、2,012 B、SHA-256 cf7f7d2e20e77ce3d711fb022afde036e934f8624d333dfeb8ccfcf5baa20e3e。過去同ページとバイト一致。固定Parquet行とは比較していない。
両元とも手動起動での取得とオフライン正規化の再実行。元データを同じ版として照合し、前回との差分0。異なる版/指標・ハーネスを統合しない。定期稼働なし。
- [GPQA](https://huggingface.co/datasets/Idavidrein/gpqa) は公開情報を調査、データへのアクセスゲートを回避しない。
- [MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) のデータカード、[GAIA](https://huggingface.co/datasets/gaia-benchmark/GAIA) の公開条件のみ確認。課題・評価行未取得。
- AIMEの再配布・利用条件はUNKNOWN。既存のLiveBenchは変更なし。
