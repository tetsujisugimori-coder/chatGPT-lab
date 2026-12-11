import unittest,tempfile
from copy import deepcopy
from core import *
class Test(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.file=Path(self.temp.name)/'in.json'
  self.c=db(':memory:'); self.addCleanup(self.c.close)
  self.row=json.loads(Path('public.json').read_bytes())[0]
  self.row.update(version='v1',effort='high',trials=2,evaluation_date='2025-08-01')
 def ingest(self,rows):
  self.file.write_bytes(canon(rows))
  return ingest(self.c,ManualJSON(),self.file,'fixture')
 def test_same(self):self.assertEqual(compare(self.row,self.row)[0],'比較可能')
 def test_harness(self):self.assertEqual(compare(self.row,dict(self.row,tools='different'))[0],'比較不能')
 def test_unit(self):self.assertEqual(compare(self.row,dict(self.row,unit='points'))[0],'比較不能')
 def test_edition(self):self.assertEqual(compare(self.row,dict(self.row,version='v2'))[0],'比較不能')
 def test_date(self):self.assertEqual(compare(self.row,dict(self.row,evaluation_date='2025-08-02'))[0],'条件付き比較可能')
 def test_whitespace(self):
  x=dict(self.row,effort='  UNKNOWN ')
  self.assertEqual(compare(x,x)[0],'情報不足')
 def test_independent(self):self.assertEqual(compare(self.row,dict(self.row,series='INDEPENDENT',evaluator='third party'))[0],'条件付き比較可能')
 def test_no_series_smuggling(self):
  with self.assertRaises(ValueError):validate(dict(self.row,series='SYNTHETIC'))
 def test_invalid_url(self):
  with self.assertRaises(ValueError):validate(dict(self.row,source_url='https://'))
 def test_no_fabricated_date(self):
  with self.assertRaises(ValueError):validate(dict(self.row,evaluation_date='nonsense'))
 def test_bad_percent(self):
  with self.assertRaises(ValueError):validate(dict(self.row,value=101))
 def test_bad_bool(self):
  with self.assertRaises(ValueError):validate(dict(self.row,value=True))
 def test_duplicate(self):self.assertRaises(ValueError,self.ingest,[self.row,self.row])
 def test_empty(self):self.assertRaises(ValueError,self.ingest,[])
 def test_retrieval_missing(self):
  self.assertRaises(FileNotFoundError,ingest,self.c,ManualJSON(),self.file,'fixture')
  self.assertEqual(self.c.execute('SELECT status FROM fetches').fetchone(),('FAIL',))
 def test_revision_history(self):
  x=dict(self.row,observed_at='2026-12-11T00:00:00Z')
  self.assertEqual(self.ingest([x]),['new'])
  self.assertEqual(self.ingest([x]),['unchanged'])
  sha=self.c.execute('SELECT semantic FROM rows').fetchone()[0]
  y=dict(x,value=60,observed_at='2026-12-11T00:00:00.001Z',corrects_sha256=sha)
  self.assertEqual(self.ingest([y]),['updated'])
  self.assertEqual(self.c.execute('SELECT count(*) FROM rows').fetchone(),(2,))
  self.assertRaises(ValueError,self.ingest,[x])
 def test_kind_change(self):
  self.ingest([self.row])
  sha=self.c.execute('SELECT semantic FROM rows').fetchone()[0]
  a=json.loads(Path('aep.json').read_bytes())[0]
  self.assertRaises(ValueError,self.ingest,[dict(a,id=self.row['id'],corrects_sha256=sha)])
 def test_observation(self):
  x=dict(schema=V,kind='observation',id='note',mode='EXPLORATORY',source_kind='TEXT_REFERENCE',observed_at=stamp(),direct=['not witnessed'],interpretation=[],hypotheses=[],unknown=[],next_tests=[],sharing=[],redaction='UNREVIEWED')
  self.assertRaises(ValueError,validate,x)
 def test_smoke(self):
  self.assertEqual(smoke(self.c,'synthetic-json-v1',1)['series'],'SYNTHETIC')
  self.assertRaises(sqlite3.IntegrityError,smoke,self.c,'synthetic-json-v1',1)
  self.assertRaises(ValueError,smoke,self.c,'API',1)
if __name__=='__main__':unittest.main(verbosity=2)
