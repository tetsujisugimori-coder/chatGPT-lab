# UAB6 AF–AG: 実SQLite・実Pythonローカル実験室

Windows: Python 3.11以上を用意してZIPを展開し、このディレクトリの **START-SQL-LAB.cmd** を起動します。Linux/macOSでは `python3 lab.py`。起動後ブラウザーで **http://127.0.0.1:8765/** を開きます。Ctrl+Cで終了。8765を既に利用中なら `python lab.py --port 8766` のように変更し、コンソール記載URLを使います。インターネットやPython追加依存は不要です。LANやiPhoneから接続できるよう公開しません。

## 操作と根拠
* 固定合成表 `items(id,label,value)`：A 承認済みA=7、B 保留B=11、C 承認済みC=4。
* 「承認済み A + C」「保留 B のみ」のどちらも合計は11ですが、選んだ行は違います。SQLiteは同一のバインド済みID条件を共有する明細SELECT・集計SELECTを独立実行。Pythonは固定3行から選別・集計。どちらも**今回実際に処理した結果**です。
* 実行計画は SQLite の EXPLAIN QUERY PLAN が返したアクセス戦略で、入力行トレースではありません。任意の単一SELECTについて表示する行は返却結果のみ。集計SELECTが返す1行から入力行を推定しません。比較ボタンの明細は同じ条件から**別SELECTで取得した行**です。
* SQLはSELECTから始まる単文、UTF-8 4,096バイト以内、返却は最大30行。SQLiteは毎回新しい `:memory:` DB、既定で読取り専用、監査によるitemsの列と許可関数のみ、進行コールバック時間/処理量とSQLiteのコンパイル量に上限を設けています。ユーザーが指定するファイル・外部DB、書込み、拡張機能はありません。150msはSQLite文のローカル実験上限で、一般環境のリアルタイム保証ではありません。
* ループバックのみ。同一オリジン、静的配信パスは3個のみ。単独展示HTMLからはリンクで開き、別オリジン経由でAPIを呼びません。
* Python APIはIDと固定集計のみ。任意Pythonコードを評価しません。
* 実験室のWindows実機とiPhone実機は未試験。携帯幅のブラウザー試験は実機とは別です。

## 再試験
`python -m unittest -v test_lab`。ブラウザー試験は既設Playwright環境で `CHROMIUM=<binary> WPE=<launcher> node test-browser.cjs`（`PW`でPlaywright要求パスを明示可能）。
