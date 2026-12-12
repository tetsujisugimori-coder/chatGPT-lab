from pathlib import Path
import json,sys
dest=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/uab3-history')
dest.mkdir(parents=True,exist_ok=True)
raw="""1768–1774|自動人形の機械制御|Jaquet-Drozら|時計仕掛け|設定|博物館所蔵の「書く人・描く人・音楽家」は機械仕掛けで動く。文章を出力しても、自然言語を理解するわけではない。|https://www.mahn.ch/en/expositions/automates-jaquet-droz
1801（CHM年表）|ジャカード織機|Joseph-Marie Jacquard|穴カードの連鎖|命令|カードの穴配置は、通した緯糸ごとにどの経糸を上げるかを制御する。|https://www.computerhistory.org/storageengine/punched-cards-control-jacquard-loom/
1890（米国勢調査）|Hollerithの集計|Herman Hollerith|穴カード|データ|穴は調査回答などを記録し、集計機は電気的に読み取る。同じ穴カードでも織機の制御カードとは役割が違う。|https://www.census.gov/about/history/bureau-history/census-innovations/technology/hollerith-machine.html
1943（CHM年表）|Relay Interpolator|Bell Labs / George Stibitz|紙テープ|命令|紙テープでプログラムできるリレー式計算機。紙テープという媒体そのものが命令を意味するわけではない。|https://www.computerhistory.org/timeline/1943/
1944（CHM年表）|Colossus・Harvard Mark I|Tommy Flowers / Howard Aiken・IBM|紙テープ（Colossusの入力）|データ|電子式Colossusは紙テープを読んだ。同時期のMark Iはリレー式で、電子式への一律の置き換えではなかった。|https://www.computerhistory.org/timeline/1944/
1950年代（開発）|FORTRAN|IBM / John Backusら|ソースコード|命令|数式や処理手順をソースで表し、機械が実行できる形式へコンパイラで変換する。|https://softwarepreservation.computerhistory.org/FORTRAN/
1959–1960（初期）|COBOL|委員会・参加機関|ソースコード|命令|業務用の言語で、対応処理系を備える機種間の移植を目指した。あらゆる実装の互換を保証したわけではない。|https://www.computerhistory.org/timeline/1960/
1960（論文）|Lisp|John McCarthy|記号式|命令|記号式の処理と関数を扱ったMcCarthyの論文。ここでは言語の起源を一点に決めず、論文の年を示す。|https://www-formal.stanford.edu/jmc/recursive/
1964（DTSS）|BASIC|Kemeny・Kurtzと学生ら|端末・ソースコード|命令|Dartmouthの時分割システムで利用された。最初に誰がRUNしたかはこの展示では確定しない。|https://exhibits.library.dartmouth.edu/s/dtss/page/people
1966（論文）|ELIZA|Joseph Weizenbaum|自然言語入力とスクリプト|規則|キーワード・局所文脈・変換規則による対話。自然言語が入り口でも、生成AIと同じ機構ではない。|https://doi.org/10.1145/365153.365168
1968（実演）|NLSとグラフィカルな操作|Douglas Engelbart・SRIチーム|画面・ポインタ・キーボード|命令|NLSの実演をGUIの先行例として紹介。「唯一の発明者」「世界初」の主張ではない。|https://www.dougengelbart.org/mousesite/1968Demo.html
1968–1973（回顧の対象）|Unixシェル・コマンドライン|Bell Labs / Ritchie・Thompsonら|文字コマンド|命令|シェルはコマンドを解釈してプログラムを起動する。コマンド列を再利用するシェルスクリプトと対話入力は区別する。|https://pdos.csail.mit.edu/6.828/2009/readings/ritchie79evolution.html
1970年代初期（開発）|C|Dennis Ritchie|ソースコード|命令|初期Unixを記述するためのシステム実装言語として発展した。|https://www.nokia.com/bell-labs/about/dennis-m-ritchie/chist.pdf
1974（論文）|SEQUEL・SQLへの系譜|Chamberlin / Boyce|定型の照会言語|目的|関係データベースから必要な結果を指定する宣言型の例。日常英語そのものではない。|https://research.ibm.com/publications/sequel-a-struciured-english-query-language
1975（雑誌掲載）|Altair 8800・スイッチ入力|MITS|前面スイッチ・ランプ|命令|初期構成の操作パネル。機械語はCPU向け命令、アセンブリはニーモニック等を変換する記述、スイッチは入力手段。|https://www.computerhistory.org/timeline/1975/
1984（書籍）|MYCIN・エキスパートシステム|Stanford Heuristic Programming Project|知識ベースと推論規則|規則|条件付き規則を扱う歴史的研究。年月は書籍の刊行であり、開発開始年ではない。|https://people.dbmi.columbia.edu/~ehs7001/Buchanan-Shortliffe-1984/MYCIN%20Book.htm
現行の例（発明年ではない）|操作マクロ|Microsoft Excel|操作の記録と再生|命令|定型操作を記録して再実行する。UIで操作することと、操作列を機械に保存して再生することは別。|https://support.microsoft.com/en-us/excel/automate-tasks-with-the-macro-recorder
2011（iPhone 4Sの発表）|Siri・音声アシスタント|Apple|音声・自然言語|目的|音声による端末機能の呼出し。可能な操作はサービスと利用者の許可に依存する。|https://www.apple.com/uk/newsroom/2011/10/04Apple-Launches-iPhone-4S-iOS-5-iCloud/
2022（公開紹介）|ChatGPT・生成AIへの指示|OpenAI|自然言語の会話|目的|対話文脈を使って回答を生成する。厳密な形式で入力したことが正しい出力を保証するわけではない。|https://openai.com/index/chatgpt/
2025（製品紹介）|Codex・作業委任|OpenAI|自然言語・ツール|目的・制約|目標から複数の操作へ分解する製品例。公開年はエージェントの起源ではない。権限・ログ・独立検証は別評価。|https://openai.com/index/introducing-codex/"""
records=[]
for i,line in enumerate(raw.splitlines(),1):
    date,title,people,medium,role,fact,url=line.split('|')
    records.append(dict(id=f'IHM-{i:02}',date=date,title=title,people=people,medium=medium,role=role,fact=fact,source=url,rights='自作要約・出典リンクのみ。原資料、画像、コードの転載許諾は未確認。'))
data=dict(schema='ihm-v0.1',status='研究展示・書誌初稿',records=records,rightsNotes={'CHMサイト':'https://computerhistory.org/terms/','CHMデータAPI（今回未利用）':'https://dev.computerhistory.org/policy','MahN複製窓口':'https://www.mahn.ch/en/collections-1'})
def encode(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2).replace('<','\\u003c')
(dest/'history-ledger.json').write_text(encode(data)+'\n',encoding='utf-8')
html="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>指示技術史博物館</title><style>
*{box-sizing:border-box} body{margin:0;background:#f3efe4;color:#222b27;font:16px/1.65 system-ui,sans-serif} header{background:#173e35;color:#fffae8;padding:2rem max(1rem,calc((100% - 980px)/2));border-bottom:6px solid #c89449} main{max-width:1012px;margin:auto;padding:1rem} h1{margin:.3rem 0;font-size:clamp(1.65rem,5vw,3rem);line-height:1.2} h2{line-height:1.25} section{margin:1rem 0;background:#fffdf7;padding:clamp(.8rem,3vw,1.5rem);border:1px solid #cec6b2;border-radius:12px} a{color:#125d4d;overflow-wrap:anywhere} label{display:block;font-weight:700} select,button,input{min-height:44px;font:inherit;padding:.45rem .65rem;border:1px solid #767d65;border-radius:7px;background:#fffdf7;color:#173e35;max-width:100%} button{cursor:pointer;font-weight:700} button[aria-pressed=true]{background:#173e35;color:#fff} :focus-visible{outline:3px solid #ad4700;outline-offset:3px} .controls{display:flex;gap:.55rem;align-items:center;flex-wrap:wrap}.badge{font-size:.82rem;font-weight:750;background:#e8e0cc;border-radius:6px;padding:.25rem .45rem;display:inline-block;margin-right:.25rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,265px),1fr));gap:.7rem}.card{border:1px solid #cec6b2;border-radius:8px;padding:.85rem;min-width:0}.card h3{margin:.35rem 0;line-height:1.3}.split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:.8rem}.split>*{min-width:0} pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eceadf;padding:.7rem;border-radius:6px} output{display:block;font-weight:750;font-size:1.2rem;white-space:pre-wrap} summary{cursor:pointer} @media(max-width:580px){.split{grid-template-columns:1fr}} @media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
</style></head><body><header><p>UAB研究展示　／　史料室 01</p><h1>人間と機械の指示技術史</h1><p>同じ仕事でも、機械に伝えるものは違う。穴は操作にも、数える対象にもなります。</p></header><main>
<section><h2>1　操作展示：小さな台帳を集計する</h2><p>確定の項目だけを足します。入力行の採否を切り替え、指示方式を比べてください。全モードとも同じ教材データです。</p>
<div id="rows" class="controls"></div><label for="mode">指示方式</label><select id="mode"></select>
<div class="split"><div><h3>機械へ渡す表現</h3><span id="engine" class="badge"></span><pre id="representation"></pre></div><div><h3>出力と境界</h3><p id="boundary"></p><button type="button" id="run">実行／説明を見る</button><output id="result" aria-live="polite">未実行</output></div></div></section>
<section><h2>2　技術史の台帳</h2><p>年は開発・発表・実演などの目印です。後の技術が前の技術を必ず置き換えたわけではありません。</p><label for="find">検索</label><input id="find" type="search" placeholder="例：穴カード、Unix、規則"><p id="count" aria-live="polite"></p><div class="grid" id="ledger"></div></section>
<section><h2>3　何をどこまで委ねたか</h2><p>比較の軸：抽象度、機械への直接性、記述の厳密性、曖昧性、構文制約、指示長、再現性、予測可能性、エラー検出、人間側の負担、機械側の判断範囲、委任範囲、安全性、検証可能性。</p><p>同じ媒体で記述しても、命令・データ・設定・規則・目的・制約は別の役割を持ちます。各軸は対象実装と試験条件を固定し、根拠が不足する場合は数値化しません。</p><p><a href="https://computerhistory.org/terms/">CHM 利用条件</a> ・ <a href="https://www.mahn.ch/en/collections-1">MahN 複製問い合わせ</a>。展示に含めるのは自作説明とリンクのみ。</p></section>
</main><script type="application/json" id="records">__DATA__</script><script>
'use strict';
const q=id=>document.getElementById(id), values=[7,11,4];
const sum=flags=>flags.reduce((total,f,i)=>total+(f?values[i]:0),0);
const tabs={
 punch:['穴カード','合成モデル','この穴は調査カードのようなデータ。ジャカードの穴が経糸を制御する仕組みとは異なります。',f=>f.map((x,i)=>(x?'●':'○')+'  '+values[i]).join('\\n'),sum],
 switches:['スイッチ入力','合成モデル','状態をビットとして入れる展示。個別の実機のスイッチ配線や命令は再現していません。',f=>'状態ビット: '+f.map(Number).join(' ')+'\\n数値メモリ: '+values.map(x=>x.toString(2).padStart(4,'0')).join(' '),sum],
 opcodes:['機械語・アセンブリ','教材用VM','4ビット命令の教材専用ISA。Altair / Intel 8080のエミュレーションではありません。',f=>f.map((x,i)=>(x?'10':'01')+i.toString(2).padStart(2,'0')+'   '+(x?'ADD':'SKIP')+' '+i).concat('1111   HALT').join('\\n'),f=>{let a=0;for(const [i,b] of f.entries()){let op=(b?8:4)|i;if((op>>2)===2)a+=values[op&3];}return a;}],
 basic:['BASIC風の高級言語','合成モデル','例示構文です。Dartmouth BASICや他の実処理系は起動しません。',f=>['10 LET S = 0',...f.map((x,i)=>((i+2)*10)+' IF '+Number(x)+' = 1 THEN LET S = S + '+values[i]),'50 PRINT S'].join('\\n'),sum],
 cli:['コマンドライン','合成モデル','引数を取る架空のコマンドを表示します。OSのシェルは実行しません。',f=>'sum-ledger --only confirmed\\n# '+f.map((x,i)=>Number(x)+':'+values[i]).join(' '),sum],
 sql:['SQL','合成モデル','必要な結果を指定するクエリ。SQLiteなどの実際のSQL処理系は起動せず、教材データのみに相当する計算を行います。',f=>"SELECT COALESCE(SUM(value), 0) FROM ledger WHERE state = 'confirmed';\\n-- state: "+f.map(x=>x?'confirmed':'pending').join(', '),sum],
 gui:['GUI','実ブラウザーの操作','上のボタンが実際のGUIです。ブラウザー上のJavaScriptで選択と集計が連動します。',f=>f.map((x,i)=>(x?'☑':'☐')+' '+values[i]).join('\\n'),sum],
 dialog:['規則による自然言語対話','合成モデル','ELIZAの原コードは実行しません。固定規則の文言と、集計コードを分けた例です。',f=>'利用者: 確定はどれですか？\\n規則: 「確定」を含めば確定行の表示へ。',f=>f.flatMap((x,i)=>x?[values[i]]:[]).join('、')||'該当なし'],
 prompt:['生成AIへの指示','静的説明・送信なし','プロンプトと外部の採点基準を比べる展示。生成AIの応答は実測しません。',f=>'確定した項目だけを合計し、数値で答えてください。\\n'+f.map((x,i)=>values[i]+' '+(x?'確定':'未確定')).join('\\n'),f=>'モデル未実行。検算値 '+sum(f)],
 agent:['AIエージェントへの委任','静的説明・送信なし','作業計画、権限、停止条件、受入条件を別々に指定する例。委任・外部操作は実行しません。',f=>'目的: 確定行の合計を報告\\n権限: この教材だけを読取\\n受入: 根拠行と検算値を提示\\n停止: 元台帳へ書込みが必要になった時',f=>'エージェント未実行。確認用ケース '+sum(f)]
};
const flags=[true,false,true], rows=q('rows'), mode=q('mode');
for(const [i,value] of values.entries()){
 const b=document.createElement('button');b.type='button';
 const sync=()=>{b.textContent=value+'：'+(flags[i]?'確定':'未確定');b.setAttribute('aria-pressed',String(flags[i]));};
 b.addEventListener('click',()=>{flags[i]=!flags[i];sync();refresh();});sync();rows.append(b);
}
Object.entries(tabs).forEach(([k,v])=>{const o=document.createElement('option');o.value=k;o.textContent=v[0];mode.append(o);});
function refresh(){const t=tabs[mode.value];q('representation').textContent=t[3](flags);q('engine').textContent=t[1];q('boundary').textContent=t[2];q('result').textContent='未実行';}
mode.addEventListener('change',refresh); q('run').addEventListener('click',()=>{q('result').textContent=String(tabs[mode.value][4](flags));});refresh();
const records=JSON.parse(q('records').textContent).records;
function render(){const term=q('find').value.trim().toLowerCase(), ledger=q('ledger');
 const found=records.filter(r=>Object.values(r).join(' ').toLowerCase().includes(term));ledger.replaceChildren();q('count').textContent=found.length+'件';
 for(const r of found){const c=document.createElement('article');c.className='card';c.id=r.id;for(const [tag,txt] of [['small',r.id+' ／ '+r.date],['h3',r.title],['p',r.people+'　｜　'+r.medium+'　｜　'+r.role],['p',r.fact]]){const e=document.createElement(tag);e.textContent=txt;c.append(e);}
 const d=document.createElement('details'),summary=document.createElement('summary'),a=document.createElement('a'),p=document.createElement('p');summary.textContent='出典と利用条件';a.href=r.source;a.textContent=r.source;p.textContent=r.rights;d.append(summary,a,p);c.append(d);ledger.append(c);}
}
q('find').addEventListener('input',render);render();
</script></body></html>"""
(dest/'Instruction-History-Museum.html').write_text(html.replace('__DATA__',encode(data)),encoding='utf-8')
print(f'{len(records)} records; {dest}')
