"""Offline integrity and scoring. Private inputs, no network, no AI execution."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

def pairs(items):
    out = {}
    for k, v in items:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out

def digest(b):
    return hashlib.sha256(b).hexdigest()

def check(plan_path, trials_path, manifest):
    plan, trial = [Path(p).read_bytes() for p in (plan_path,trials_path)]
    if (digest(plan),digest(trial)) != tuple(manifest):
        raise ValueError("record bytes do not match manifest")
    p, ts = [json.loads(x, object_pairs_hook=pairs) for x in (plan,trial)]
    if p["id"] != "SPELL-001" or p["exact_expected"] != "51" or len(ts) != 10:
        raise ValueError("bad protocol")
    if Counter(p["trial_order"]) != Counter({"modern": 5, "classical": 5}):
        raise ValueError("bad allocation")
    if len({r["actor"] for r in ts}) != len(ts):
        raise ValueError("repeated actor")
    if len({r["trial"] for r in ts}) != len(ts):
        raise ValueError("repeated trial")
    scores = []
    for i, (r, condition) in enumerate(zip(ts, p["trial_order"]), 1):
        if r["trial"] != f"S{i:02}" or r["condition"] != condition or r["input"] != p["input"][condition]+p["input"]["data"]:
            raise ValueError("input binding mismatch")
        if r["completion"] != "COMPLETE":
            raise ValueError("pilot incomplete: retain attempt, no metric")
        answer=r["output"]
        if not isinstance(answer,str) or len(answer)>4096:
            raise ValueError("bad response")
        scores.append((condition, answer == "51", bool(re.fullmatch(r"[0-9]+", answer)), bool(re.fullmatch(r"0*51", answer.strip()))))
    return scores

if __name__ == "__main__":
    if len(sys.argv)!=5:
        raise SystemExit("usage: validate_trials.py PLAN TRIALS PLAN_SHA256 TRIALS_SHA256")
    print(json.dumps(check(sys.argv[1],sys.argv[2],sys.argv[3:])))
