import unittest
from copy import deepcopy
from pair import *
def make(attempt=1,raw=b"OK \n"):
 t='fixed'; q='猫\r\n'.encode(); h='a'*64
 return {'schema':API,'trial':t,'attempt':attempt,'retry_of':1 if attempt>1 else None,'scope':'OWNER_PRIVATE','kind':'SYNTHETIC','prompt_version':'1','rubric_sha256':h,'aep':'fixture','run_status':'PASS','recorded_at':'2026-12-11T23:30:00Z','captures':{k:capture(t,attempt,k,s,b) for k,s,b in [('requested_input','LOCAL_SYNTHETIC',q),('submitted_visible','LOCAL_SYNTHETIC',q),('captured_output','LOCAL_SYNTHETIC',raw),('internal_context','NOT_EXPOSED',None)]},'evaluation':{'trial':t,'attempt':attempt,'answer_sha256':sha(raw),'rubric_sha256':h,'status':'PASS'}}
class Test(unittest.TestCase):
 def setUp(self):self.c=connect(':memory:');self.addCleanup(self.c.close);self.row=make()
 def test_roundtrip(self):self.assertEqual(insert(self.c,self.row),'ADDED');self.assertEqual(read(self.c,'fixed',1),self.row)
 def test_replay(self):insert(self.c,self.row);self.assertEqual(insert(self.c,self.row),'UNCHANGED')
 def test_no_overwrite(self):
  insert(self.c,self.row);self.assertRaises(ValueError,insert,self.c,make(raw=b'changed'))
 def test_retry(self):
  self.assertRaises(ValueError,insert,self.c,make(2));insert(self.c,self.row);self.assertEqual(insert(self.c,make(2)),'ADDED');self.assertEqual(read(self.c,'fixed',1),self.row)
 def test_retry_protocol_drift(self):
  insert(self.c,self.row);x=make(2);x['aep']='different';self.assertRaises(ValueError,insert,self.c,x)
 def test_bad_timestamp(self):
  self.row['recorded_at']='not-a-time';self.assertRaises(ValueError,validate,self.row)
 def test_b64_edit(self):
  self.row['captures']['captured_output']['b64']='T0sK';self.assertRaises(ValueError,validate,self.row)
 def test_wrong_reply_attempt(self):
  self.row['captures']['captured_output']['attempt']=2;self.assertRaises(ValueError,validate,self.row)
 def test_wrong_prompt_attempt_bool(self):
  self.row['captures']['submitted_visible']['attempt']=True;self.assertRaises(ValueError,validate,self.row)
 def test_wrong_score(self):
  self.row['evaluation']['answer_sha256']='0'*64;self.assertRaises(ValueError,validate,self.row)
 def test_wrong_rubric(self):
  self.row['evaluation']['rubric_sha256']='0'*64;self.assertRaises(ValueError,validate,self.row)
 def test_conflicting_status(self):
  self.row['run_status']='FAIL';self.assertRaises(ValueError,validate,self.row)
 def test_missing_vs_empty(self):
  b=make(raw=b'');self.assertEqual(validated_bytes(b['captures']['captured_output'],'fixed',1,'captured_output'),b'')
  b['captures']['captured_output']=capture('fixed',1,'captured_output','NOT_EXPOSED',None)
  self.assertRaises(ValueError,validate,b)
  b['run_status']='UNKNOWN';b['evaluation']=None;self.assertEqual(validate(b),b)
 def test_duplicate_none(self):self.assertRaises(ValueError,capture,'fixed',1,'captured_output','NOT_EXPOSED',b'')
 def test_invalid_utf8(self):self.assertRaises(UnicodeError,capture,'fixed',1,'captured_output','LOCAL_SYNTHETIC',b'\xff')
 def test_no_internal_export(self):self.assertRaises(ValueError,capture,'fixed',1,'internal_context','LOCAL_SYNTHETIC',b'opaque')
 def test_public_allowlist(self):
  self.row['interpretation']='PRIVATE'; self.row['aep']='PRIVATE';self.row['prompt_version']='PRIVATE'
  s=canon(public_receipt(self.row));self.assertNotIn(b'PRIVATE',s);self.assertNotIn(b'sha',s);self.assertNotIn(b'fixed',s)
 def test_series_relabel(self):
  self.row['kind']='OWN_AI_RESPONSE';self.assertRaises(ValueError,validate,self.row)
 def test_read_tampered(self):
  insert(self.c,self.row);self.c.execute("UPDATE attempts SET blob=x'4142'");self.assertRaises(ValueError,read,self.c,'fixed',1)
 def test_input_transform(self):
  self.row['captures']['submitted_visible']=capture('fixed',1,'submitted_visible','LOCAL_SYNTHETIC','猫\n'.encode());self.assertRaises(ValueError,validate,self.row)
if __name__=='__main__': unittest.main(verbosity=2)
