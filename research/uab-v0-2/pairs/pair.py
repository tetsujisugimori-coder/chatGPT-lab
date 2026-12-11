"""Append-only private prompt/response pairs; explicitly scoped to captured bytes."""
import base64,binascii,hashlib,json,sqlite3,re
from datetime import datetime
API='uab2-pair-v1'
MAX=1<<20
ROLE=('requested_input','submitted_visible','captured_output','internal_context')
SCOPES={'LOCAL_FILE','VISIBLE_TOOL_ARGUMENT','VISIBLE_AGENT_FINAL','LOCAL_SYNTHETIC','NOT_EXPOSED'}
KINDS={'SYNTHETIC','OWN_AI_RESPONSE'}
STATUSES={'PASS','FAIL','UNKNOWN','NOT_TESTED','BLOCKED','HOLD','PARTIAL'}
def canon(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def key(trial,attempt):
 if not isinstance(trial,str) or not re.fullmatch(r'[a-zA-Z0-9_.:-]{1,120}',trial) or type(attempt) is not int or not 0<attempt<=2**31-1:raise ValueError('trial identity')
 return trial,attempt
def capture(trial,attempt,role,surface,raw):
 key(trial,attempt)
 if role not in ROLE or surface not in SCOPES:raise ValueError('capture role or surface')
 if raw is None:
  if surface!='NOT_EXPOSED':raise ValueError('unknown surface')
  return dict(trial=trial,attempt=attempt,role=role,surface=surface,state='UNKNOWN',b64=None,size=None,sha256=None)
 if not isinstance(raw,bytes) or len(raw)>MAX or role=='internal_context' or surface=='NOT_EXPOSED':raise ValueError('invalid raw bytes/surface')
 raw.decode('utf-8',errors='strict')
 return dict(trial=trial,attempt=attempt,role=role,surface=surface,state='CAPTURED',b64=base64.b64encode(raw).decode(),size=len(raw),sha256=sha(raw))
def validated_bytes(x,trial,attempt,role):
 key(x.get('trial'),x.get('attempt'))
 if (x.get('trial'),x.get('attempt'),x.get('role'))!=(trial,attempt,role):raise ValueError('misbound capture')
 if x.get('state')=='UNKNOWN':
  if x==capture(trial,attempt,role,x.get('surface'),None):return None
  raise ValueError('false missing state')
 if x.get('state')!='CAPTURED' or not isinstance(x.get('b64'),str) or len(x['b64'])>4*((MAX+2)//3) or type(x.get('size')) is not int:raise ValueError('invalid encoding')
 try:b=base64.b64decode(x['b64'],validate=True)
 except (binascii.Error,ValueError) as e:raise ValueError('invalid base64') from e
 if x!=capture(trial,attempt,role,x.get('surface'),b):raise ValueError('byte integrity mismatch')
 return b
def validate(row):
 trial,attempt=key(row.get('trial'),row.get('attempt'))
 if row.get('schema')!=API or row.get('kind') not in KINDS or row.get('scope')!='OWNER_PRIVATE':raise ValueError('boundary')
 captures=row.get('captures')
 if not isinstance(captures,dict) or set(captures)!=set(ROLE):raise ValueError('four surfaces')
 b={r:validated_bytes(captures[r],trial,attempt,r) for r in ROLE}
 permitted=({'requested_input':{'LOCAL_SYNTHETIC'},'submitted_visible':{'LOCAL_SYNTHETIC','NOT_EXPOSED'},'captured_output':{'LOCAL_SYNTHETIC','NOT_EXPOSED'}} if row['kind']=='SYNTHETIC' else {'requested_input':{'LOCAL_FILE'},'submitted_visible':{'VISIBLE_TOOL_ARGUMENT','NOT_EXPOSED'},'captured_output':{'VISIBLE_AGENT_FINAL','NOT_EXPOSED'}})
 if any(captures[k]['surface'] not in options for k,options in permitted.items()):raise ValueError('capture surface conflicts with series')
 if b['requested_input'] is None:raise ValueError('missing requested bytes')
 if b['submitted_visible'] is not None and b['submitted_visible']!=b['requested_input']:raise ValueError('submitted differs from fixed test')
 if attempt==1:
  if row.get('retry_of') is not None:raise ValueError('unexpected retry')
 elif type(row.get('retry_of')) is not int or not 1<=row['retry_of']<attempt:raise ValueError('invalid retry link')
 for field in ('prompt_version','rubric_sha256','aep','run_status','recorded_at'):
  if not isinstance(row.get(field),str) or not row[field]:raise ValueError(field)
 if not re.fullmatch(r'[0-9a-f]{64}',row['rubric_sha256']):raise ValueError('rubric digest')
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z',row['recorded_at']):raise ValueError('UTC recorded_at')
 datetime.fromisoformat(row['recorded_at'])
 if row['run_status'] not in STATUSES:raise ValueError('status')
 if row['run_status']=='PASS' and (b['submitted_visible'] is None or b['captured_output'] is None):raise ValueError('PASS without capture')
 ev=row.get('evaluation')
 if ev is not None:
  if not isinstance(ev,dict) or ev.get('trial')!=trial or type(ev.get('attempt')) is not int or ev.get('attempt')!=attempt:raise ValueError('misbound score')
  if b['captured_output'] is None or ev.get('answer_sha256')!=sha(b['captured_output']) or ev.get('rubric_sha256')!=row['rubric_sha256']:raise ValueError('score bytes/rubric')
  if ev.get('status')!=row['run_status'] or ev.get('status') not in ('PASS','FAIL'):raise ValueError('score outcome mismatch')
 elif row['run_status'] in ('PASS','FAIL'):raise ValueError('missing attached evaluation')
 return row
def connect(path):
 c=sqlite3.connect(path,timeout=5)
 c.execute('CREATE TABLE IF NOT EXISTS attempts(trial TEXT, attempt INTEGER, sha TEXT, blob BLOB, PRIMARY KEY(trial,attempt))');return c
def insert(c,row):
 validate(row);body=canon(row);d=sha(body);k=(row['trial'],row['attempt'])
 with c:
  c.execute('BEGIN IMMEDIATE')
  prev=c.execute('SELECT sha,blob FROM attempts WHERE trial=? AND attempt=?',k).fetchone()
  if prev:
   if prev!=(d,body):raise ValueError('duplicate key different content')
   return 'UNCHANGED'
  if row['attempt']>1:
   parent=read(c,row['trial'],row['retry_of'])
   if parent is None:raise ValueError('retry predecessor missing')
   if any(parent[k]!=row[k] for k in ('kind','prompt_version','rubric_sha256','aep')) or parent['captures']['requested_input']['sha256']!=row['captures']['requested_input']['sha256']:
    raise ValueError('retry protocol mismatch; use new trial')
  c.execute('INSERT INTO attempts VALUES(?,?,?,?)',(*k,d,body))
 return 'ADDED'
def read(c,trial,attempt):
 x=c.execute('SELECT sha,blob FROM attempts WHERE trial=? AND attempt=?',key(trial,attempt)).fetchone()
 if not x:return None
 if sha(x[1])!=x[0]:raise ValueError('record integrity')
 o=validate(json.loads(x[1]))
 if key(o['trial'],o['attempt'])!=(trial,attempt):raise ValueError('storage misbinding')
 return o
def public_receipt(row):
 """Public path: validate private original but export no user-supplied free text, hash or id."""
 validate(row)
 return {'schema':'uab2-public-receipt-v1','visibility':'REDACTED','recorded_kind':row['kind'],'recorded_run_status':row['run_status'],'origin_authentication':'NOT_VALIDATED','raw_content':'NOT_PUBLISHED'}
