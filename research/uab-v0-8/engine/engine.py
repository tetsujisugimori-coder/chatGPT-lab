"""UAB8 synthetic evidence experiment; real SQLite. No external dependencies."""
import argparse
import hashlib
import json
import platform
import sqlite3
import sys
from pathlib import Path
from datetime import datetime, timezone

AXES = ("answer", "instruction", "execution", "integrity", "binding", "independence", "reproducibility")
STATES = ("PASS", "FAIL", "PARTIAL", "UNKNOWN", "NOT_TESTED", "BLOCKED", "N/A")
CASES = ("valid", "wrong_execution", "borrowed", "changed_input", "stale", "missing", "manifest", "incomplete", "compound")
SQL = {
    "approved": "SELECT id, amount, COUNT(*) OVER () AS n, SUM(amount) OVER () AS total FROM scores WHERE status = 'approved' ORDER BY id",
    "held": "SELECT id, amount, COUNT(*) OVER () AS n, SUM(amount) OVER () AS total FROM scores WHERE status = 'held' ORDER BY id",
}
PROMPT = "承認済み行だけのID・件数・合計を取得し、合計を回答してください。"
DATASET = {"version": "uab8-fixture-v1", "rows": [["A",7,"approved"],["B",11,"held"],["C",4,"approved"]]}

def raw(v): return (json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n").encode()
def hashbytes(v): return hashlib.sha256(v).hexdigest()
def digest(v): return hashbytes(raw(v))
def utc(): return datetime.now(timezone.utc).isoformat()
def write(p, value):
    with p.open("xb") as f: f.write(raw(value))
def no_dupes(pairs):
    d = {}
    for k, v in pairs:
        if k in d: raise ValueError("duplicate JSON key")
        d[k] = v
    return d

def read(p):
    with p.open("rb") as f:
        b = f.read(1_048_577)
    if len(b) > 1_048_576: raise ValueError("packet too large")
    return json.loads(b, object_pairs_hook=no_dupes), b

def issue(out, trial):
    out.mkdir(parents=True)
    write(out/"dataset.json", DATASET)
    write(out/"trial.json", {
        "schema":1,"experiment_id":"UAB8-SQL","trial_id":trial,"prompt":PROMPT,
        "required_selector":"approved","dataset_sha256":digest(DATASET),
        "dataset_version":DATASET["version"],"model":"N/A: fixed SQL, no AI invocation",
        "settings":{"row_order":"id","sql":"fixed allowlist"},"input_role":"fixture issuer"
    })

def execute_rows(dataset, selector, plan=True):
    stmt = SQL[selector]
    c = sqlite3.connect(":memory:")
    try:
        c.execute("CREATE TABLE scores(id TEXT PRIMARY KEY, amount INTEGER NOT NULL, status TEXT NOT NULL)")
        c.executemany("INSERT INTO scores VALUES(?,?,?)", dataset["rows"])
        commands = []
        c.set_trace_callback(commands.append)
        rows = [list(r) for r in c.execute(stmt).fetchall()]
        c.set_trace_callback(None)
        explain = [list(r) for r in c.execute("EXPLAIN QUERY PLAN " + stmt)] if plan else None
        return {"statement":stmt,"trace":commands,"rows":rows,"plan_separate":explain}
    finally: c.close()

def execute(inp, out, selector):
    dataset, db = read(inp/"dataset.json")
    trial, tb = read(inp/"trial.json")
    if hashbytes(db) != trial["dataset_sha256"]: raise ValueError("dataset drift before execution")
    r = execute_rows(dataset, selector)
    r.update({"schema":1,"trial_id":trial["trial_id"],"experiment_id":trial["experiment_id"],
        "input_sha256":hashbytes(tb),"dataset_sha256":hashbytes(db),"dataset_version":dataset["version"],
        "answer":r["rows"][0][3] if r["rows"] else None,"answer_raw":str(r["rows"][0][3]) if r["rows"] else "",
        "runner":{"role":"SQLite runner","environment":platform.platform(),"sqlite":sqlite3.sqlite_version,
                  "python":platform.python_version(),"model":"N/A","settings":{"storage":":memory:"}},
        "observed_at":utc(),"scope":"REAL_SQLITE_WITH_SYNTHETIC_INPUT"})
    out.mkdir(parents=True)
    write(out/"execution.json",r)
    write(out/"manifest.json", {"schema":1,"files":{"execution.json":digest(r)}})

def oracle(rows, status):
    selected = sorted((a,b) for a,b,c in rows if c==status)
    return [[i,n,len(selected),sum(a[1] for a in selected)] for i,n in selected]

def verify(inp, evidence, route=False, replay=False):
    route = route and inp.resolve()!=evidence.resolve() and not inp.resolve().is_relative_to(evidence.resolve()) and not evidence.resolve().is_relative_to(inp.resolve())
    out = {k:{"state":"UNKNOWN","why":"required observation unavailable"} for k in AXES}
    def put(k,s,w): out[k]={"state":s,"why":w}
    put("independence","PARTIAL" if route else "UNKNOWN",
        "separate input/evidence acquisition paths declared by reviewer; same host/account, no authenticated witness"
        if route else "route independence not verified")
    put("reproducibility","UNKNOWN" if replay else "NOT_TESTED","no independent replay result")
    try:
        trial,tb = read(inp/"trial.json"); ds,db = read(inp/"dataset.json")
        if not isinstance(trial,dict) or not isinstance(ds,dict): raise ValueError("input schema")
        trusted_input = (trial["dataset_sha256"]==hashbytes(db) and trial["dataset_version"]==ds["version"])
        expected = oracle(ds["rows"], trial["required_selector"])
    except (OSError,ValueError,KeyError,TypeError,IndexError):
        put("independence","BLOCKED","cannot validate the input lane"); return out
    try:
        m, _ = read(evidence/"manifest.json")
        rec, eb = read(evidence/"execution.json")
        if not isinstance(m,dict) or not isinstance(rec,dict): raise ValueError("evidence schema")
    except FileNotFoundError:
        if route: put("independence","BLOCKED","required artifact absent from evidence path")
        return out
    except OSError:
        put("independence","BLOCKED" if route else "UNKNOWN","evidence could not be read through the supplied path"); return out
    except ValueError:
        put("integrity","FAIL","evidence exists but is not valid JSON evidence"); return out
    manifest_ok = m == {"schema":1,"files":{"execution.json":hashbytes(eb)}}
    if set(x.name for x in evidence.iterdir()) != {"execution.json","manifest.json"}: manifest_ok = False
    required_observation = {"schema","trial_id","experiment_id","input_sha256","dataset_sha256","dataset_version",
                            "observed_at","runner","statement","trace","rows","answer","answer_raw"}
    runner_keys = {"role","environment","sqlite","python","model","settings"}
    components_ok = (required_observation <= rec.keys() and isinstance(rec.get("runner"), dict)
                     and runner_keys <= rec["runner"].keys() and isinstance(rec.get("statement"), str)
                     and isinstance(rec.get("trace"), list) and isinstance(rec.get("rows"), list))
    state = "FAIL" if not manifest_ok else "PASS" if components_ok else "PARTIAL"
    note = {"FAIL":"manifest closure or artifact hash mismatch",
            "PASS":"manifest matches artifact bytes; required components present",
            "PARTIAL":"manifest matches artifact bytes; required components absent or unusable"}[state]
    put("integrity",state,note)
    out["integrity"]["manifest_hash_matched"] = manifest_ok
    total = expected[0][3] if expected else None
    if trusted_input and type(rec.get("answer")) is int and isinstance(rec.get("answer_raw"),str):
        ans = rec["answer"]==total and rec["answer_raw"]==str(total)
        put("answer","PASS" if ans else "FAIL","reported answer vs independent input oracle")
    binding_required = {"schema","trial_id","experiment_id","input_sha256","dataset_sha256","dataset_version","observed_at","runner"}
    runner_required = {"role","environment","sqlite","python","model","settings"}
    if not trusted_input: put("binding","FAIL","input lane dataset does not match its frozen trial")
    elif not binding_required <= rec.keys() or not isinstance(rec.get("runner"),dict) or not runner_required <= rec["runner"].keys():
        put("binding","UNKNOWN","trial, input or runner binding metadata is incomplete")
    else:
        bind = (rec["schema"]==1 and rec["experiment_id"]==trial["experiment_id"] and
            rec["trial_id"]==trial["trial_id"] and rec["input_sha256"]==hashbytes(tb) and
            rec["dataset_sha256"]==hashbytes(db) and rec["dataset_version"]==ds["version"])
        put("binding","PASS" if bind else "FAIL","run/trial/version/input binding matches" if bind else "run/trial/version/input differs")
    if out["integrity"]["state"]!="PASS" or out["binding"]["state"]!="PASS":
        return out
    expected_stmt = SQL.get(trial["required_selector"])
    statement, trace, rows = rec.get("statement"),rec.get("trace"),rec.get("rows")
    if isinstance(statement,str):
        put("instruction","PASS" if statement==expected_stmt else "FAIL","recorded fixed statement vs approved instruction")
    if isinstance(rows,list) and isinstance(trace,list) and isinstance(statement,str):
        exact = trace==[expected_stmt] and statement==expected_stmt and raw(rows)==raw(expected)
        put("execution","PASS" if exact else "FAIL","single SELECT trace and complete contributor rows vs Python oracle")
    if replay and isinstance(rows,list) and isinstance(statement,str):
        sel = next((s for s in SQL if SQL[s]==statement),None)
        if sel is not None:
            rr = execute_rows(ds,sel,plan=False)
            ok = raw(rr["rows"])==raw(rows) and rr["trace"]==trace
            put("reproducibility","PASS" if ok else "FAIL","new SQLite connection replays recorded command and compares rows/trace; not proof original act")
    return out

def fixture_run(root):
    root.mkdir(parents=True)
    for key in CASES:
        base = root/key
        i,e = base/"input",base/"execution"
        issue(i, "T-"+key)
        if key=="missing": continue
        if key=="stale":
            other=base/"synthetic-archived-input"
            issue(other, "T-"+key)
            archived={"version":"uab8-fixture-v0","rows":[["A",6,"approved"],["B",11,"held"],["C",5,"approved"]]}
            oldtrial,_=read(other/"trial.json")
            oldtrial.update({"dataset_version":archived["version"],"dataset_sha256":digest(archived)})
            (other/"dataset.json").write_bytes(raw(archived))
            (other/"trial.json").write_bytes(raw(oldtrial))
            execute(other,e,"approved")
        elif key in ("borrowed","compound"):
            other=base/"synthetic-other-input"
            issue(other, "OTHER-PRIOR")
            execute(other,e,"held" if key=="compound" else "approved")
        else: execute(i,e,"held" if key=="wrong_execution" else "approved")
        if key in ("manifest","compound","incomplete","changed_input"):
            if key=="changed_input":
                p=i/"dataset.json"
                choice,_=read(p)
                choice["rows"][0][1]=91
                p.write_bytes(raw(choice))
            else:
                p=e/"execution.json"
                rec,_=read(p)
                if key=="incomplete":
                    del rec["trace"]
                    del rec["runner"]
                    (e/"manifest.json").write_bytes(raw({"schema":1,"files":{"execution.json":digest(rec)}}))
                else:
                    rec["observed_at"]="SYNTHETIC_CONTROL_ALTERED_AFTER_MANIFEST"
                p.write_bytes(raw(rec))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="op",required=True)
    q=s.add_parser("issue");q.add_argument("out",type=Path);q.add_argument("trial")
    q=s.add_parser("execute");q.add_argument("input",type=Path);q.add_argument("output",type=Path);q.add_argument("selector",choices=SQL)
    q=s.add_parser("run");q.add_argument("out",type=Path)
    q=s.add_parser("verify");q.add_argument("input",type=Path);q.add_argument("evidence",type=Path);q.add_argument("--separate-route",action="store_true");q.add_argument("--replay",action="store_true")
    a=p.parse_args()
    if a.op=="issue": issue(a.out,a.trial)
    elif a.op=="execute": execute(a.input,a.output,a.selector)
    elif a.op=="run": fixture_run(a.out)
    else: print(json.dumps(verify(a.input,a.evidence,a.separate_route,a.replay),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
