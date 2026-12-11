import json, sqlite3, unittest
from arena import *
def fixture(**patch):
    r={'model_name':'Fixture A','organization':'Fixture Org','license':'Proprietary','rating':1510,'rating_lower':1500,
        'rating_upper':1520,'variance':2.0,'vote_count':4255.0,'rank':1.0,'category':'overall',
        'leaderboard_publish_date':'2026-11-22'}
    r.update(patch)
    return {'features':[{'name':k} for k in sorted(FIELDS)],
        'rows':[{'row_idx':0,'row':r,'truncated_cells':[]}], 'num_rows_total':1,'partial':False}
def encode(v):return json.dumps(v).encode()
class Test(unittest.TestCase):
    def setUp(self):
        self.db=open_db(':memory:')
        self.addCleanup(self.db.close)
    def put(self,x):
        return collect(self.db,arm=ARM,fetcher=lambda: x if isinstance(x,bytes) else encode(x))
    def test_unarmed_no_contact(self):
        with self.assertRaisesRegex(Rejected,'MANUAL_ARM_REQUIRED'):
            collect(self.db,fetcher=lambda: self.fail('unarmed fetch called'))
        self.assertEqual(self.db.execute('SELECT count(*) FROM arena_fetch').fetchone()[0],0)
    def test_redirect_stops(self):
        with self.assertRaisesRegex(Rejected,'REDIRECT_DENIED'):
            NoRedirect().redirect_request(None,None,302,None,None,'https://example.org')
    def test_good_and_as_is(self):
        raw=encode(fixture()); x=self.put(raw)
        self.assertEqual((x['status'],x['exact_raw_sha256'],x['exact_raw_size']),('NEW',sha(raw),len(raw)))
        self.assertEqual(self.db.execute('SELECT body FROM arena_raw').fetchone()[0],raw)
        l=x['record']; self.assertEqual((l['dataset_revision'],l['evaluation_date'],l['vote_count'],l['trials']),
                                       ('UNKNOWN','UNKNOWN',4255,None))
    def test_replay(self):
        first=self.put(fixture())
        a=collect(self.db,replay=first['receipt_id'],fetcher=lambda:self.fail('replay called network'))
        self.assertEqual((a['status'],a['method']),('REPLAY_VERIFIED_NO_PROMOTION','MANUAL_REPLAY'))
        self.assertEqual(self.db.execute('SELECT count(*) FROM arena_ver').fetchone()[0],1)
    def test_replay_old_and_corrupt(self):
        old=self.put(fixture());self.put(fixture(leaderboard_publish_date='2026-11-23'))
        x=collect(self.db,replay=old['receipt_id'])
        self.assertEqual((x['status'],x['replayed_receipt_id']),('REPLAY_VERIFIED_NO_PROMOTION',old['receipt_id']))
        self.db.execute('UPDATE arena_raw SET body=? WHERE sha256=?',(encode(fixture(rating=1505)),old['exact_raw_sha256']))
        self.assertEqual(collect(self.db,replay=old['receipt_id'])['reason'],'RAW_DATABASE_CORRUPTION')
        self.assertEqual(self.db.execute('SELECT max(rev) FROM arena_ver').fetchone()[0],2)
    def test_large_integer_is_audited(self):
        x=self.put(b'{"a":'+b'9'*5000+b'}')
        self.assertEqual((x['status'],x['reason']),('FAIL','INVALID_JSON_UTF8'))
    def test_different_raw_same_semantic(self):
        f=fixture(); self.put(f)
        a=self.put(json.dumps(f,indent=2).encode())
        self.assertEqual(a['status'],'UNCHANGED_NORMALIZED')
        self.assertEqual(self.db.execute('SELECT count(*) FROM arena_raw').fetchone()[0],2)
    def test_pending_correction_and_stale(self):
        self.put(fixture())
        c=self.put(fixture(rating=1511,leaderboard_publish_date='2026-11-23'))
        self.assertEqual(c['status'],'CHANGED_REVISION')
        self.assertEqual(self.put(fixture(rating=1512))['status'],'STALE')
        self.assertEqual(self.db.execute('SELECT rev FROM arena_ver ORDER BY rev DESC').fetchall()[0][0],2)
    def test_same_day_change_retained_without_promotion(self):
        self.put(fixture())
        x=self.put(fixture(rating=1511))
        self.assertEqual(x['status'],'HELD_SAME_DAY')
        self.assertEqual(x['record']['value'],1511)
        self.assertEqual(self.db.execute('SELECT count(*) FROM arena_ver').fetchone()[0],1)
        self.assertEqual(self.db.execute('SELECT count(*) FROM arena_raw').fetchone()[0],2)
    def test_category_is_overall(self):
        self.assertEqual(self.put(fixture(category='not-overall'))['status'],'FAIL')
    def test_complete_bad_raw_has_receipt_no_promotion(self):
        b=b'{"partial":false,"partial":true}'
        x=self.put(b); self.assertEqual((x['status'],x['reason'],x['exact_raw_sha256']),('FAIL','DUPLICATE_JSON_KEY',sha(b)))
        self.assertEqual(self.db.execute('SELECT count(*) FROM arena_ver').fetchone()[0],0)
    def test_bad_byte_inputs_and_transport(self):
        for raw in (b'['+b'\xff', b'x'*(MAX_BYTES+1), b''):
            self.assertEqual(self.put(raw)['status'],'FAIL')
        def broken(): raise TimeoutError()
        self.assertEqual(collect(self.db,arm=ARM,fetcher=broken)['reason'],'TRANSPORT_FAILURE')
    def test_content_false_positive_filters(self):
        f=fixture(); f['rows'][0]['truncated_cells']=['model_name']
        g=fixture(); g['features'][0]['name']='wrong'
        h=fixture(); h['rows'][0]['row_idx']=False
        for bad in (f,g,h,fixture(vote_count=True),fixture(rating=1e80),fixture(leaderboard_publish_date='2026-02-30'),
                    fixture(rating_lower=1512),fixture(rank=0), fixture(variance=-1)):
            with self.subTest(bad=bad): self.assertEqual(self.put(bad)['status'],'FAIL')
    def test_transaction_rollback(self):
        self.db.execute("CREATE TRIGGER deny_ver BEFORE INSERT ON arena_ver BEGIN SELECT RAISE(ABORT,'fault'); END")
        with self.assertRaises(sqlite3.IntegrityError): self.put(fixture())
        for t in ['arena_raw','arena_fetch','arena_ver']:
            self.assertEqual(self.db.execute('SELECT count(*) FROM '+t).fetchone()[0],0)
if __name__=='__main__': unittest.main(verbosity=2)
