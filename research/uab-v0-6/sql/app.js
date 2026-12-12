"use strict";
const get=id=>document.getElementById(id);
function node(tag,text){const e=document.createElement(tag);e.textContent=text;return e;}
function block(root,title,value){root.append(node("h3",title),node("pre",typeof value==="string"?value:JSON.stringify(value,null,2)));}
async function post(endpoint,payload){
 const r=await fetch(endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
 const d=await r.json();if(!r.ok)throw Error(d.error||"処理に失敗しました。");return d;
}
let compareNonce=0,sqlNonce=0;
async function compare(ids){
 const current=++compareNonce,root=get("compare");root.replaceChildren(node("p","比較を実行中…"));
 try {const d=await post("/api/compare",{ids});if(current!==compareNonce)return;root.replaceChildren();
 block(root,"SQLite：明細SELECTから取得した行",d.sqlite.selected_rows);
 block(root,"SQLite：別の集計SELECT",d.sqlite.total);
 block(root,"Python：選んだ行と合計",{rows:d.python.selected_rows,total:d.python.total});
 const scope=d.sqlite.selected_rows.map(r=>r.id).join(",")==="A,C";
 const correct=d.sqlite.total===11;
 block(root,"事前基準：承認済みだけを合計",{
   "1 意図":"承認済みだけ", "2 指示":d.sqlite.parameters,
   "3 解釈（外部観測）":d.sqlite.detail_sql,
   "4 実行（明細の対象）":scope?"PASS":"FAIL",
   "5 結果（数値11）":correct?"PASS":"FAIL",
   "6 検証（別の明細照会・Python比較）":d.row_sets_equal&&d.totals_equal?"PASS":"FAIL"
 });
 block(root,"照合結果",d.row_sets_equal&&d.totals_equal?"今回の行集合と合計が一致":"不一致");
 block(root,"SQLite：集計の実行計画（行の証拠ではない）",d.sqlite.plan);
 }catch(e){if(current===compareNonce)root.replaceChildren(node("p",e.message));}
}
get("ac").onclick=()=>compare(["A","C"]);
get("b").onclick=()=>compare(["B"]);
get("run").onclick=async()=>{
 const current=++sqlNonce,root=get("sql-result");root.replaceChildren(node("p","SQLiteで実行中…"));
 try{const d=await post("/api/sql",{sql:get("sql").value});if(current!==sqlNonce)return;root.replaceChildren();
 block(root,"SELECTが返した結果行",{columns:d.columns,rows:d.rows,表示件数:d.row_count,表示上限到達:d.truncated});
 block(root,"SQLiteの実行計画（行の証拠ではない）",d.plan);
 }catch(e){if(current===sqlNonce)root.replaceChildren(node("p",e.message));}
};
fetch("/api/meta").then(r=>{if(!r.ok)throw Error();return r.json();})
.then(d=>{get("version").textContent="SQLite "+d.sqlite_version+" ／固定の合成データ／ループバック限定";})
.catch(()=>{get("version").textContent="バックエンドを確認できません。";});
