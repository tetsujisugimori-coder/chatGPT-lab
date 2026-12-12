"""Offline UAB benchmark comparison, no network or external code."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import stat
from pathlib import Path
import re

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 25000
CONTEXT = ("source_id", "benchmark", "evaluation_version", "method_version", "metric", "unit", "direction", "scope_id")

def _pairs(pairs):
    d = {}
    for key, value in pairs:
        if key in d:
            raise ValueError(f"duplicate key {key!r}")
        d[key] = value
    return d

def _bad_nonfinite(value):
    raise ValueError(f"not finite: {value}")

def _utc(x):
    if not isinstance(x, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", x):
        raise ValueError("observed_utc must be UTC, ISO-8601, ending Z")
    return datetime.fromisoformat(x[:-1]).replace(tzinfo=timezone.utc)

def _s(x):
    return isinstance(x, str) and x == x.strip() and 0 < len(x) <= 500

def load_checked(path, expect_sha256):
    if not re.fullmatch(r"[a-f0-9]{64}", expect_sha256):
        raise ValueError("supply the exact expected lowercase SHA-256")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(Path(path), flags), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("snapshot must be a regular file")
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("snapshot over the size limit")
    sha = hashlib.sha256(raw).hexdigest()
    if sha != expect_sha256:
        raise ValueError("snapshot SHA-256 does not match receipt")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_bad_nonfinite)

def index(snapshot):
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot object required")
    if snapshot.get("schema") != 1 or type(snapshot["schema"]) is not int:
        raise ValueError("snapshot schema must be integer 1")
    context = tuple(snapshot.get(k) for k in CONTEXT)
    if not all(_s(x) for x in context) or snapshot["direction"] not in ("higher", "lower", "none"):
        raise ValueError("bad or incomplete context")
    if not _s(snapshot.get("source_url")) or not snapshot["source_url"].startswith("https://"):
        raise ValueError("explicit HTTPS source required")
    source_raw_sha = snapshot.get("source_raw_sha256")
    if not isinstance(source_raw_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", source_raw_sha):
        raise ValueError("explicit source raw hash required (separate from snapshot hash)")
    if snapshot.get("coverage") not in ("partial", "complete"):
        raise ValueError("coverage must be partial or complete")
    if snapshot.get("mode") not in ("OFFICIAL_SNAPSHOT", "SYNTHETIC"):
        raise ValueError("unknown evidence mode")
    date = _utc(snapshot.get("observed_utc"))
    rows = snapshot.get("rows")
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError("invalid rows")
    out = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("row object required")
        model_id, revision, label = (row.get(k) for k in ("model_id","revision","label"))
        if not all(_s(x) for x in (model_id, revision, label)):
            raise ValueError("model id, revision, and label required; use UNKNOWN explicitly")
        key = (model_id, revision)
        if key in out:
            raise ValueError("duplicate model+revision")
        rank, value = row.get("rank"), row.get("value")
        if rank is not None and (type(rank) is not int or not 1 <= rank <= 1000000):
            raise ValueError("invalid rank")
        if value is not None and (type(value) not in (float,int) or not -1e15 <= value <= 1e15):
            raise ValueError("invalid/nonfinite metric")
        publication = row.get("publication","LISTED")
        if publication not in ("LISTED","EXPLICITLY_WITHDRAWN") or (publication == "EXPLICITLY_WITHDRAWN" and (value is not None or rank is not None)):
            raise ValueError("publication status unknown or withdrawn row still has a value/rank")
        out[key] = {"label":label, "value":value, "rank":rank, "publication":publication}
    return context, date, out

def compare(previous, current):
    a_ctx, a_when, a = index(previous)
    b_ctx, b_when, b = index(current)
    if previous["mode"] != current["mode"]:
        return {"status":"INCOMPARABLE_EVIDENCE_MODE"}
    if b_when <= a_when:
        return {"status":"NOT_NEWER_OBSERVATION"}
    changed_context = [k for k,x,y in zip(CONTEXT,a_ctx,b_ctx) if x != y]
    if changed_context:
        return {"status":"INCOMPARABLE_CONTEXT","changed_context":changed_context}
    if "UNKNOWN" in a_ctx:
        return {"status":"UNKNOWN_CONTEXT"}
    events=[]
    a_models = {model for model,_ in a}
    b_models = {model for model,_ in b}
    for key in sorted(a.keys() | b.keys()):
        model, revision = key
        one={"model_id":model,"revision":revision}
        if revision == "UNKNOWN" or model == "UNKNOWN":
            events.append({**one,"type":"UNKNOWN_IDENTITY"})
            continue
        old, new = a.get(key), b.get(key)
        if new is not None and new["publication"] == "EXPLICITLY_WITHDRAWN":
            if old is None or old["publication"] != new["publication"]:
                events.append({**one,"type":"EXPLICIT_WITHDRAWAL_RECORDED"})
            continue
        if old is not None and old["publication"] == "EXPLICITLY_WITHDRAWN" and new is not None:
            events.append({**one,"type":"RELISTED_AFTER_EXPLICIT_WITHDRAWAL","current":new})
            continue
        if old is None:
            event = "ADDED_REVISION" if model in a_models else ("ADDED" if previous["coverage"] == "complete" else "FIRST_OBSERVED")
            events.append({**one,"type":event,"current":new})
            continue
        if new is None:
            event = "NOT_LISTED" if current["coverage"] == "complete" else "NOT_OBSERVED"
            events.append({**one,"type":event,"previous":old,"another_revision_observed":model in b_models})
            continue
        if old["label"] != new["label"]:
            events.append({**one,"type":"LABEL_CHANGED","from":old["label"],"to":new["label"]})
        for field in ("value","rank"):
            x,y = old[field], new[field]
            if x is None or y is None:
                events.append({**one,"type":f"{field.upper()}_MISSING","before_missing":x is None,"after_missing":y is None})
            elif x != y:
                events.append({**one,"type":f"{field.upper()}_CHANGED","from":x,"to":y,"delta":y-x})
    return {"status":"COMPARED", "evidence_mode":current["mode"], "previous_coverage":previous["coverage"], "current_coverage":current["coverage"], "events":events}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous")
    p.add_argument("previous_sha256")
    p.add_argument("current")
    p.add_argument("current_sha256")
    args=p.parse_args()
    try:
        result=compare(load_checked(args.previous,args.previous_sha256),load_checked(args.current,args.current_sha256))
    except (OSError, ValueError, RecursionError) as exc:
        p.exit(2,f"INPUT_REJECTED: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))

if __name__ == "__main__":
    main()
