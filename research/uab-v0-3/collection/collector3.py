"""UAB3 bounded, one-shot public evidence collector (no timer or credential storage)."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import sqlite3
import subprocess
from urllib.parse import urlencode

ARENA_CARD = "https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset"
LIVEBENCH_LICENSE = "https://github.com/LiveBench/LiveBench#license"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
ARENA = "https://datasets-server.huggingface.co/rows"
# Fixed release label on the official LiveBench v1 site; bytes can still be corrected upstream.
LIVEBENCH = "https://livebench.ai/v1/table_2026_06_25.csv"
LIVEBENCH_HEADER = ("model,AMPS_Hard,code_completion,code_generation,connections,"
                    "consecutive_events,integrals_with_game,javascript,logic_with_navigation,"
                    "math_comp,olympiad,paraphrase,plot_unscrambling,python,simplify,spatial,"
                    "story_generation,summarize,tablejoin,tablereformat,theory_of_mind,"
                    "typescript,typos,zebra_puzzle").split(",")
SOFT_PAGE_BYTES, TOTAL_BYTES, PAGE_COUNT = 524288, 2097152, 4

class Rejected(ValueError): pass

def require(ok, reason):
    if not ok: raise Rejected(reason)

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def unique(keys):
    result = {}
    for k, v in keys:
        require(k not in result, "duplicate JSON key")
        result[k] = v
    return result

def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: require(False, "nonfinite JSON"))

def date(s):
    require(isinstance(s, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", s), "date shape")
    return dt.date.fromisoformat(s).isoformat()

def arena_url(offset, n):
    query = {"dataset":"lmarena-ai/leaderboard-dataset","config":"text",
             "split":"latest","offset":offset,"length":n}
    return ARENA + "?" + urlencode(query)

def arena_page(raw, offset, n):
    p = decode(raw)
    require(isinstance(p, dict) and p.get("partial") is False, "partial or invalid Arena response")
    items, total, features = p["rows"], p["num_rows_total"], p["features"]
    require(type(total) is int and total > 0 and total >= offset and len(items) == min(n, total-offset),
            "wrong Arena page length")
    require(isinstance(features, list), "Arena features not a list")
    schema = tuple((f["name"], f["type"]["dtype"]) for f in features)
    require(len(set(k for k, _ in schema)) == len(schema), "Arena duplicate features")
    required = {"model_name":"string","category":"string","rating":"float64",
                "vote_count":"float64","rank":"float64","leaderboard_publish_date":"string"}
    require(all(dict(schema).get(k) == v for k,v in required.items()), "Arena schema change")
    rows = []
    for idx, wrapped in enumerate(items, offset):
        row = wrapped["row"]
        require(type(wrapped["row_idx"]) is int and wrapped["row_idx"] == idx and
                wrapped.get("truncated_cells") == [], "Arena row indices/truncation")
        require(set(row) == set(dict(schema)), "Arena row schema differs from features")
        require(all(type(row[k]) is str and row[k].strip() for k in ("model_name","category")),
                "Arena blank key")
        for k in ("rating","vote_count","rank"):
            require(type(row[k]) in (float,int) and math.isfinite(row[k]),"Arena bad number")
        require(row["rank"] >= 1 and row["vote_count"] >= 0 and
                row["rank"] % 1 == row["vote_count"] % 1 == 0, "Arena non-integer rank/votes")
        rows.append(dict(kind="public", source="Arena", attribution=ARENA_CARD, license=CC_BY,
                         metric="Bradley–Terry preference rating", model=row["model_name"],
                         category=row["category"], value=row["rating"], votes=int(row["vote_count"]),
                         source_rank=int(row["rank"]), published=date(row["leaderboard_publish_date"]),
                         evaluation_date=None, revision=None, row_index=idx))
    return rows, total, schema

def livebench_csv(raw, expected_header=LIVEBENCH_HEADER):
    """Preserve each numeric cell as source-native; do not derive averages/rank."""
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""), strict=True)
    header = next(reader)
    require(2 <= len(header) <= 100 and all(k.strip() for k in header)
            and len(set(header)) == len(header), "LiveBench header")
    require(header[0].strip().lower() in {"model","model_name","model name"}, "LiveBench model header")
    require(header == expected_header, "LiveBench fixed-release column change")
    rows, models = [], set()
    for idx, fields in enumerate(reader, 1):
        require(len(fields) == len(header) and idx <= 1000, "LiveBench row width/count")
        model = fields[0].strip()
        require(model and model not in models, "blank/duplicate LiveBench model")
        models.add(model)
        scores = {}
        for k, x in zip(header[1:], fields[1:]):
            if x.strip() in {"", "N/A", "NA", "-"}: scores[k] = None
            else:
                require(re.fullmatch(r"\d+(?:\.\d+)?", x.strip()) is not None, "LiveBench non-score cell")
                value=float(x)
                require(math.isfinite(value) and 0 <= value <= 100, "LiveBench score range")
                scores[k] = value
        rows.append(dict(kind="public",source="LiveBench",attribution="https://livebench.ai/",
                         license=CC_BY,license_source=LIVEBENCH_LICENSE, model=model,scores=scores,
                         edition="2026-06-25 (source release label)",evaluation_date=None,
                         revision=None, metric="source column score, 0–100; no derived aggregate"))
    require(bool(rows), "LiveBench empty")
    return rows

def fetch(url):
    # Generated URLs only. Refuse redirect/non-200 and fail the whole capture on timeout.
    # No cookies, keys, redirects, retry loops, or scheduled runs.
    proc = subprocess.run(["curl","-q","--silent","--show-error","--proto","=https",
        "--max-time","10","--max-filesize",str(SOFT_PAGE_BYTES), "--write-out","\n%{http_code}",url],
        capture_output=True, timeout=12, check=False)
    require(proc.returncode == 0, f"transport: curl {proc.returncode}")
    raw, _, status = proc.stdout.rpartition(b"\n")
    require(status == b"200", f"transport HTTP {status.decode('ascii', errors='replace')[:8]}")
    require(len(raw) <= SOFT_PAGE_BYTES and raw, "transport empty or oversized")
    return raw

class Journal:
    def __init__(self, db):
        self.db = db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS blobs (digest TEXT PRIMARY KEY, body BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS page (run TEXT, ix INTEGER, url TEXT, digest TEXT,
            seen_at TEXT, PRIMARY KEY(run,ix), FOREIGN KEY(digest) REFERENCES blobs(digest));
        CREATE TABLE IF NOT EXISTS event (run TEXT, seen_at TEXT, status TEXT, detail TEXT);
        """)
    def receipt(self, run, status, detail):
        with self.db:
            self.db.execute("INSERT INTO event VALUES(?,?,?,?)",(run,now(),status,detail))
    def existing(self, run, ix, url):
        row=self.db.execute("SELECT p.url,b.digest,b.body FROM page p JOIN blobs b ON p.digest=b.digest WHERE p.run=? AND p.ix=?",(run,ix)).fetchone()
        if row:
            require(row[0] == url and sha(row[2]) == row[1], "checkpoint URL or digest mismatch")
            return row[2]
    def add(self, run, ix, url, raw):
        key=sha(raw)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO blobs VALUES(?,?)",(key,raw))
            s=self.db.execute("SELECT body FROM blobs WHERE digest=?",(key,)).fetchone()[0]
            require(s == raw,"existing BLOB differs")
            self.db.execute("INSERT OR IGNORE INTO page VALUES(?,?,?,?,?)",(run,ix,url,key,now()))
            require(self.existing(run,ix,url) == raw,"concurrent page change")
        return key

def plan(source,pages,n):
    require(source in {"arena","livebench"} and type(pages) is int and type(n) is int and
            1 <= pages <= PAGE_COUNT and 1 <= n <= 5,"plan limits")
    return [arena_url(i*n,n) for i in range(pages)] if source == "arena" else [LIVEBENCH]

def collect(j, source, attempt, pages=2, n=3, transport=fetch, page_cap=SOFT_PAGE_BYTES,
            total_cap=TOTAL_BYTES):
    urls=plan(source,pages,n)
    require(re.fullmatch(r"[\w.-]{1,48}",attempt) is not None,"attempt ID")
    run=source+":"+attempt+":"+sha(json.dumps(urls).encode())[:24]
    rows=[]; digests=[]; seen=set(); total_bytes=0; meta=None; prior=0
    try:
        for ix,url in enumerate(urls):
            old=j.existing(run,ix,url)
            raw=transport(url)
            total_bytes+=len(raw)
            require(0 < len(raw) <= page_cap and total_bytes<=total_cap,"capacity stop")
            if old is not None:
                require(sha(old)==sha(raw),"mutable checkpoint changed; start new attempt")
                prior+=1
            if source=="arena":
                out,total,signature=arena_page(raw,ix*n,n)
                dates={x["published"] for x in out}
                require(len(dates)<=1,"mixed Arena publication dates")
                if meta is not None:
                    require(meta[:2] == (total, signature), "Arena page snapshots differ")
                if out:
                    snapshot=(total,signature,next(iter(dates)))
                    require(meta is None or meta==snapshot,"Arena page snapshots differ")
                    meta=snapshot
            else:
                out=livebench_csv(raw)
            keys=[(x["model"],x.get("category")) for x in out]
            require(len(keys)==len(set(keys)) and not seen.intersection(keys),"duplicate model/category")
            seen.update(keys)
            rows.extend(out)
            digests.append(j.add(run,ix,url,raw))
            if source=="arena" and len(out)<n: break
        status="REPLAY_VERIFIED_NO_PROMOTION" if prior==len(digests) else "CAPTURED_NO_PROMOTION"
        j.receipt(run,status, f"pages={len(digests)}, resumed={prior}; mutable revision unavailable")
        return dict(run=run, status=status, rows=rows, sha256=digests, pages=urls[:len(digests)],
                    bytes=total_bytes, received_rows=len(rows), total_rows=meta[0] if meta else None,
                    provenance="retrieval from mutable endpoint; not an upstream pinned revision",
                    full_rank_verified=False, upstream_revision=None)
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,IndexError,StopIteration,
            OSError,sqlite3.Error,csv.Error,subprocess.TimeoutExpired) as e:
        detail=f"{type(e).__name__}: {e}"
        j.receipt(run,"HOLD",detail[:240])
        return dict(run=run,status="HOLD",reason=detail[:240],sha256=digests,
                    rows=[], checkpoint_pages=len(digests), full_rank_verified=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["arena","livebench"])
    parser.add_argument("--attempt",required=True)
    parser.add_argument("--journal",required=True)
    parser.add_argument("--page-count",default=2,type=int)
    parser.add_argument("--page-size",default=3,type=int)
    args=parser.parse_args()
    with sqlite3.connect(args.journal,timeout=3) as db:
        result=collect(Journal(db),args.source,args.attempt,args.page_count,args.page_size)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 2 if result["status"]=="HOLD" else 0

if __name__=="__main__":
    raise SystemExit(main())
