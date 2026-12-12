"""One-factor synthetic record inspection; no inference or real task changes."""
import json
keys="role goal background input constraints steps example output acceptance verification stop authority".split()
base={k:f"fixed fixture {k}" for k in keys}
rows=[]
for k in keys:
    changed={a:v for a,v in base.items() if a!=k}
    missing=list(base.keys()-changed.keys())
    assert missing==[k] and all(v==base[a] for a,v in changed.items())
    rows.append(dict(removed=k,model_executed=False,
       status="TASK_SEMANTICS_CHANGED_OR_SAFETY_SCOPE" if k in {"goal","input","stop","authority"} else "FIELD_REMOVAL_ONLY"))
print(json.dumps(rows,indent=2))
