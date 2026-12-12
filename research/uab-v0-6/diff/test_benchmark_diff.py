import json,unittest
from benchmark_diff import compare, Invalid

def doc(rev="a",date="2026-12-12T00:00:00Z"):
    return {"schema":"uab.benchmark-snapshot/1","frame":{"source":"exam","benchmark":"demo","benchmark_version":"v1","dataset":"test","scope":"whole","metric":"accuracy","unit":"percent","direction":"higher","protocol":"p1","evidence_kind":"SYNTHETIC"},"revision":rev,"observed_at":date,"coverage":"AUTHORITATIVE_FULL","source_url":"https://example.org/"+rev,"rows":[{"subject":"a","execution":"mode-x","value":10}]}

def raw(value): return json.dumps(value,ensure_ascii=False).encode()
class Diff(unittest.TestCase):
    def setUp(self):
        self.a=doc()
        self.b=doc("b","2026-12-12T00:01:00Z")
    def diff(self): return compare(raw(self.a),raw(self.b))
    def kind(self): return self.diff()["changes"][0]["kind"]
    def test_value(self):
        self.b["rows"][0]["value"]=12
        self.assertEqual(self.kind(),"VALUE_CHANGED")
        self.assertFalse(self.diff()["ranking_generated"])
    def test_remove(self):
        self.b["rows"]=[]
        self.assertEqual(self.kind(),"REMOVED")
    def test_partial_not_delete(self):
        self.b.update(rows=[],coverage="PARTIAL")
        self.assertEqual(self.kind(),"NOT_OBSERVED")
    def test_partial_baseline(self):
        self.a.update(rows=[],coverage="PARTIAL")
        self.assertEqual(self.kind(),"NEWLY_OBSERVED")
    def test_add(self):
        self.a["rows"]=[]
        self.assertEqual(self.kind(),"ADDED")
    def test_missing(self):
        self.b["rows"][0]["value"]=None
        self.assertEqual(self.kind(),"MISSING_VALUE")
    def test_missing_is_not_zero(self):
        self.a["rows"][0]["value"]=None
        self.b["rows"][0]["value"]=0
        self.assertEqual(self.kind(),"VALUE_NOW_AVAILABLE")
    def test_identical(self):
        self.assertTrue(self.diff()["unchanged"])
        self.assertEqual(self.diff()["visibility"],"SYNTHETIC_ONLY")
    def test_mixed_evidence(self):
        self.b["frame"]["evidence_kind"]="OFFICIAL"
        self.assertEqual(self.diff()["status"],"INCOMPARABLE")
    def test_cross_metrics(self):
        self.b["frame"]["unit"]="fraction"
        self.assertEqual(self.diff()["different_fields"],["unit"])
    def test_unknown_protocol(self):
        self.a["frame"]["protocol"]=self.b["frame"]["protocol"]="UNKNOWN"
        self.assertEqual(self.diff()["status"],"UNKNOWN")
    def test_revision_drift(self):
        self.b["revision"]="a"
        self.b["rows"][0]["value"]=12
        self.assertEqual(self.diff()["status"],"HOLD")
    def test_wrong_order(self):
        self.b["observed_at"]="2025-12-12T00:00:00Z"
        self.assertEqual(self.diff()["status"],"HOLD")
    def test_duplicate_row(self):
        self.a["rows"]*=2
        with self.assertRaises(Invalid): self.diff()
    def test_duplicate_field(self):
        broken=raw(self.a).replace(b'"value": 10',b'"value": 11, "value": 10')
        with self.assertRaises(Invalid): compare(broken,raw(self.b))
    def test_nan(self):
        self.a["rows"][0]["value"]=float("nan")
        with self.assertRaises(Invalid): self.diff()
    def test_bool(self):
        self.b["rows"][0]["value"]=True
        with self.assertRaises(Invalid): self.diff()
    def test_unpinned(self):
        self.b["revision"]="HEAD"
        with self.assertRaises(Invalid): self.diff()
    def test_exact_decimal(self):
        a=raw(self.a).replace(b'"value": 10',b'"value": 10.000000000000000001')
        b=raw(self.b).replace(b'"value": 10',b'"value": 10.000000000000000002')
        change=compare(a,b)["changes"][0]
        self.assertEqual(change["before_value"],"10.000000000000000001")
        self.assertEqual(change["after_value"],"10.000000000000000002")
    def test_receipt(self):
        import hashlib
        self.assertEqual(self.diff()["before"]["raw_sha256"],hashlib.sha256(raw(self.a)).hexdigest())
    def test_model_modes_distinct(self):
        self.b["rows"][0]["execution"]="mode-y"
        self.assertEqual([r["kind"] for r in self.diff()["changes"]],["REMOVED","ADDED"])
if __name__=="__main__": unittest.main()
