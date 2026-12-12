from collector import *
import copy
v='a'*40
d='2026-01-01T00:00:00+00:00'
u='https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/'+v+'/data/leaderboards.json'
data={'leaderboards':[{'name':'Verified','results':[{'folder':'key','model_display':'A','agent':'scaffold','resolved':10}]}]}
def n(data):return normalize(json.dumps(data).encode(),'SWE',u,v,d)
a=n(data); assert len(a['rows'])==1 and a['ready_for_ranking'] is False
assert difference(a,a)['raw_equal']
b=copy.deepcopy(data); b['leaderboards'][0]['results'][0]['model_display']='B'
assert difference(a,n(b))['renamed']==1
b['leaderboards'][0]['results'][0]['resolved']=None
assert difference(a,n(b))['state']=='HOLD_INCOMPLETE_SNAPSHOT'
b=copy.deepcopy(data); b['leaderboards'][0]['results']*=2
assert n(b)['warnings'][0]['kind']=='DUPLICATE_SOURCE_ID'
b=copy.deepcopy(a); b['version']='b'*40
assert difference(a,b)['state']=='VERSION_CHANGED_DO_NOT_COMPARE'
b['source']='Arena'
try:difference(a,b)
except ValueError:pass
else:raise AssertionError('mixed rankings')
try:parser(b'{"a":1,"a":2}')
except ValueError:pass
else:raise AssertionError('duplicate key')
try:normalize(b'{}','SWE',u.replace('raw.githubusercontent.com','example.com'),v,d)
except ValueError:pass
else:raise AssertionError('spoof url')
try:normalize(b'{}','SWE',u,v,'2027-01-01T00:00+00:00')
except ValueError:pass
else:raise AssertionError('future')
arena='https://datasets-server.huggingface.co/rows?dataset=lmarena-ai%2Fleaderboard-dataset&config=text&split=latest&offset=0&length=1'
apage={'rows':[{'row_idx':0,'row':{'model_name':'fixture','category':'overall','rating':100}}]}
assert normalize(json.dumps(apage).encode(),'Arena',arena,'text/latest (mutable)',d)['rows'][0]['source_id']==0
apage['rows'][0]['row_idx']=2
try:normalize(json.dumps(apage).encode(),'Arena',arena,'text/latest (mutable)',d)
except ValueError:pass
else:raise AssertionError('wrong page accepted')
print('collector synthetic checks 12/12')
