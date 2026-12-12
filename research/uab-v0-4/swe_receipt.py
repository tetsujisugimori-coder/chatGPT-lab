"""Verify the linked historical SWE-bench leaderboard snapshot; no execution/tasks/logging URLs."""
from pathlib import Path
import hashlib,json,sys
PIN="83cd949a9582f4dd68b0a07148cd86ff0eae6a05b0f2d2298a8f3717baf89d2d"
REV="193160a463a435d05cf44a1fa9dc5eac832113c3"
URL=f"https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/{REV}/data/leaderboards.json"
LICENSE="https://github.com/SWE-bench/swe-bench.github.io/blob/"+REV+"/LICENSE"
def status(path):
    with Path(path).open('rb') as f: raw=f.read(4091443)
    if len(raw)!=4091442 or hashlib.sha256(raw).hexdigest()!=PIN: raise ValueError("official pinned snapshot bytes do not match")
    data=json.loads(raw)['leaderboards']
    counts={row['name']:len(row['results']) for row in data}
    if len(counts)!=len(data):raise ValueError("duplicate board")
    return dict(kind="PUBLIC_FIXED_FILE_REPLAY",source=URL,license="CC BY-NC 4.0",license_url=LICENSE,revision=REV,bytes=len(raw),sha256=PIN,counts=counts,not_live=True,measure="Counts of published leaderboard entries, not evaluation scores or rank changes.",rank_combined=False)
if __name__=='__main__':print(json.dumps(status(sys.argv[1]),ensure_ascii=False,indent=2))
