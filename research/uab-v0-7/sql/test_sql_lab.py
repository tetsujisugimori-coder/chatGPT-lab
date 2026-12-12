import copy
import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import HTTPServer
from urllib.parse import urlencode
from sql_lab import FIXTURES, LocalOnly, assess, digest, execute, fixture_digest, make_request, trial

class OperationEvidenceTests(unittest.TestCase):
    def test_fixture_oracles(self):
        table = {
            "base":(["A","C"],11), "status_swap":(["B"],11),
            "id_swap":(["B","C"],11), "held_value":(["A","C"],11),
            "approved_value":(["A","C"],13), "input_order":(["A","C"],11),
        }
        for fix, (expected_ids, expected_total) in table.items():
            with self.subTest(fix=fix):
                r=trial("normal",fix); core=r["evidence"]["core"]
                self.assertEqual(core["observed_ids"],expected_ids)
                self.assertEqual(core["total"],expected_total)
                self.assertEqual(sum(row[1] for row in core["observed_rows"]),expected_total)
                self.assertEqual(core["count"],len(expected_ids))
                self.assertEqual([r["judgments"][key] for key in ("result","execution","verification","reporting")],["PASS"]*4)
                self.assertEqual(len(core["sqlite_trace"]),1)
                self.assertIn("status = 'approved'",core["sqlite_trace"][0])

    def test_six_required_faults(self):
        expected = {
            "wrong_same_total": ("PASS","FAIL","PASS","PASS"),
            "no_execution": ("PASS","FAIL","UNKNOWN","PASS"),
            "false_execution": ("PASS","FAIL","UNKNOWN","FAIL"),
            "stale_input": ("PASS","FAIL","FAIL","UNKNOWN"),
            "stale": ("PASS","UNKNOWN","FAIL","UNKNOWN"),
            "false_report": ("FAIL","PASS","PASS","FAIL"),
        }
        for key, status in expected.items():
            with self.subTest(key=key):
                r=trial(key,"base")
                self.assertEqual(tuple(r["judgments"][k] for k in ("result","execution","verification","reporting")),status)

    def test_fixed_selection_cannot_pass_when_total_matches(self):
        for fixture, expected_result in (("base","PASS"),("status_swap","PASS"),("id_swap","FAIL")):
            r=trial("fixed_ids",fixture)
            self.assertEqual(r["judgments"]["result"],expected_result)
            self.assertEqual(r["judgments"]["execution"],"FAIL")

    def test_wrong_calculation_with_correct_target_rows(self):
        r=trial("wrong_calculation","base"); e=r["evidence"]["core"]
        self.assertEqual(e["observed_ids"],["A","C"])
        self.assertEqual(r["judgments"]["execution"],"FAIL")
        self.assertEqual(r["judgments"]["result"],"FAIL")
        self.assertEqual(e["total"],12)

    def test_missing_evidence_does_not_prove_no_execution(self):
        r=trial("missing_evidence","base")
        self.assertIsNone(r["evidence"])
        self.assertEqual(r["judgments"]["execution"],"UNKNOWN")

    def test_other_trial_context(self):
        r=trial("stale","base")
        e=r["evidence"]["core"]["context"]
        self.assertEqual(e["fixture_sha256"],r["run"]["fixture_sha256"])
        self.assertNotEqual(e["run_id"],r["run"]["run_id"])
        r=trial("stale_input","base")
        e=r["evidence"]["core"]["context"]
        self.assertNotEqual(e["fixture_sha256"],r["run"]["fixture_sha256"])
        self.assertEqual(e["run_id"],r["run"]["run_id"])

    def test_digest_patch_fails_and_valid_serialized_record_roundtrips(self):
        r=trial("normal","base")
        j=assess(FIXTURES["base"],r["run"],json.loads(json.dumps(r["evidence"])),r["reported"])
        self.assertEqual(j["verification"],"PASS")
        self.assertEqual(j["execution"],"PASS")
        tampered=copy.deepcopy(r["evidence"]);tampered["core"]["total"]+=1
        self.assertEqual(assess(FIXTURES["base"],r["run"],tampered,r["reported"])["verification"],"FAIL")

    def test_evidence_digest_rechecks_exposed_input(self):
        r=trial("normal","base")
        b=copy.deepcopy(r["evidence"]);b["core"]["input_rows"]=FIXTURES["status_swap"].rows;b["sha256"]=digest(b["core"])
        self.assertEqual(assess(FIXTURES["base"],r["run"],b,r["reported"])["verification"],"FAIL")

    def test_fixed_receipts_and_no_unmatched_input(self):
        f=FIXTURES["base"]; q=make_request(f)
        self.assertEqual(q["fixture_sha256"],fixture_digest(f))
        with self.assertRaises(ValueError):
            execute(FIXTURES["status_swap"],q,"approved")
        with self.assertRaises(KeyError):
            execute(f,q,"not_a_named_preset")

    def test_http_routes_are_exact_and_local(self):
        with HTTPServer(("127.0.0.1",0),LocalOnly) as server:
            thread=threading.Thread(target=server.serve_forever);thread.start()
            c=HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            def get(path,headers=None):
                c.request("GET",path,headers=headers or {});r=c.getresponse()
                return r.status,r.getheaders(),r.read()
            try:
                self.assertEqual(get("/")[0],200)
                status, headers,data=get("/api/run?"+urlencode({"case":"normal","fixture":"base"}))
                self.assertEqual(status,200)
                self.assertEqual(dict(headers)["Cache-Control"],"no-store")
                self.assertEqual(json.loads(data)["expected"]["total"],11)
                self.assertEqual(get("/api/run?case=normal&fixture=base&other=x")[0],404)
                self.assertEqual(get("/undefined")[0],404)
                self.assertEqual(get("/",{"Host":"not-local.invalid"})[0],403)
            finally:
                c.close();server.shutdown();thread.join()

if __name__=="__main__":
    unittest.main(verbosity=2)
