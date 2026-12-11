"""UAB v0.1, research-only; no implicit network or paid execution."""
import sqlite3, json, hashlib, re, time, math
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
V='0.1'
LAYERS=('model','product','mode','state','tools','environment','orchestration')
STATUSES='PASS FAIL PARTIAL HOLD BLOCKED UNKNOWN NOT_TESTED UNSUPPORTED NOT_APPLICABLE'.split()
KINDS={
 'aep':('layers','observed_at','evidence'),
 'definition':('category','input','oracle','version'),
 'plan':('definition','aep','scope','timeout_ms','authorization'),
 'run':('plan','attempt','started_at','status','maturity','evidence'),
 'result':('run','score','status','series'),
 'public':('source','source_url','series','subject','benchmark','version','dataset','scope','effort','tools','trials','scoring','unit','direction','value','evaluation_date','observed_at','evaluator'),
 'observation':('mode','source_kind','observed_at','direct','interpretation','hypotheses','unknown','next_tests','sharing','redaction'),
 'evidence':('sha256','size','origin','retrieved_at','custody'),
 'transition':('before','after','reason','observed_at','evidence'),
 'comparison':('left','right','axis','verdict','reasons')
}
SERIES=('OFFICIAL_SELF','INDEPENDENT','BENCHMARK_OPERATOR','OWN_MEASURED','OBSERVATION','SYNTHETIC')
def utc(s):
 if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z',s): raise ValueError('UTC timestamp')
 return datetime.fromisoformat(s)
def eval_date(x):
 if x=='UNKNOWN':return
 bits=x.split('/')
 if len(bits)>2:raise ValueError('evaluation date')
 out=[]
 for t in bits:
  if not re.fullmatch(r'\d{4}(?:-\d\d(?:-\d\d)?)?',t):raise ValueError('evaluation date')
  out.append(datetime.fromisoformat(t+('-01-01' if len(t)==4 else '-01' if len(t)==7 else '')))
 if out!=sorted(out):raise ValueError('evaluation date range')
def validate(x):
 if not isinstance(x,dict) or not isinstance(x.get('kind'),str) or x['kind'] not in KINDS: raise ValueError('kind')
 k=x['kind']
 if x.get('schema')!=V or not isinstance(x.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',x['id']): raise ValueError('id/schema')
 for p in KINDS[k]:
  if p not in x: raise ValueError('missing '+p)
 if 'status' in x and x['status'] not in STATUSES: raise ValueError('status')
 if 'series' in x and x['series'] not in SERIES: raise ValueError('series')
 for field in [f for f in x if f.endswith('_at')]:
  utc(x[field])
 if k=='aep':
  if not isinstance(x['layers'],dict) or set(x['layers'])!=set(LAYERS): raise ValueError('seven layers')
  for y in x['layers'].values():
   if not isinstance(y,dict) or set(y)!={'value','status','basis'} or y['status'] not in ('PASS','UNKNOWN','NOT_APPLICABLE','NOT_TESTED') or not isinstance(y['basis'],str) or (y['status']=='PASS' and (not y['basis'] or y['value'] in (None,'','UNKNOWN'))): raise ValueError('layer evidence')
 if k=='public':
  if x['series'] not in SERIES[:3] or not isinstance(x['source_url'],str) or urlsplit(x['source_url']).scheme!='https' or not urlsplit(x['source_url']).hostname: raise ValueError('source series / URL')
  if type(x['value']) not in (int,float) or not math.isfinite(x['value']): raise ValueError('value')
  if x['unit']=='%' and not 0<=x['value']<=100: raise ValueError('percent')
  if x['direction'] not in ('higher','lower'): raise ValueError('direction')
  if x['trials'] is not None and (type(x['trials'])!=int or x['trials']<1): raise ValueError('trials')
  for field in ('source','source_url','subject','benchmark','version','dataset','scope','effort','tools','scoring','unit','direction','evaluation_date','evaluator'):
   if not isinstance(x[field],str) or not x[field].strip(): raise ValueError(field)
  eval_date(x['evaluation_date'])
 if k=='observation':
  if x['mode'] not in ('EXPLORATORY','CONFIRMATORY') or x['source_kind'] not in ('RECORDING','SCREENSHOT','AUDIO','TEXT_REFERENCE','SYNTHETIC'): raise ValueError('observation')
  if any(not isinstance(x[f],list) or any(not isinstance(i,str) for i in x[f]) for f in ('direct','interpretation','hypotheses','unknown','next_tests','sharing')): raise ValueError('observation arrays')
  if x['source_kind']=='TEXT_REFERENCE' and x['direct']: raise ValueError('no recording observed')
 if k=='evidence' and (not isinstance(x['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',x['sha256']) or type(x['size']) is not int or x['size']<0): raise ValueError('bytes')
 if k=='run' and (type(x['attempt']) is not int or x['attempt']<1 or x['maturity'] not in ['AM-'+str(i) for i in range(6)]): raise ValueError('attempt/maturity')
 return x
COMPARE_FIELDS=('benchmark','version','dataset','scope','effort','tools','trials','scoring','unit','direction','evaluator')
def compare(a,b):
 validate(a);validate(b)
 if a['kind']!=b['kind'] or a['kind']!='public': return '比較不能',['系列種別']
 known=lambda x:x is not None and not (isinstance(x,str) and x.strip().upper() in ('UNKNOWN','NOT_TESTED',''))
 diffs=[k for k in COMPARE_FIELDS if known(a[k]) and known(b[k]) and a[k]!=b[k]]
 if any(k in diffs for k in COMPARE_FIELDS if k!='evaluator'): return '比較不能',diffs
 gaps=[k for k in COMPARE_FIELDS+('evaluation_date',) if not known(a[k]) or not known(b[k])]
 if gaps: return '情報不足',gaps
 if a['evaluation_date']!=b['evaluation_date']: diffs.append('evaluation_date')
 if diffs or a['series']!=b['series']: return '条件付き比較可能',diffs+(['出典系列'] if a['series']!=b['series'] else [])
 return '比較可能',[]
def stamp():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def db(path):
 c=sqlite3.connect(path,timeout=3)
 c.executescript('''CREATE TABLE IF NOT EXISTS rows(id TEXT, rev INTEGER, semantic TEXT, payload BLOB, PRIMARY KEY(id,rev));
 CREATE TABLE IF NOT EXISTS fetches(at TEXT, source TEXT, status TEXT, raw_sha TEXT, reasons TEXT);
 CREATE TABLE IF NOT EXISTS runs(plan TEXT, attempt INTEGER, status TEXT, raw BLOB, PRIMARY KEY(plan,attempt));''')
 return c
class ManualJSON:
 def fetch(self,path): return Path(path).read_bytes()
 def records(self,raw):
  x=json.loads(raw)
  if not isinstance(x,list) or not x: raise ValueError('expected nonempty array')
  return [validate(a) for a in x]
class ManualCSV:
 def fetch(self,path): return Path(path).read_bytes()
 def records(self,raw):
  import csv, io
  out=[]
  for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
   row['trials']=int(row['trials']) if row.get('trials') else None; row['value']=float(row['value'])
   out.append(validate(row))
  if not out: raise ValueError('empty CSV')
  return out
def ingest(c,adapter,locator,source):
 raw=None
 try:
  raw=adapter.fetch(locator)
  if len(raw)>1048576: raise ValueError('limit')
  records=adapter.records(raw); seen=set(); changes=[]
  for x in records:
   if x['id'] in seen: raise ValueError('duplicate input ID')
   seen.add(x['id'])
  with c:
   c.execute('BEGIN IMMEDIATE')
   for x in records:
    semantic=digest(canon({k:v for k,v in x.items() if k!='observed_at'}))
    prev=c.execute('SELECT rev,semantic,payload FROM rows WHERE id=? ORDER BY rev DESC LIMIT 1',(x['id'],)).fetchone()
    if prev and prev[1]==semantic: changes.append('unchanged');continue
    if prev:
     old=json.loads(prev[2])
     if any(x.get(k)!=old.get(k) for k in ('kind','source','series','subject')): raise ValueError('record identity changed')
     if x.get('corrects_sha256')!=prev[1] or utc(x.get('observed_at'))<=utc(old.get('observed_at')): raise ValueError('unlinked or stale correction')
    c.execute('INSERT INTO rows VALUES(?,?,?,?)',(x['id'],prev[0]+1 if prev else 1,semantic,canon(x)));changes.append('updated' if prev else 'new')
   c.execute('INSERT INTO fetches VALUES(?,?,?,?,?)',(stamp(),source,'PASS',digest(raw),json.dumps(changes)))
  return changes
 except (OSError,ValueError,TypeError) as e:
  with c:c.execute('INSERT INTO fetches VALUES(?,?,?,?,?)',(stamp(),source,'FAIL',digest(raw) if raw is not None else None,str(e)))
  raise
def smoke(c,plan,attempt):
 if plan!='synthetic-json-v1' or type(attempt) is not int or attempt<1: raise ValueError('sole approved synthetic plan')
 with c:c.execute('INSERT INTO runs VALUES(?,?,?,?)',(plan,attempt,'RUNNING',None))
 start=time.monotonic_ns()
 expected=b'{"a":1,"b":2}'
 got=canon({'b':2,'a':1})
 result={'series':'SYNTHETIC','path':'Local Runner','plan':plan,'attempt':attempt,'duration_ns':time.monotonic_ns()-start,'status':'PASS' if got==expected else 'FAIL','output_sha256':digest(got),'network_calls':0,'maturity':'AM-3'}
 with c:c.execute('UPDATE runs SET status=?,raw=? WHERE plan=? AND attempt=?',(result['status'],canon(result),plan,attempt))
 return result
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('operation',choices=['validate','collect-json','collect-csv','smoke']);p.add_argument('input',nargs='?');p.add_argument('--db',default='uab.sqlite');p.add_argument('--attempt',type=int,default=1);a=p.parse_args()
 if a.operation=='validate':
  data=json.loads(Path(a.input).read_bytes());print([validate(x)['id'] for x in data])
 elif a.operation=='smoke':print(json.dumps(smoke(db(a.db),'synthetic-json-v1',a.attempt)))
 else:print(ingest(db(a.db),ManualJSON() if a.operation.endswith('json') else ManualCSV(),a.input,a.operation))
