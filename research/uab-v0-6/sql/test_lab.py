import json
import threading
import unittest
import urllib.request
import urllib.error
from lab import DATA, StudyError, _connect, make_server, run_compare, run_python, run_sql


class Engine(unittest.TestCase):
    def test_selection_changes_while_total_same(self):
        ac=run_compare(["C","A"])
        b=run_compare(["B"])
        self.assertEqual([r["id"] for r in ac["sqlite"]["selected_rows"]],["A","C"])
        self.assertEqual([r["id"] for r in b["sqlite"]["selected_rows"]],["B"])
        self.assertEqual(ac["sqlite"]["total"],b["sqlite"]["total"])
        self.assertEqual(ac["sqlite"]["total"],11)
        self.assertTrue(all(x["row_sets_equal"] and x["totals_equal"] for x in [ac,b]))

    def test_real_sql_handles_detail_and_aggregate(self):
        self.assertEqual(run_sql("SELECT id,value FROM items ORDER BY id")["rows"],[("A",7),("B",11),("C",4)])
        self.assertEqual(run_sql("SELECT SUM(value) AS total FROM items WHERE id IN ('A','C')")["rows"],[(11,)])
        self.assertEqual(run_sql("SELECT COUNT(*) FROM items")["rows"],[(3,)])

    def test_empty_result_and_null_distinct(self):
        self.assertEqual(run_sql("SELECT value FROM items WHERE id='D'")["rows"],[])
        self.assertEqual(run_sql("SELECT SUM(value) FROM items WHERE id='D'")["rows"],[(None,)])

    def test_plan_not_reported_as_selected_rows(self):
        out=run_sql("SELECT SUM(value) FROM items WHERE id='B'")
        self.assertTrue(out["plan"])
        self.assertIn("strategy",out["plan_scope"])
        self.assertNotIn("selected_rows",out)

    def test_statement_contract(self):
        for sql in ("UPDATE items SET value=0","SELECT 1; SELECT 2","SELECT not_a_column FROM items","", "SELECT 'x" + "x"*4096 + "'","SELECT 1e999","SELECT X'01'"):
            with self.subTest(sql=sql[:60]), self.assertRaises(StudyError):
                run_sql(sql)
        self.assertEqual(run_sql("SELECT 'a;b';")["rows"],[("a;b",)])

    def test_authorizer_and_no_persistent_database(self):
        for sql in ("SELECT name FROM sqlite_master","SELECT 1 FROM missing_table","SELECT random()"):
            with self.subTest(sql=sql), self.assertRaises(StudyError):
                run_sql(sql)
        self.assertEqual(run_sql("SELECT SUM(value) FROM items")["rows"],[(22,)])

    def test_python_never_evaluates_and_catches_bad_ids(self):
        for ids in ([],["A","A"],["Z"],[1],None,{"A":7}):
            with self.subTest(ids=ids), self.assertRaises(StudyError):
                run_python(ids)

    def test_result_limit(self):
        sql="SELECT a.id,b.id,c.id,d.id FROM items a,items b,items c,items d"
        result=run_sql(sql)
        self.assertEqual(result["row_count"],30)
        self.assertTrue(result["truncated"])

    def test_progress_limit(self):
        from lab import _bounded
        db=_connect()
        try:
            _bounded(db,seconds=0)
            with self.assertRaisesRegex(Exception,"interrupted"):
                db.execute("SELECT COUNT(*) FROM items a,items b,items c,items d,items e,items f").fetchone()
        finally:
            db.close()


class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server(0)
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def post(self,route,body,**extra):
        r=urllib.request.Request(self.url+route,data=body,headers={"Content-Type":"application/json",**extra})
        return urllib.request.urlopen(r,timeout=4)

    def test_engine_over_http(self):
        with self.post("/api/sql",b'{"sql":"SELECT SUM(value) FROM items"}',Origin=self.url) as r:
            self.assertEqual(json.load(r)["rows"],[[22]])
            self.assertIsNone(r.headers.get("Access-Control-Allow-Origin"))

    def test_meta_and_backing_ui(self):
        with urllib.request.urlopen(self.url,timeout=4) as r:
            self.assertIn("connect-src 'self'",r.headers.get("Content-Security-Policy",""))
            self.assertIn("同じ11".encode(),r.read())
        with urllib.request.urlopen(self.url+"/api/meta",timeout=4) as r:
            self.assertEqual(json.load(r)["dataset"],[list(i) for i in DATA])

    def test_payload_shape_and_required_origin(self):
        for body, origin, status in [(b'{"sql":"SELECT 7","sql":"SELECT 4"}',self.url,400),
                     (b'{"unknown":true}',self.url,400),
                     (b'{"sql":"SELECT 7"}',"http://example.test",403)]:
            with self.subTest(body=body,origin=origin):
                with self.assertRaises(urllib.error.HTTPError) as failure:
                    self.post("/api/sql",body,Origin=origin)
                self.assertEqual(failure.exception.code,status)

    def test_non_whitelisted_routes_not_served(self):
        with self.assertRaises(urllib.error.HTTPError) as failure:
            urllib.request.urlopen(self.url+"/lab.py",timeout=4)
        self.assertEqual(failure.exception.code,404)


if __name__=="__main__":
    unittest.main(verbosity=2)
