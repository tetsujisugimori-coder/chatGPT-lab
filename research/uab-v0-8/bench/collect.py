"""One-shot collector for published aggregate leaderboard metrics only."""
import argparse, datetime as dt, hashlib, json, math, pathlib, re, sys, urllib.request
BASE = "https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io"
PIN = "193160a463a435d05cf44a1fa9dc5eac832113c3"
SOURCE = BASE + "/" + PIN + "/data/leaderboards.json"
LIC = "https://github.com/SWE-bench/swe-bench.github.io/blob/" + PIN + "/LICENSE"
SWE_PREVIOUS = "83cd949a9582f4dd68b0a07148cd86ff0eae6a05b0f2d2298a8f3717baf89d2d"
ARENA_URL="https://datasets-server.huggingface.co/rows?dataset=lmarena-ai/leaderboard-dataset&config=text&split=latest&offset=0&length=3"
ARENA_CARD="https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset"
ARENA_PREVIOUS="cf7f7d2e20e77ce3d711fb022afde036e934f8624d333dfeb8ccfcf5baa20e3e"
LIMIT = 5_100_000
SPLITS = {"Multilingual", "Test", "Verified", "Lite", "Multimodal"}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def _text(x):
    if not isinstance(x, str) or not x.strip() or len(x)>500:
        raise ValueError("invalid attribution or identity")
    return x

def parse(raw):
    if len(raw)>LIMIT:
        raise ValueError("source exceeds limit")
    x=json.loads(raw)
    variants={}
    for board in x["leaderboards"]:
        name=_text(board["name"])
        if name in variants or name not in SPLITS:
            raise ValueError("new or duplicated benchmark variant")
        variants[name]={}
        for row in board["results"]:
            # Published submission folder ID; different runs of the same model stay separate.
            key=_text(row["folder"])
            val=row["resolved"]
            if type(val) not in (int,float) or not math.isfinite(val) or not 0<=val<=100:
                raise ValueError("invalid resolved percentage")
            checked=row.get("checked")
            if checked == "false (See README.md for info on how to get your results verified)":
                checked=False
            if checked is not None and type(checked) is not bool:
                raise ValueError("invalid publisher check status")
            date=dt.date.fromisoformat(row["date"]).isoformat()
            record=dict(date=date, subject=_text(row["name"]),
                        model=_text(row.get("model_display") or "UNKNOWN"),
                        agent=_text(row.get("agent") or "UNKNOWN"), value=val,
                        checked=checked)
            if key in variants[name] and variants[name][key]!=record:
                raise ValueError("conflicting duplicate submission")
            variants[name][key]=record
    if set(variants)!=SPLITS:
        raise ValueError("expected five metric variants")
    return variants

def difference(old,new):
    def flatten(data):
        return {(b,k):r for b,rows in data.items() for k,r in rows.items()}
    a,b=flatten(old),flatten(new)
    return {k:[list(x) for x in sorted(v)] for k,v in (
        ("added",b.keys()-a.keys()),("removed",a.keys()-b.keys()),
        ("changed",{k for k in a.keys()&b.keys() if a[k]!=b[k]}))}

def portal(board, when, pin=PIN):
    rows=[]
    for name, variants in board.items():
        for key, r in list(variants.items())[:2]:
            rows.append(dict(benchmark="SWE-bench", version=name+" / "+pin[:10],
                evaluator="SWE-bench公式。運営直接確認: "+({True:"あり",False:"未確認掲載",None:"UNKNOWN"}[r["checked"]]),
                subject=r["subject"], model=r["model"], metric="解決率",value=r["value"],unit="%",
                source=BASE+"/"+pin+"/data/leaderboards.json", date=r["date"], retrieved=when, submission=key,
                conditions="実験システム・実行条件は提出ごとに異なる。エージェント: "+r["agent"],
                rights="SWE-bench（CC BY-NC 4.0）。集計値の限定抜粋・日本語化。 "+LIC,
                method="GitHub固定版公開データの集計列。行の日付は提出日。UAB独自評価ではありません。"))
    return rows

def arena_parse(raw):
    if len(raw)>32_768:
        raise ValueError("source exceeds Arena page limit")
    data=json.loads(raw)
    if data["partial"] or len(data["rows"])!=3:
        raise ValueError("partial or unexpected Arena page")
    version="text/latest/offset=0,length=3"
    records={}
    for i,e in enumerate(data["rows"]):
        row=e["row"]
        if e["row_idx"]!=i or e["truncated_cells"]:
            raise ValueError("truncated Arena record")
        cat=_text(row["category"])
        day=dt.date.fromisoformat(row["leaderboard_publish_date"]).isoformat()
        model=_text(row["model_name"])
        val, low, high = (row[k] for k in ("rating","rating_lower","rating_upper"))
        votes=row["vote_count"]
        if (any(type(v) not in (int,float) or not math.isfinite(v) for v in (val,low,high,votes))
                or not low<=val<=high or votes<=0 or votes!=int(votes)):
            raise ValueError("invalid Arena rating metadata")
        key=cat+"/"+model
        if key in records:
            raise ValueError("duplicate Arena identity")
        records[key]=dict(category=cat,date=day,model=model,organization=_text(row["organization"]),
                          value=val,low=low,high=high,votes=int(votes))
    return {version:records}

def arena_portal(board,when):
    return [dict(benchmark="Arena",version=scope,evaluator="Arena（lmarena-ai）",
                 subject=r["model"],model=r["model"],metric="Arena Rating",value=r["value"],unit="rating",
                 source=ARENA_URL,date=r["date"],retrieved=when,
                 conditions=f"{r['category']}。報告された下限 {r['low']:.2f}、上限 {r['high']:.2f}、投票数 {r['votes']}。サービス全体の測定ではない。",
                 rights="Arena leaderboard-dataset（CC BY 4.0）。先頭ページ3行の抜粋。 "+ARENA_CARD,
                 method="公式 Dataset Viewer HTTP JSON。取得時バイトのハッシュは来歴台帳参照。") 
            for scope,rows in board.items() for r in rows.values()]

def one_shot(url=SOURCE, opener=urllib.request.urlopen, limit=LIMIT):
    # Fixed publisher, bounded size and timeout, no background polling or retries.
    with opener(url, timeout=12) as response:
        if response.status!=200 or response.geturl()!=url:
            raise ValueError("different source or HTTP failure")
        return response.read(limit+1)

def ingest(raw, directory, when, match=SWE_PREVIOUS, parser=parse):
    try:
        norms=parser(raw)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return {"status":"FAILED", "error":type(exc).__name__, "retrieved":when}
    dest=pathlib.Path(directory)
    dest.mkdir(parents=True, exist_ok=True)
    sha=digest(raw)
    path=dest / (sha+".json")
    payload=json.dumps(norms, ensure_ascii=False, sort_keys=True)
    try:
        with path.open("x",encoding="utf-8") as f:
            f.write(payload)
        stored="NEW"
    except FileExistsError:
        if path.read_text(encoding="utf-8")!=payload:
            return {"status":"FAILED","error":"history record inconsistent","retrieved":when}
        stored="ALREADY_PRESENT"
    return {"status":"OK","stored":stored,"sha256":sha,"bytes":len(raw),"retrieved":when,
            "previous_sha256":match,"byte_comparison":("IDENTICAL" if sha==match else "DIFFERENT"),
            "counts":{k:len(v) for k,v in norms.items()}}
    
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",choices=("swe","arena"),default="swe")
    p.add_argument("--file",type=pathlib.Path,help="Use a previously acquired file instead of one HTTP GET.")
    p.add_argument("--previous",type=pathlib.Path,help="Compare against past raw bytes for the same publisher, no network.")
    p.add_argument("--swe-ref",default=PIN,help="Explicit later SWE publisher commit (full 40 hexadecimal characters).")
    p.add_argument("--history",type=pathlib.Path,required=True,help="Private local destination; only aggregate metrics are copied.")
    p.add_argument("--from-file-observed-at",help="Original retrieval UTC time when using --file.")
    a=p.parse_args()
    if a.file and not a.from_file_observed_at:
        p.error("--file requires an original --from-file-observed-at")
    arena=a.source=="arena"
    if not re.fullmatch(r"[0-9a-f]{40}",a.swe_ref) or (arena and a.swe_ref!=PIN):
        p.error("specify a full SWE publisher commit with --source swe")
    if a.file and a.swe_ref!=PIN:
        p.error("unverified custom refs cannot label a local input")
    url,limit,parser,view,previous=(ARENA_URL,32_768,arena_parse,arena_portal,ARENA_PREVIOUS) if arena else (
        BASE+"/"+a.swe_ref+"/data/leaderboards.json",LIMIT,parse,lambda b,w:portal(b,w,a.swe_ref),SWE_PREVIOUS)
    try:
        if a.file:
            with a.file.open("rb") as f: raw=f.read(limit+1)
        else:
            raw=one_shot(url,limit=limit)
        when=a.from_file_observed_at or dt.datetime.now(dt.timezone.utc).isoformat()
        delta=None
        if a.previous:
            with a.previous.open("rb") as f:
                prior=f.read(limit+1)
            previous=digest(prior)
            delta=difference(parser(prior),parser(raw))
        summary=ingest(raw,a.history,when,previous,parser)
        if summary["status"]=="OK":
            summary["rows"]=view(parser(raw),when)
            summary["delta"]=delta
            summary["source"]=url
            summary["method"]="OPERATOR_LOCAL_FILE" if a.file else "HTTP_ON_DEMAND"
    except (OSError, ValueError, KeyError, TypeError, AttributeError, TimeoutError) as exc:
        summary={"status":"FAILED","error":str(exc),"checked_at":dt.datetime.now(dt.timezone.utc).isoformat()}
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    sys.exit(int(summary["status"]!="OK"))
