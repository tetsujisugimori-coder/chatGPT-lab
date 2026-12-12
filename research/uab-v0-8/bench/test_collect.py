import copy, json, tempfile, unittest
from pathlib import Path
import collect as c

def b(v):return json.dumps(v).encode()
def source():
    return {"leaderboards":[{"name":n,"results":[{"folder":"id1","date":"2025-01-01",
        "checked":True,"resolved":5,"name":"a","agent":"x"}]} for n in sorted(c.SPLITS)]}
def arena():
    return {"partial":False,"rows":[{"row_idx":i,"truncated_cells":[],
      "row":{"model_name":f"M{i}","category":"overall","rating":1100,"rating_lower":1090,
             "rating_upper":1110,"vote_count":10,"organization":"X","leaderboard_publish_date":"2026-01-01"}}
      for i in range(3)]}

class Tests(unittest.TestCase):
    def test_distinct_variants(self):
        self.assertEqual(len(c.parse(b(source()))),5)
    def test_exact_duplicates(self):
        x=source(); x["leaderboards"][0]["results"] *= 2
        self.assertEqual(sum(map(len,c.parse(b(x)).values())),5)
    def test_conflicting_duplicate(self):
        x=source(); t=copy.deepcopy(x["leaderboards"][0]["results"][0]);t["resolved"]=11
        x["leaderboards"][0]["results"].append(t)
        with self.assertRaises(ValueError):c.parse(b(x))
    def test_types(self):
        for v in (False,-1,101,float("nan")):
            x=source(); x["leaderboards"][0]["results"][0]["resolved"]=v
            with self.subTest(v=v), self.assertRaises(ValueError):c.parse(b(x))
    def test_missing_variant(self):
        x=source(); x["leaderboards"].pop()
        with self.assertRaises(ValueError):c.parse(b(x))
    def test_missing_check_not_fail(self):
        x=source(); del x["leaderboards"][0]["results"][0]["checked"]
        self.assertIsNone(next(iter(c.parse(b(x)).values()))["id1"]["checked"])
    def test_replay_history(self):
        raw=b(source())
        with tempfile.TemporaryDirectory() as p:
            self.assertEqual(c.ingest(raw,p,"t")["stored"],"NEW")
            self.assertEqual(c.ingest(raw,p,"t")["stored"],"ALREADY_PRESENT")
            self.assertEqual(len(list(Path(p).glob('*'))),1)
    def test_fail_history_unchanged(self):
        with tempfile.TemporaryDirectory() as p:
            s=c.ingest(b(source()),p,"t"); existing=Path(p)/(s["sha256"]+".json")
            before=existing.read_bytes()
            self.assertEqual(c.ingest(b({"bad":False}),p,"t")["status"],"FAILED")
            self.assertEqual(existing.read_bytes(),before)
    def test_conflicting_history_fails(self):
        with tempfile.TemporaryDirectory() as p:
            raw=b(source())
            f=Path(p)/(c.digest(raw)+".json");f.write_text("bad")
            self.assertEqual(c.ingest(raw,p,"t")["status"],"FAILED")
            self.assertEqual(f.read_text(),"bad")
    def test_delta(self):
        a=source(); bb=copy.deepcopy(a)
        bb["leaderboards"][0]["results"][0]["resolved"]=7
        bb["leaderboards"][1]["results"].pop()
        bb["leaderboards"][2]["results"].append(dict(bb["leaderboards"][2]["results"][0],folder="id2"))
        delta=c.difference(c.parse(b(a)),c.parse(b(bb)))
        self.assertEqual({k:len(v) for k,v in delta.items()},{"added":1,"removed":1,"changed":1})
    def test_network_redirect(self):
        from unittest.mock import MagicMock
        opener=MagicMock();r=opener.return_value.__enter__.return_value;r.status=200;r.geturl.return_value="https://example.net"
        with self.assertRaises(ValueError):c.one_shot(opener=opener)
    def test_arena_sample(self):
        self.assertEqual(len(c.arena_portal(c.arena_parse(b(arena())),"t")),3)
    def test_arena_partial(self):
        for x in (dict(arena(),partial=True),dict(arena(),rows=arena()["rows"][:2])):
            with self.assertRaises(ValueError):c.arena_parse(b(x))
    def test_arena_range_and_identity(self):
        x=arena();x["rows"][1]["row"]["model_name"]="M0"
        with self.assertRaises(ValueError):c.arena_parse(b(x))
        x=arena();x["rows"][0]["row"]["rating_upper"]=1000
        with self.assertRaises(ValueError):c.arena_parse(b(x))

if __name__=="__main__":unittest.main()
