from collector3 import *
from pathlib import Path
COLLECTION=Path(__file__).parent

import unittest
from pathlib import Path

class Controls(unittest.TestCase):
    def setUp(self):
        self.s=Journal(sqlite3.connect(":memory:"))
        src=Path(COLLECTION)
        self.a=(src/"arena-0.json").read_bytes()
        self.b=(src/"arena-3.json").read_bytes()
        self.lb=(src/"livebench.csv").read_bytes()
        self.online=dict(zip(plan("arena",2,3),[self.a,self.b]))
    def once(self, read=None, **opts):
        return collect(self.s,"arena","case",transport=read or self.online.__getitem__,**opts)
    def altered(self, transform, page=1):
        urls=plan("arena",2,3); replacement=dict(self.online)
        record=decode(replacement[urls[page]])
        transform(record)
        replacement[urls[page]]=json.dumps(record).encode()
        return replacement.__getitem__
    def test_arena_real_record_replay(self):
        out=self.once()
        self.assertEqual(out["status"],"CAPTURED_NO_PROMOTION")
        self.assertEqual(len(out["rows"]),6)
        self.assertEqual(out["total_rows"],11320)
        self.assertEqual(out["sha256"],[sha(self.a),sha(self.b)])
        self.assertFalse(out["full_rank_verified"])
        self.assertIsNone(out["upstream_revision"])
    def test_livebench_real_record_replay(self):
        out=collect(self.s,"livebench","case",transport=lambda _:self.lb)
        self.assertEqual(out["status"],"CAPTURED_NO_PROMOTION")
        self.assertGreater(len(out["rows"]),1)
        self.assertEqual(out["sha256"],[sha(self.lb)])
        self.assertIsNone(out["rows"][0]["evaluation_date"])
    def test_duplicate_content(self):
        self.assertEqual(self.once()["status"],"CAPTURED_NO_PROMOTION")
        self.assertEqual(self.once()["status"],"REPLAY_VERIFIED_NO_PROMOTION")
        self.assertEqual(self.s.db.execute("select count(*) from blobs").fetchone()[0],2)
    def test_timeout_resume(self):
        it=iter([self.a])
        def fail(_):
            try: return next(it)
            except StopIteration: raise subprocess.TimeoutExpired("curl",10)
        out=self.once(fail)
        self.assertEqual(out["checkpoint_pages"],1)
        self.assertEqual(out["rows"],[])
        self.assertEqual(self.once()["received_rows"],6)
    def test_mutable_resume(self):
        self.once()
        read=self.altered(lambda x:x["rows"][0]["row"].update(rating=1201),page=0)
        self.assertIn("mutable checkpoint changed", self.once(read)["reason"])
    def test_format_change(self):
        read=self.altered(lambda x:x["features"][0]["type"].update(dtype="integer"))
        self.assertIn("schema change",self.once(read)["reason"])
    def test_arena_zero_total(self):
        read=self.altered(lambda x:x.update(rows=[],num_rows_total=0),page=0)
        self.assertIn("page length",self.once(read)["reason"])
    def test_arena_empty_tail_metadata_drift(self):
        read=self.altered(lambda x:x.update(rows=[],num_rows_total=3))
        self.assertIn("snapshots differ",self.once(read)["reason"])
    def test_arena_nested_json_duplicates(self):
        urls=plan("arena",2,3); replacement=dict(self.online)
        replacement[urls[1]]=self.b.replace(b'"rating":', b'"rating":1200,"rating":',1)
        self.assertIn("duplicate JSON key",self.once(replacement.__getitem__)["reason"])
    def test_missing_row(self):
        read=self.altered(lambda x:x["rows"].pop())
        self.assertIn("page length",self.once(read)["reason"])
    def test_duplicate_model(self):
        model=decode(self.a)["rows"][0]["row"]["model_name"]
        read=self.altered(lambda x:x["rows"][0]["row"].update(model_name=model))
        self.assertIn("duplicate model",self.once(read)["reason"])
    def test_total_cap(self):
        out=self.once(total_cap=len(self.a)+len(self.b)-1)
        self.assertIn("capacity stop",out["reason"])
        self.assertEqual(out["checkpoint_pages"],1)
    def test_page_cap(self):
        self.assertIn("capacity stop",self.once(page_cap=len(self.a)-1)["reason"])
    def test_partial(self):
        read=self.altered(lambda x:x.update(partial=True))
        self.assertIn("partial",self.once(read)["reason"])
    def test_publication_date_change(self):
        read=self.altered(lambda x:[i["row"].update(leaderboard_publish_date="2026-11-23") for i in x["rows"]])
        self.assertIn("snapshots differ",self.once(read)["reason"])
    def test_csv_fail_closed(self):
        with self.assertRaises(Rejected): livebench_csv(b"model,task\nx,102\n", ["model","task"])
        with self.assertRaises(Rejected): livebench_csv(b"model,task,task\nx,20,30\n", ["model","task","task"])
        with self.assertRaises(Rejected): livebench_csv(b"model,task\nx,40\nx,50\n", ["model","task"])
    def test_livebench_column_change(self):
        with self.assertRaisesRegex(Rejected,"fixed-release column change"):
            livebench_csv(self.lb.replace(b",typos,",b",renamed,",1))
    def test_truncation(self):
        read=self.altered(lambda x:x["rows"][0].update(truncated_cells=["rating"]))
        self.assertIn("truncation",self.once(read)["reason"])
    def test_bitflip_checkpoint(self):
        self.once()
        self.s.db.execute("update blobs set body=? where digest=?",(self.a+b" ",sha(self.a)))
        self.assertIn("digest mismatch",self.once()["reason"])
    def test_duplicate_json_keys(self):
        with self.assertRaises(Rejected): decode(b'{"rows":[],"rows":[]}')
    def test_limit(self):
        with self.assertRaises(Rejected): plan("arena",5,5)

if __name__=='__main__': unittest.main(verbosity=2)
