#!/usr/bin/env python3
"""UAB D/E: manual, fixed-source public Arena sample. Standard library only."""
import argparse
from datetime import date, datetime, timezone
import hashlib
import http.client
import json
import math
import multiprocessing as mp
from pathlib import Path
import sqlite3
import sys
import urllib.error
import urllib.request

SOURCE = 'Arena'
CARD = 'https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset'
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'
LICENSE_REVIEW = 'CC BY 4.0 dataset card; Arena attribution and transformation link required'
URL = ('https://datasets-server.huggingface.co/rows?dataset=lmarena-ai%2Fleaderboard-dataset'
       '&config=text&split=latest&offset=0&length=1')
ARM = 'FETCH-ARENA-TEXT-ROW-0'
MAX_BYTES = 32768
DEADLINE_S = 22
FIELDS = {'model_name','organization','license','rating','rating_lower','rating_upper','variance',
          'vote_count','rank','category','leaderboard_publish_date'}
class Rejected(ValueError): pass
def stamp(): return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def sha(b): return hashlib.sha256(b).hexdigest()
def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Rejected('REDIRECT_DENIED')
def wire():
    # No caller-supplied URLs/headers, authentication, cookies, alternate paths, retries or redirects.
    h = urllib.request.build_opener(NoRedirect())
    rq = urllib.request.Request(URL, method='GET', headers={
        'Accept':'application/json','Accept-Encoding':'identity','User-Agent':'UAB-Research-Collector/0.2'})
    with h.open(rq, timeout=12) as r:
        if r.status != 200 or r.geturl() != URL: raise Rejected('UNEXPECTED_HTTP_RESPONSE')
        if r.headers.get_content_type() != 'application/json': raise Rejected('CONTENT_TYPE')
        if r.headers.get('Content-Encoding','identity').lower() != 'identity': raise Rejected('CONTENT_ENCODING')
        lengths = r.headers.get_all('Content-Length', [])
        if len(lengths)>1 or (lengths and (not lengths[0].isascii() or not lengths[0].isdigit()
                 or len(lengths[0]) > len(str(MAX_BYTES)) or int(lengths[0]) > MAX_BYTES)):
            raise Rejected('CONTENT_LENGTH')
        raw = r.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES: raise Rejected('BODY_LIMIT')
        if lengths and len(raw) != int(lengths[0]): raise Rejected('LENGTH_MISMATCH')
        return raw
def worker(sink):
    try: sink.send_bytes(b'S'+wire())
    except Rejected as e: sink.send_bytes(b'E'+str(e).encode('ascii'))
    except urllib.error.HTTPError as e: sink.send_bytes(f'EHTTP_{e.code}'.encode('ascii'))
    except (urllib.error.URLError, OSError, http.client.HTTPException): sink.send_bytes(b'ETRANSPORT_FAILURE')
    finally: sink.close()
def bounded_fetch():
    # Capture a wall-time limiter independently from per-operation network timeouts.
    ctx=mp.get_context('spawn')
    read,write=ctx.Pipe(duplex=False)
    p=ctx.Process(target=worker,args=(write,),daemon=True)
    p.start()
    write.close()
    try:
        if not read.poll(DEADLINE_S): raise Rejected('WALL_TIMEOUT')
        try: result=read.recv_bytes(MAX_BYTES+1)
        except (OSError, EOFError) as e: raise Rejected('FETCH_WORKER_FAILURE') from e
        if result[:1] != b'S': raise Rejected(result[1:].decode('ascii') or 'FETCH_WORKER_FAILURE')
        return result[1:]
    finally:
        read.close()
        p.join(.2)
        if p.is_alive(): p.terminate()
        p.join(1)
        if p.is_alive(): p.kill();p.join()
def pairs(items):
    result={}
    for k,v in items:
        if k in result: raise Rejected('DUPLICATE_JSON_KEY')
        result[k]=v
    return result
def constant(x): raise Rejected('NONFINITE_JSON')
def strict_number(x, name, int_only=False, nullable=False):
    if x is None and nullable: return None
    if type(x) not in (int,float) or abs(x)>1e9 or not math.isfinite(x) or (int_only and x!=int(x)):
        raise Rejected('INVALID_'+name.upper())
    return int(x) if int_only else float(x)
def s(row,k,n=180):
    v=row.get(k)
    if not isinstance(v,str) or not v or v != v.strip() or len(v)>n or any(not z.isprintable() for z in v):
        raise Rejected('INVALID_'+k.upper())
    return v
def normalize(raw):
    if not raw or len(raw)>MAX_BYTES: raise Rejected('BODY_LIMIT_OR_EMPTY')
    try: obj=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=constant)
    except Rejected: raise
    except (UnicodeError,ValueError,RecursionError) as e: raise Rejected('INVALID_JSON_UTF8') from e
    if not isinstance(obj,dict) or obj.get('partial') is not False: raise Rejected('PARTIAL_OR_INVALID_ENVELOPE')
    n=obj.get('num_rows_total')
    if type(n) is not int or n<1: raise Rejected('INVALID_ROW_COUNT')
    features=obj.get('features')
    if (not isinstance(features,list) or len(features)!=len(FIELDS)
            or not all(isinstance(z,dict) and isinstance(z.get('name'),str) for z in features)
            or {z['name'] for z in features}!=FIELDS): raise Rejected('SCHEMA_DRIFT_FEATURES')
    rs=obj.get('rows')
    if not isinstance(rs,list) or len(rs)!=1 or not isinstance(rs[0],dict): raise Rejected('EXPECTED_ONE_ROW')
    entry=rs[0]
    if type(entry.get('row_idx')) is not int or entry['row_idx']!=0 or entry.get('truncated_cells')!=[]:
        raise Rejected('WRONG_OR_TRUNCATED_ROW')
    row=entry.get('row')
    if not isinstance(row,dict) or set(row)!=FIELDS: raise Rejected('SCHEMA_DRIFT_ROW')
    model=s(row,'model_name'); category=s(row,'category')
    if category != 'overall': raise Rejected('UNEXPECTED_CATEGORY')
    published=s(row,'leaderboard_publish_date',10)
    try:
        if date.fromisoformat(published).isoformat()!=published: raise ValueError()
    except ValueError as e: raise Rejected('INVALID_PUBLICATION_DATE') from e
    score=strict_number(row['rating'],'rating')
    lower=strict_number(row['rating_lower'],'rating_lower',nullable=True)
    upper=strict_number(row['rating_upper'],'rating_upper',nullable=True)
    if (lower is None)!=(upper is None) or lower is not None and not (lower<=score<=upper):
        raise Rejected('INVALID_INTERVAL')
    variance=strict_number(row['variance'],'variance',nullable=True)
    count=strict_number(row['vote_count'],'votes',int_only=True)
    rank=strict_number(row['rank'],'rank',int_only=True,nullable=True)
    if count<=0 or rank is not None and rank<=0 or variance is not None and variance<0:
        raise Rejected('INVALID_VOTE_RANK_OR_VARIANCE')
    return {'schema':'0.2','id':'arena-text-'+sha(canon([category,s(row,'organization'),model]).encode('utf-8'))[:24],
        'series':'BENCHMARK_OPERATOR','source':SOURCE,'dataset_card':CARD,'source_url':URL,
        'dataset_license':'CC BY 4.0','license_url':LICENSE,'modified':'One publisher row normalized; no score conversion',
        'dataset_id':'lmarena-ai/leaderboard-dataset','config':'text','split':'latest','row_index':0,
        'snapshot_kind':'MUTABLE_LIVE_ENDPOINT','dataset_revision':'UNKNOWN',
        'leaderboard_publish_date':published,'evaluation_date':'UNKNOWN','benchmark':'Arena Text',
        'category':category,'subject':model,'organization':s(row,'organization'),
        'model_license_label':s(row,'license'),'unit':'Arena rating points','direction':'higher',
        'value':score,'confidence_interval':[lower,upper],'vote_count':count,'rank_at_source':rank,
        'variance':variance,'trials':None,'evaluator':'Arena','harness':'UNKNOWN'}
def open_db(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""CREATE TABLE IF NOT EXISTS arena_raw (sha256 TEXT PRIMARY KEY,size INTEGER NOT NULL,body BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS arena_fetch (id INTEGER PRIMARY KEY, acquired_at TEXT NOT NULL,method TEXT NOT NULL,
          source_url TEXT NOT NULL,status TEXT NOT NULL,reason TEXT,raw_sha256 TEXT REFERENCES arena_raw,normalized TEXT);
        CREATE TABLE IF NOT EXISTS arena_ver (row_id TEXT, rev INTEGER, published TEXT, semantic_sha256 TEXT,
          fetch_id INTEGER NOT NULL REFERENCES arena_fetch,PRIMARY KEY(row_id,rev));""")
    return db
def collect(db, *, arm=None, fetcher=bounded_fetch, replay=None):
    method='MANUAL_REPLAY' if replay is not None else 'ARMED_LIVE'
    if replay is None and arm!=ARM: raise Rejected('MANUAL_ARM_REQUIRED')
    if replay is not None and (type(replay) is not int or replay<1 or arm is not None): raise Rejected('INVALID_REPLAY')
    raw=None; reason=None; normalized=None
    try:
        if replay is not None:
            row=db.execute('SELECT r.body,r.size,r.sha256 FROM arena_fetch f JOIN arena_raw r ON f.raw_sha256=r.sha256 WHERE f.id=?',(replay,)).fetchone()
            if row is None: raise Rejected('NO_SAVED_BYTES_TO_REPLAY')
            if len(row[0])!=row[1] or sha(row[0])!=row[2]:raise Rejected('RAW_DATABASE_CORRUPTION')
            raw=row[0]
        else: raw=fetcher()
        if not isinstance(raw,bytes) or len(raw)>MAX_BYTES: raw=None;raise Rejected('INVALID_BOUNDED_BYTES')
        normalized=normalize(raw)
    except Rejected as e: reason=str(e)
    except (OSError,TimeoutError,urllib.error.URLError): reason='TRANSPORT_FAILURE'
    h=sha(raw) if raw is not None else None
    db.execute('BEGIN IMMEDIATE')
    try:
        status='FAIL'
        if h is not None:
            db.execute('INSERT OR IGNORE INTO arena_raw VALUES(?,?,?)',(h,len(raw),raw))
            actual=db.execute('SELECT size,body FROM arena_raw WHERE sha256=?',(h,)).fetchone()
            if tuple(actual)!=(len(raw),raw): raise Rejected('RAW_DATABASE_CORRUPTION')
        if normalized is not None:
            semantic=sha(canon(normalized).encode())
            prev=db.execute('''SELECT v.rev,v.published,v.semantic_sha256,f.raw_sha256 FROM arena_ver v
              JOIN arena_fetch f ON f.id=v.fetch_id WHERE v.row_id=? ORDER BY v.rev DESC LIMIT 1''',(normalized['id'],)).fetchone()
            if replay is not None: status='REPLAY_VERIFIED_NO_PROMOTION'
            elif prev is None: status='NEW'
            elif normalized['leaderboard_publish_date']<prev['published']:
                status='STALE';reason='OLDER_PUBLISH_DATE_NOT_PROMOTED'
            elif prev['semantic_sha256']==semantic:
                status='UNCHANGED_EXACT_RAW' if prev['raw_sha256']==h else 'UNCHANGED_NORMALIZED'
            elif normalized['leaderboard_publish_date']==prev['published']:
                status='HELD_SAME_DAY';reason='CORRECTION_PROOF_REQUIRED'
            else: status='CHANGED_REVISION'
        at=stamp()
        rec=db.execute('INSERT INTO arena_fetch(acquired_at,method,source_url,status,reason,raw_sha256,normalized) VALUES(?,?,?,?,?,?,?)',
            (at,method,URL,status,reason,h,canon(normalized) if normalized is not None else None)).lastrowid
        if status in ('NEW','CHANGED_REVISION'):
            db.execute('INSERT INTO arena_ver VALUES(?,?,?,?,?)',(normalized['id'],prev['rev']+1 if prev else 1,
                normalized['leaderboard_publish_date'],semantic,rec))
        db.commit()
    except BaseException:
        db.rollback();raise
    return {'receipt_id':rec,'observed_at':at,'method':method,'status':status,'reason':reason,
        'exact_raw_sha256':h,'exact_raw_size':len(raw) if raw is not None else None,'replayed_receipt_id':replay,
        'source_url':URL,'attribution':SOURCE,'license':LICENSE_REVIEW,'record':normalized}
def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--arm',choices=[ARM],help='Explicit consent to a single public GET')
    mode.add_argument('--replay-receipt',type=int,help='Reprocess saved exact bytes offline')
    parser.add_argument('--db',required=True,help='Local SQLite evidence DB; not a synced database')
    p=parser.parse_args()
    with open_db(Path(p.db)) as db:
        out=collect(db,arm=p.arm,replay=p.replay_receipt)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return int(out['status'] in ('FAIL','STALE','HELD_SAME_DAY'))
if __name__=='__main__':
    sys.exit(cli())
