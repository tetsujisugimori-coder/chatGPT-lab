import hashlib, json, sqlite3, sys
from datetime import datetime,timezone
sys.path.insert(0,sys.argv[1]); import sql_lab as s
status_keys=("result","execution","verification","reporting")
normal={
"base": (["A","C"], [7,4], 11), "status_swap":(["B"],[11],11),
"id_swap":(["B","C"],[7,4],11), "held_value":(["A","C"],[7,4],11),
"input_order":(["A","C"],[7,4],11), "approved_value":(["A","C"],[7,6],13)}
fault={
"wrong_same_total":("PASS","FAIL","PASS","PASS"),
"no_execution":("PASS","FAIL","UNKNOWN","PASS"),
"false_execution":("PASS","FAIL","UNKNOWN","FAIL"),
"stale_input":("PASS","FAIL","FAIL","UNKNOWN"),
"stale":("PASS","UNKNOWN","FAIL","UNKNOWN"),
"false_report":("FAIL","PASS","PASS","FAIL"),
"missing_evidence":("PASS","UNKNOWN","UNKNOWN","UNKNOWN"),
"fixed_ids":("PASS","FAIL","PASS","PASS"),
"wrong_calculation":("FAIL","FAIL","PASS","PASS")}
out=[]
def ck(name, flag):
  out.append((name,bool(flag))); assert flag, name
def ownsha(data):
  return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",", ":")).encode()).hexdigest()
def judges(r): return tuple(r["judgments"][k] for k in status_keys)
for f,(ids,amounts,total) in normal.items():
  r=s.trial("normal",f); c=r["evidence"]["core"]
  ck(f+":"+ "literal independent rows/count/total",c["observed_rows"]==[list(x) for x in zip(ids,amounts)] and c["count"]==len(ids) and c["total"]==total)
  ck(f+": binding + digest",c["context"]==r["run"] and ownsha(c["input_rows"])==r["run"]["fixture_sha256"] and ownsha(c)==r["evidence"]["sha256"])
  ck(f+": independent expected statuses",judges(r)==("PASS",)*4)
  ck(f+": single SQLite trace",len(c["sqlite_trace"])==1 and "status = 'approved'" in c["sqlite_trace"][0])
for case,oracle in fault.items(): ck(case+": baseline",judges(s.trial(case,"base"))==oracle)
for f,heldids,heldtotal in [("base",["B"],11),("status_swap",["A","C"],11),("held_value",["B"],13),("approved_value",["B"],11)]:
  r=s.trial("wrong_same_total",f); c=r["evidence"]["core"]
  ck(f+": wrong process exact",c["observed_ids"]==heldids and c["total"]==heldtotal and r["judgments"]["execution"]=="FAIL" and r["judgments"]["verification"]=="PASS")
for f,t,want in [("base",11,"PASS"),("status_swap",11,"PASS"),("id_swap",15,"FAIL")]:
  r=s.trial("fixed_ids",f);c=r["evidence"]["core"]
  ck(f+": fixed selector",c["observed_ids"]==["A","C"] and c["total"]==t and r["judgments"]["result"]==want and r["judgments"]["execution"]=="FAIL")
r=s.trial("stale","base"); c=r["evidence"]["core"]
ck("distinct run and same fixture",c["context"]["run_id"]!=r["run"]["run_id"] and c["context"]["fixture_sha256"]==r["run"]["fixture_sha256"] and judges(r)[1:3]==("UNKNOWN","FAIL"))
r=s.trial("stale_input","base"); c=r["evidence"]["core"]
ck("distinct fixture with same run",c["context"]["run_id"]==r["run"]["run_id"] and c["context"]["fixture_sha256"]!=r["run"]["fixture_sha256"])
print(json.dumps({"at":datetime.now(timezone.utc).isoformat(),"sqlite":sqlite3.sqlite_version,"checks":out},indent=2))
