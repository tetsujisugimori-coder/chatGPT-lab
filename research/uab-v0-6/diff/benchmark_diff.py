"""UAB v6 AK: offline benchmark observation diff. No fetch, ranks or run triggers."""
from __future__ import annotations
import argparse
from datetime import datetime
from decimal import Decimal, DecimalException
import hashlib
import json
from pathlib import Path
import re

VERSION = "uab.benchmark-diff/1"
FRAME = {"source","benchmark","benchmark_version","dataset","scope","metric","unit","direction","protocol","evidence_kind"}
REQUIRED = {"schema","frame","revision","observed_at","coverage","source_url","rows"}
ROW = {"subject","execution","value"}

class Invalid(ValueError):
    pass

def lens(value, path):
    if not isinstance(value,str) or not value or value != value.strip() or len(value)>2048 or any(0xD800<=ord(ch)<=0xDFFF for ch in value):
        raise Invalid(path)
    return value

def fields(obj, names, path):
    if not isinstance(obj,dict) or set(obj)!=names:
        raise Invalid(path)

def unique(pairs):
    d={}
    for key,value in pairs:
        if key in d:
            raise Invalid("duplicate JSON key: "+key)
        d[key]=value
    return d

def nonfinite(value):
    raise Invalid("invalid numeric constant: "+value)

def load(raw):
    if len(raw)>5_000_000:
        raise Invalid("input size limit")
    try:
        doc=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite,parse_float=Decimal)
    except (UnicodeError,RecursionError,ValueError,DecimalException) as exc:
        raise Invalid(str(exc)) from exc
    fields(doc,REQUIRED,"snapshot fields")
    if doc["schema"] != "uab.benchmark-snapshot/1":
        raise Invalid("snapshot schema")
    frame=doc["frame"]
    fields(frame,FRAME,"comparison-frame fields")
    for field,value in frame.items():
        lens(value,field)
    if frame["direction"] not in ("higher","lower","none") or frame["evidence_kind"] not in ("OFFICIAL","THIRD_PARTY","SYNTHETIC"):
        raise Invalid("direction/evidence_kind")
    rev=lens(doc["revision"],"revision")
    if rev.upper() in {"UNKNOWN","LATEST","HEAD","MAIN","MASTER","LIVE","NOT_AVAILABLE"}:
        raise Invalid("revision must identify a fixed source reference")
    url=lens(doc["source_url"],"source_url")
    if re.fullmatch(r"https://[^\s]+",url) is None:
        raise Invalid("source_url must be an HTTPS provenance reference")
    if doc["coverage"] not in ("PARTIAL","AUTHORITATIVE_FULL"):
        raise Invalid("coverage")
    observed=lens(doc["observed_at"],"observed_at")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})",observed) is None:
        raise Invalid("observed_at ISO time with zone")
    try:
        clock=datetime.fromisoformat(observed)
    except ValueError as exc:
        raise Invalid("observed_at calendar value") from exc
    out={}
    if not isinstance(doc["rows"],list) or len(doc["rows"])>100_000:
        raise Invalid("row collection")
    for row in doc["rows"]:
        fields(row,ROW,"row fields")
        k=(lens(row["subject"],"subject"),lens(row["execution"],"execution"))
        if k in out:
            raise Invalid("duplicate subject/execution")
        val=row["value"]
        if val is not None and (type(val) not in (int,Decimal) or (isinstance(val,Decimal) and (not val.is_finite() or not -100 <= val.adjusted() <= 100)) or (val.copy_abs() if isinstance(val,Decimal) else abs(val))>10**100):
            raise Invalid("value must be bounded number or null")
        out[k]=val
    return doc,out,clock

def shown(value):
    """Use decimal strings for exact value transfer to JSON and JS clients."""
    return None if value is None else str(value)

def compare(before,after):
    a,A,at=load(before)
    b,B,bt=load(after)
    source=lambda raw,d: {"raw_sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"revision":d["revision"],"source_url":d["source_url"],"coverage":d["coverage"],"observed_at":d["observed_at"]}
    out={"schema":VERSION,"before":source(before,a),"after":source(after,b),"frame":a["frame"],"after_frame":b["frame"],"ranking_generated":False,"changes":[]}
    differing=sorted(k for k in FRAME if a["frame"][k]!=b["frame"][k])
    if differing:
        return dict(out,status="INCOMPARABLE",reason="comparison frame differs",different_fields=differing)
    unknown=[k for k,v in a["frame"].items() if v.upper() in {"UNKNOWN","NOT_AVAILABLE","UNSPECIFIED"}]
    if unknown:
        return dict(out,status="UNKNOWN",reason="comparison frame incomplete",different_fields=sorted(unknown))
    if bt<at or (at==bt and A!=B):
        return dict(out,status="HOLD",reason="observation ordering unverified")
    if a["revision"]==b["revision"] and A!=B:
        return dict(out,status="HOLD",reason="fixed revision has conflicting normalized rows")
    for k in sorted(A.keys()|B.keys()):
        old,new=A.get(k),B.get(k)
        if k not in A:
            kind="ADDED" if a["coverage"]=="AUTHORITATIVE_FULL" else "NEWLY_OBSERVED"
        elif k not in B:
            kind="REMOVED" if b["coverage"]=="AUTHORITATIVE_FULL" else "NOT_OBSERVED"
        elif old!=new:
            kind="MISSING_VALUE" if new is None else "VALUE_NOW_AVAILABLE" if old is None else "VALUE_CHANGED"
        else:
            continue
        out["changes"].append({"subject":k[0],"execution":k[1],"kind":kind,"before_present":k in A,"after_present":k in B,"before_value":shown(old),"after_value":shown(new)})
    return dict(out,status="COMPARED",
                visibility="SYNTHETIC_ONLY" if a["frame"]["evidence_kind"]=="SYNTHETIC" else "PUBLISHED_OBSERVATIONS",
                unchanged=not out["changes"])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path)
    parser.add_argument("after",type=Path)
    args=parser.parse_args()
    try:
        result=compare(args.before.read_bytes(),args.after.read_bytes())
    except (OSError,Invalid) as exc:
        print(json.dumps({"schema":VERSION,"status":"INVALID_INPUT","reason":str(exc)},ensure_ascii=False))
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 0 if result["status"]=="COMPARED" else 1

if __name__=="__main__":
    raise SystemExit(main())
