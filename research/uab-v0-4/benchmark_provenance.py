"""UAB4 provenance adapter for already acquired public benchmark result JSON.
No network, tasks, credential handling, cross-benchmark ranking, or writes.
CLI: python provenance.py BENCHMARK SNAPSHOT_JSON --source URL --release LABEL --retrieved UTC
Input: [{"model": "...", "setup": "...", "score_pct": 42.0}, ...].
"""
import argparse, datetime, hashlib, json, math
from pathlib import Path
from urllib.parse import urlsplit
SOURCES={
    "SWE-bench": ({"www.swebench.com","swebench.com","github.com"}, "https://www.swebench.com/", "Resolved issues (%) by explicitly identified variant and scaffold."),
    "Terminal-Bench": ({"www.tbench.ai","tbench.ai","github.com"}, "https://www.tbench.ai/", "Terminal task pass rate (%) by explicitly identified release, harness and agent."),
    "OSWorld": ({"os-world.github.io","github.com"}, "https://github.com/xlang-ai/OSWorld", "Desktop task success (%) by setup and observation/action space."),
    "GPQA": ({"huggingface.co","github.com"}, "https://huggingface.co/datasets/Idavidrein/gpqa", "Multiple-choice accuracy (%) by declared split, not a live rank source."),
    "ARC-AGI": ({"arcprize.org","github.com"}, "https://github.com/arcprize/ARC-AGI-2", "Grid task solved (%) by release, split, and submission constraints."),
}
def normalize(raw,name,url,release,retrieved):
    hosts,official,metric=SOURCES[name]
    u=urlsplit(url)
    if u.scheme!="https" or u.hostname not in hosts or u.username or u.password or u.port is not None or (u.hostname=="github.com" and url.rstrip("/")!=official.rstrip("/")):
        raise ValueError("unverified origin: preserve links only")
    if not release.strip() or len(release)>120 or release.upper() in {"UNKNOWN","LATEST"} or len(raw)>1_000_000:
        raise ValueError("unidentified release or size limit")
    dt=datetime.datetime.fromisoformat(retrieved)
    if dt.utcoffset()!=datetime.timedelta(0) or dt>datetime.datetime.now(datetime.timezone.utc):raise ValueError("UTC not in future required")
    def pairs(q):
        x={}
        for k,v in q:
            if k in x:raise ValueError("duplicate JSON key")
            x[k]=v
        return x
    rows=json.loads(raw,object_pairs_hook=pairs)
    if not isinstance(rows,list) or not 0<len(rows)<=5000:raise ValueError("invalid rows")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"model","setup","score_pct"}:raise ValueError("schema")
        key=tuple(row[k] for k in ("model","setup"))
        score=row["score_pct"]
        if any(not isinstance(k,str) or not k.strip() or len(k)>240 for k in key) or type(score) not in (int,float) or not (0<=score<=100) or not math.isfinite(score) or key in seen:raise ValueError("invalid value or duplicate")
        seen.add(key)
    return {"benchmark":name,"release":release,"source":url,"source_home":official,"retrieved_utc":dt.isoformat(),"raw_bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mode":"MANUAL_PUBLIC_SNAPSHOT_NOT_LIVE","metric":metric,"transform":"strict JSON row validation; no rank aggregation","rows":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("name",choices=SOURCES);p.add_argument("file")
    for x in ("source","release","retrieved"):p.add_argument("--"+x,required=True)
    a=p.parse_args()
    with Path(a.file).open("rb") as f:b=f.read(1_000_001)
    print(json.dumps(normalize(b,a.name,a.source,a.release,a.retrieved),ensure_ascii=False,allow_nan=False,indent=2))
