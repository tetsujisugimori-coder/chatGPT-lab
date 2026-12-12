"""Bounded same-task comparison. No external data or untrusted programs."""
import hashlib,json,shutil,subprocess,sys,sqlite3
fixtures={
    "base":[("A",7,1),("B",11,0),("C",4,1)],
    "status_swap":[("A",7,0),("B",11,1),("C",4,0)],
    "approved_value":[("A",7,1),("B",11,0),("C",6,1)],
}
oracle={"base":(["A","C"],11),"status_swap":(["B"],11),"approved_value":(["A","C"],13)}
node="""const d=JSON.parse(require('node:fs').readFileSync(0,'utf8')).filter(r=>r[2]===1);
console.log(JSON.stringify([d.map(r=>r[0]),d.reduce((n,r)=>n+r[1],0)]));"""
awk='$3==1 {ids=(ids?ids "," : "") $1; n+=$2} END{print ids;print n+0}'
for id,rows in fixtures.items():
    src=json.dumps(rows,separators=(',',':')).encode()
    values=[r for r in rows if r[2]==1]
    outputs={"Python":([r[0] for r in values],sum(r[1] for r in values))}
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE t(id,value,approved)")
        db.executemany("INSERT INTO t VALUES(?,?,?)",rows)
        got=db.execute("SELECT id,SUM(value) OVER () FROM t WHERE approved=1 ORDER BY id").fetchall()
        outputs["SQLite"]=([r[0] for r in got],got[0][1])
    if shutil.which("node"):
        q,v=json.loads(subprocess.run(["node","-e",node],input=src,capture_output=True,check=True,timeout=4).stdout)
        outputs["JavaScript"]=(q,v)
    if shutil.which("sh") and shutil.which("awk"):
        data='\n'.join(' '.join(map(str,r)) for r in rows)+'\n'
        q,v=subprocess.run(["sh","-c",'awk "$1"',"_",awk],input=data,text=True,capture_output=True,check=True,timeout=4).stdout.splitlines()
        outputs["POSIX sh + AWK"]=(q.split(","),int(v))
    for name,x in outputs.items():
        status="PASS" if x==oracle[id] else "FAIL"
        print(json.dumps({"input_sha256":hashlib.sha256(src).hexdigest(),"fixture":id,"processor":name,"status":status,"rows":x[0],"reported_total":x[1]},ensure_ascii=False))
        if status!="PASS": sys.exit(1)
    for name in ["JavaScript","POSIX sh + AWK"]:
        if name not in outputs: print(json.dumps({"fixture":id,"processor":name,"status":"NOT_TESTED"}))
