"""Private trial validation. Does not emit prompts or answers."""
import collections,hashlib,json,statistics,sys
from pathlib import Path
def wilson(k,n):
 z=1.959964;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;h=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/d
 return [max(0,c-h),min(c+h,1)]
def run(plan,trials):
 p=json.loads(Path(plan).read_bytes()); t=json.loads(Path(trials).read_bytes())
 assert len(t)==p['batch_cap']==len(p['order'])
 d={x["id"]:x for x in p["tasks"]}; z=collections.defaultdict(list)
 assert len({x['actor'] for x in t})==len(t)
 for i,(key,row) in enumerate(zip(p["order"],t),1):
  assert row["attempt"]==i and row["task"]==key[0] and row["style"]==key[1]
  oracle=d[key[0]];assert row['prompt']==oracle[key[1]]+"\n\n"+oracle["data"]
  answer=row['answer'];assert type(answer) is str
  z[key].append((answer==oracle["oracle"],len(answer.encode())))
 return {
  "id":"STYLE-003","planned":p["target"],"completed":len(t),"not_run":p["target"]-len(t),
  "capture":"exact visible final text, manual transcript; not native forensic export",
  "timing":"UNKNOWN","token_use":"UNKNOWN","internal_model":"UNKNOWN",
  "interval_note":"Wilson 95% per-cell descriptive under independent binomial assumptions only; not proof of equivalence and same tasks repeated.",
  "conditions":[dict(task=k[0],style=k[1],executed=len(v),planned=p["target_per_cell"],
  exact=sum(x[0] for x in v),response_bytes_min=min(x[1] for x in v),response_bytes_max=max(x[1] for x in v),
  response_bytes_median=statistics.median(x[1] for x in v),wilson95=wilson(sum(x[0] for x in v),len(v))) for k,v in sorted(z.items())]}
if __name__=="__main__":
 print(json.dumps(run(*sys.argv[1:]),ensure_ascii=False,indent=2))
