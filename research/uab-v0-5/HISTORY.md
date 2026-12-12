# UAB第5次：指示技術史 I–L
2026-12-12 12:32–12:35 JST。委任担当は親タスクから分離。公式Web公開資料の読取りとホストV8（内部分布・版UNKNOWN）での教育模型検証のみ。実機・エミュレーター・AI製品・BASIC/SQL処理系は起動していない。

## 判断の分担
- ジャカードとHollerithは同じ穴媒体でも、前者は機構制御、後者は集計データ。カードが表示されたというだけでは命令を与えたと推定しない。[CHM](https://www.computerhistory.org/storageengine/punched-cards-control-jacquard-loom/)・[米国国勢調査局](https://www.census.gov/about/history/bureau-history/census-innovations/technology/hollerith-machine.html)。
- [Altair 8800取扱説明書](https://vtda.org/docs/computing/MITS/MITS_Altari8800OperatorsManual_1975.pdf#page=38) 印刷pp.34–38では、0x80と0x81の2バイトを加算し0x82へ書く。次の番地への書込みはDEPOSIT NEXT。元の命令はJMP 0で反復するため、操作者がSTOPしてから結果をEXAMINE。教材模型はメモリ初期0、入力2個に限定。手書き注釈やマニュアル画像は転載なし。
- [1974 SEQUEL論文](https://research.ibm.com/publications/sequel-a-struciured-english-query-language) は関係DBへの高水準の問い合わせ。条件と目的を指定する抽象度と、許された任務自体を決める権限は別。問い合わせの教材で空集合を0とするのはCOALESCEの明示による。実SQLite比較は第3次の別記録。
- [Engelbart 1968公開実演](https://www.dougengelbart.org/content/view/209/50th/about/website.html) は対話式操作の例。単独のGUI発明年ではない。GUI・CLI・SQLは置換順ではなく共存。
- 音声アシスタント、自然言語、委任の源資料は発表当時の製品を示すもので、現行能力の測定ではない。
- 組織的な制作のためのプラグボード、マクロ、ビジュアル／ローコード、複数エージェントの歴史整理は追加調査。実装対象は7方式、史料は14件。実製品や網羅的時代史は未成立。

## 故障対照の意味
既定原票 A7/C4=確定、B11=保留。SQLの条件を逆にしても答えは11のまま。出力だけでは不合格を検出できないため、選択した行IDの来歴が必要。GUIのフィルター解除では22、Altairの2回目書込みを同じ番地にすると4。自然言語と委任の停止は教材の固定分岐で、実AIの反応ではない。
