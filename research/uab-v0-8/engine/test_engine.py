"""Author tests, temporary synthetic files only; separate review expected."""
import datetime
import json
import platform
import sqlite3
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine import verify, read, AXES

ENGINE=Path(__file__).with_name("engine.py")
EXPECT={
    "valid":("PASS","PASS","PASS","PASS","PASS","PARTIAL","PASS"),
    "wrong_execution":("PASS","FAIL","FAIL","PASS","PASS","PARTIAL","PASS"),
    "borrowed":("PASS","UNKNOWN","UNKNOWN","PASS","FAIL","PARTIAL","UNKNOWN"),
    "changed_input":("UNKNOWN","UNKNOWN","UNKNOWN","PASS","FAIL","PARTIAL","UNKNOWN"),
    "stale":("PASS","UNKNOWN","UNKNOWN","PASS","FAIL","PARTIAL","UNKNOWN"),
    "missing":("UNKNOWN","UNKNOWN","UNKNOWN","UNKNOWN","UNKNOWN","BLOCKED","UNKNOWN"),
    "manifest":("PASS","UNKNOWN","UNKNOWN","FAIL","PASS","PARTIAL","UNKNOWN"),
    "incomplete":("PASS","UNKNOWN","UNKNOWN","PARTIAL","UNKNOWN","PARTIAL","UNKNOWN"),
    "compound":("PASS","UNKNOWN","UNKNOWN","FAIL","FAIL","PARTIAL","UNKNOWN"),
}
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name)
        subprocess.run([sys.executable,str(ENGINE),"run",str(cls.root/"cases")],check=True)
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def paths(self,case):
        base=self.root/"cases"/case
        return base/"input",base/"execution"
    def test_all_axis_profiles(self):
        for case,expected in EXPECT.items():
            with self.subTest(case=case):
                out=verify(*self.paths(case),True,True)
                self.assertEqual(tuple(out[k]["state"] for k in AXES),expected)
    def test_subprocess_user_entry(self):
        p=self.paths("valid")
        out=subprocess.check_output([sys.executable,str(ENGINE),"verify",*map(str,p),"--separate-route","--replay"])
        self.assertEqual(json.loads(out)["execution"]["state"],"PASS")
    def test_hash_not_completeness(self):
        r=verify(*self.paths("incomplete"),True,True)["integrity"]
        self.assertEqual(r["state"],"PARTIAL")
        self.assertIs(r["manifest_hash_matched"],True)
    def test_route_default(self):
        self.assertEqual(verify(*self.paths("valid"))["independence"]["state"],"UNKNOWN")
    def test_no_replay_default(self):
        self.assertEqual(verify(*self.paths("valid"))["reproducibility"]["state"],"NOT_TESTED")
    def test_real_sqlite_single_query_return_shape(self):
        a,b=[read(self.paths(k)[1]/"execution.json")[0] for k in ("valid","wrong_execution")]
        self.assertEqual((a["rows"],b["rows"]),([["A",7,2,11],["C",4,2,11]],[["B",11,1,11]]))
        for x in (a,b):
            self.assertEqual(x["trace"],[x["statement"]])
            self.assertTrue(x["plan_separate"])
    def test_stale_matches_numeric_answer_and_trial_but_not_version(self):
        i,e=self.paths("stale")
        a,b=read(i/"trial.json")[0],read(e/"execution.json")[0]
        self.assertEqual(a["trial_id"],b["trial_id"])
        self.assertEqual(b["answer"],11)
        self.assertNotEqual(a["dataset_version"],b["dataset_version"])

if __name__=="__main__":
    print(datetime.datetime.now(datetime.timezone.utc).isoformat(),platform.platform(),sys.version.split()[0],sqlite3.sqlite_version,flush=True)
    unittest.main(verbosity=2)
