from benchmark_delta import compare, index, load_checked, _pairs, _bad_nonfinite
import json

def sample(when, rows, **changes):
    return dict(schema=1, source_id="source", benchmark="b", evaluation_version="1",method_version="1",metric="acc",unit="percent",direction="higher",scope_id="overall",coverage="complete",source_raw_sha256="0"*64,source_url="https://example.invalid/",mode="SYNTHETIC",observed_utc=f"2026-12-{when:02d}T00:00:00Z",rows=rows)|changes
def row(name="x", rev="1", val=0, rank=2, label="label"):
    return dict(model_id=name, revision=rev, value=val, rank=rank, label=label)
a=sample(1,[row()])
def events(b):
    return [x["type"] for x in compare(a,b)["events"]]
assert events(sample(2,[row()])) == []
assert events(sample(2,[row(val=10,rank=1,label="renamed")])) == ["LABEL_CHANGED","VALUE_CHANGED","RANK_CHANGED"]
assert events(sample(2,[row(val=None)])) == ["VALUE_MISSING"]
assert events(sample(2,[row(rank=None)])) == ["RANK_MISSING"]
assert events(sample(2,[row(rev="2")])) == ["NOT_LISTED","ADDED_REVISION"]
assert events(sample(2,[row(rev="UNKNOWN")],coverage="partial")) == ["NOT_OBSERVED","UNKNOWN_IDENTITY"]
assert events(sample(2,[],coverage="partial")) == ["NOT_OBSERVED"]
assert events(sample(2,[])) == ["NOT_LISTED"]
assert compare(sample(1,[],coverage="partial"),sample(2,[row()]))["events"][0]["type"] == "FIRST_OBSERVED"
assert compare(a,sample(2,[row()],method_version="changed")) == {"status":"INCOMPARABLE_CONTEXT","changed_context":["method_version"]}
assert compare(a,sample(2,[row()],mode="OFFICIAL_SNAPSHOT"))["status"]=="INCOMPARABLE_EVIDENCE_MODE"
assert compare(a,sample(1,[row()]))["status"]=="NOT_NEWER_OBSERVATION"
assert compare(a,sample(2,[row()],source_id="other"))["status"]=="INCOMPARABLE_CONTEXT"
assert compare(sample(1,[row()],method_version="UNKNOWN"),sample(2,[row()],method_version="UNKNOWN"))["status"]=="UNKNOWN_CONTEXT"
assert compare(a,sample(2,[row(val=1)],coverage="partial"))["events"][0]["delta"] == 1
def refused(fn):
    try: fn()
    except ValueError: return
    raise AssertionError("not refused")
refused(lambda: index(sample(2,[row(),row()])))
refused(lambda: index(sample(2,[row(val=float("inf"))])))
refused(lambda: index(sample(2,[row(val=True)])))
refused(lambda: index(sample(2,[row(rank=0)])))
refused(lambda: index(sample(2,[row()],observed_utc="2026-12-01T00:00:00+00:00")))
refused(lambda: index(sample(2,[row()],source_raw_sha256=None)))
refused(lambda: json.loads('{"x":1,"x":2}',object_pairs_hook=_pairs))
refused(lambda: json.loads('{"x":NaN}',parse_constant=_bad_nonfinite))
refused(lambda: load_checked(__file__,"0"*64))
refused(lambda: load_checked(__file__,"boo"))
if __import__("os").path.exists("/dev/zero"):
    refused(lambda: load_checked('/dev/zero',"0"*64))
w = row(val=None,rank=None) | {"publication":"EXPLICITLY_WITHDRAWN"}
assert events(sample(2,[w])) == ["EXPLICIT_WITHDRAWAL_RECORDED"]
assert compare(sample(1,[w]),sample(2,[row()]))["events"][0]["type"] == "RELISTED_AFTER_EXPLICIT_WITHDRAWAL"
refused(lambda: index(sample(2,[row()|{"publication":"EXPLICITLY_WITHDRAWN"}])))
refused(lambda: index(sample(2,[row()],coverage=[])))
print("30/30 controls")
