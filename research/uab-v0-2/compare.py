"""No coercion across evaluation series, units or protocols."""
HARD=('series','benchmark','version','taskset','task_count','harness','tools','trials','scoring','metric','unit','direction')
SOFT=('evaluator','evaluation_date','population')
def missing(v):return v is None or isinstance(v,str) and v.strip().upper() in ('','UNKNOWN','NOT_TESTED','UNSUPPORTED','N/A','NOT_APPLICABLE')
def compare(a,b):
 if a.get('id') and a['id']==b.get('id'):return '比較不可',['同一記録']
 differences=[k for k in HARD if not missing(a.get(k)) and not missing(b.get(k)) and (type(a[k]),a[k])!=(type(b[k]),b[k])]
 if differences:return '比較不可',differences
 gaps=[k for k in HARD+SOFT if missing(a.get(k)) or missing(b.get(k))]
 if gaps:return 'UNKNOWN',gaps
 differences=[k for k in SOFT if a[k]!=b[k]]
 if differences:return '条件付き比較可能',differences
 return '比較可能',[]
def main():
 a=dict(id='one',**{k:'pinned' for k in HARD+SOFT}); b=dict(a,id='two')
 assert compare(a,b)[0]=='比較可能'
 for k in HARD:assert compare(a,dict(b,**{k:'other'}))==('比較不可',[k])
 for k in SOFT:assert compare(a,dict(b,**{k:'other'}))==('条件付き比較可能',[k])
 for k in HARD+SOFT:assert compare(a,dict(b,**{k:' UNKNOWN '}))==('UNKNOWN',[k])
 assert compare(a,a)[0]=='比較不可'
 a['trials']=1
 assert compare(a,dict(b,trials=True))[0]=='比較不可'
 print(f'{3+2*(len(HARD)+len(SOFT))} matching controls')
if __name__=='__main__':main()
