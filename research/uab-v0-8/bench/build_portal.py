"""Explicit offline build. No writes unless called with a private raw-source directory."""
import datetime, json, sys
from pathlib import Path
import collect as c

def build(root,output):
    rows=[]; provenance=[]
    for name,parser,display,prev,url,license_url,publisher,publication in [
    ('swe-fixed.json', c.parse,c.portal,c.SWE_PREVIOUS,c.SOURCE,c.LIC,'SWE-bench','2026-09-01T02:53:40Z (source commit time; individual submission dates retained)'),
    ('arena-official.json',c.arena_parse,c.arena_portal,c.ARENA_PREVIOUS,c.ARENA_URL,c.ARENA_CARD,'Arena / lmarena-ai','2026-11-22 (dataset publication date field)')]:
        path = root/name
        # Fixed times are recorded at acquisition; never infer them from a transferred file's mtime.
        ts={'swe-fixed.json':'2026-12-12T09:20:24Z','arena-official.json':'2026-12-12T09:19:19Z'}[name]
        raw=path.read_bytes()
        if c.digest(raw)!=prev:
            raise ValueError("raw inputs do not match fixed acquisition hashes")
        norm=parser(raw); rows += display(norm,ts)
        meta=c.ingest(raw,root/'benchmark-history',ts,prev,parser)
        if meta["status"]!="OK":
            raise ValueError("local history cannot be verified")
        meta.pop("stored", None)  # build determinism, not part of historical acquisition
        meta.update(source=url,publication=publication,attribution=publisher,licence=license_url,
          acquired_via="GitHub Git at pinned commit; bytes cmp identical to a separate HTTP GET via the same host" if publisher=="SWE-bench" else "HTTP 200 direct unauthenticated, only three rows",
          rights="CC BY-NC 4.0" if publisher=="SWE-bench" else "CC BY 4.0")
        provenance.append(meta)
    for name,obj in [('portal.json',rows),('provenance.json',provenance)]:
        (output/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(provenance,ensure_ascii=False,indent=2))

if __name__=="__main__":build(Path(sys.argv[1]),Path(sys.argv[2]))
