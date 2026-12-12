"""UAB5 manual one-snapshot importer. No credentials, tasks, dispatch or scheduled work."""
import argparse,collections,datetime,hashlib,json,math,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
UTC=datetime.timezone.utc
MAX=6_000_000
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate key")
        d[k]=v
    return d
def parser(raw):
    return json.loads(raw,object_pairs_hook=_unique,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
def _bind(source,url,version):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.port or u.fragment:
        raise ValueError('URL not an official export')
    if source=='SWE':
        return re.fullmatch(r'[a-f0-9]{40}',version) and u.netloc=='raw.githubusercontent.com' and u.path==f'/SWE-bench/swe-bench.github.io/{version}/data/leaderboards.json' and not u.query
    if source=='Arena':
        q=parse_qs(u.query,strict_parsing=True)
        return version=='text/latest (mutable)' and u.netloc=='datasets-server.huggingface.co' and u.path=='/rows' and q.get('dataset')==['lmarena-ai/leaderboard-dataset'] and q.get('config')==['text'] and q.get('split')==['latest'] and set(q)=={'dataset','config','split','offset','length'} and all(len(q.get(k,[]))==1 and q[k][0].isdigit() for k in ('offset','length'))
    return False
def normalize(raw,source,url,version,utc):
    if not 0<len(raw)<=MAX or not _bind(source,url,version):raise ValueError('size or registered source binding')
    when=datetime.datetime.fromisoformat(utc)
    if when.utcoffset()!=datetime.timedelta(0) or when>datetime.datetime.now(UTC):raise ValueError('UTC not in future required')
    data=parser(raw); rows=[];warnings=[]
    if source=='SWE':
        versions=set()
        for board in data['leaderboards']:
            v=board['name']
            if v in versions:raise ValueError('duplicate evaluation')
            versions.add(v)
            for x in board['results']:
                rows.append(dict(evaluation=v,model=x.get('model_display') or x.get('name'),product=x.get('agent'),condition=x.get('folder'),metric='resolved_percent',value=x.get('resolved'),published=x.get('date'),source_id=x.get('folder')))
    elif source=='Arena':
        q=parse_qs(urlsplit(url).query)
        off,limit=(int(q[k][0]) for k in ('offset','length'))
        actual=data['rows']
        if not 1<=limit<=100 or len(actual)>limit or [r.get('row_idx') for r in actual]!=list(range(off,off+len(actual))):
            raise ValueError('page does not match registered offset/length')
        seen_indexes=set()
        for row in actual:
            if row['row_idx'] in seen_indexes:raise ValueError('duplicate source row')
            seen_indexes.add(row['row_idx'])
            x=row['row']
            rows.append(dict(evaluation='text/latest',model=x.get('model_name'),product=None,condition=x.get('category'),metric='rating',value=x.get('rating'),published=x.get('leaderboard_publish_date'),source_id=row['row_idx']))
    if not rows:raise ValueError('empty result')
    identities=set()
    for n,x in enumerate(rows):
        key=(x['evaluation'],x['metric'],x['source_id'])
        value=x['value']
        if not x['model'] or x['source_id'] is None or not x['condition'] or (source=='SWE' and not x['product']):warnings.append(dict(row=n,kind='MISSING_METADATA'))
        if type(value) not in (int,float) or not math.isfinite(value) or (source=='SWE' and not 0<=value<=100):
            warnings.append(dict(row=n,kind='MISSING_OR_INVALID_SCORE'))
        if x['source_id'] is not None and key in identities:warnings.append(dict(row=n,kind='DUPLICATE_SOURCE_ID'))
        identities.add(key)
    return dict(source=source,url=url,version=version,utc=when.isoformat(),mode='MANUAL_SNAPSHOT_REPLAY',scope=urlsplit(url).query if source=='Arena' else version,raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),rows=rows,warnings=warnings,ready_for_ranking=False)
def difference(old,new):
    if old['source']!=new['source']:raise ValueError('cross-source comparison prohibited')
    if old['version']!=new['version']:return {'state':'VERSION_CHANGED_DO_NOT_COMPARE'}
    if old.get('scope')!=new.get('scope'):return {'state':'SCOPE_CHANGED_DO_NOT_COMPARE'}
    if old['warnings'] or new['warnings']:return {'state':'HOLD_INCOMPLETE_SNAPSHOT'}
    if old['source']=='Arena' and old['raw_sha256']!=new['raw_sha256']:
        return {'state':'MUTABLE_PAGE_CONTENT_CHANGED_NO_STABLE_MODEL_ID','raw_equal':False}
    def keys(d):
        return {(r['evaluation'],r['source_id'],r['metric']):r for r in d['rows']}
    a,b=keys(old),keys(new); common=a.keys()&b.keys()
    return dict(state='COMPARE_REGISTERED_SNAPSHOT_ONLY',raw_equal=old['raw_sha256']==new['raw_sha256'],added=len(b.keys()-a.keys()),removed=len(a.keys()-b.keys()),renamed=sum(a[k]['model']!=b[k]['model'] for k in common),changed_values=sum(a[k]['value']!=b[k]['value'] for k in common))
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('source',choices=['SWE','Arena']); a.add_argument('snapshot',type=Path)
    for name in ('url','version','utc'):a.add_argument('--'+name,required=True)
    a.add_argument('--previous-receipt',type=Path)
    p=a.parse_args()
    try:
        with p.snapshot.open('rb') as f: raw=f.read(MAX+1)
        out=normalize(raw,p.source,p.url,p.version,p.utc)
        if p.previous_receipt:
            with p.previous_receipt.open('rb') as f: prior=f.read(MAX+1)
            if len(prior)>MAX:raise ValueError('prior receipt limit')
            out['diff']=difference(parser(prior),out)
        print(json.dumps(out,ensure_ascii=False,allow_nan=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as e: a.exit(2,'HOLD: '+str(e)+'\n')
if __name__=='__main__':main()
