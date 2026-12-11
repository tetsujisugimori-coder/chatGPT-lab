from core import *
definitions={}
for k,fields in KINDS.items():
 props={x:{} for x in fields}
 props.update(schema={'const':V},kind={'const':k},id={'type':'string','pattern':'^[A-Za-z0-9_.:-]{1,128}$'})
 for f in fields:
  if f.endswith('_at'): props[f]={'type':'string','format':'date-time','pattern':'Z$'}
 if 'status' in fields:props['status']={'enum':STATUSES}
 if 'series' in fields:props['series']={'enum':list(SERIES[:3] if k=='public' else SERIES)}
 if k=='public':props.update(value={'type':'number'},trials={'type':['integer','null'],'minimum':1},direction={'enum':['higher','lower']})
 if k=='aep':props['layers']={'type':'object','required':list(LAYERS),'additionalProperties':False,'properties':{l:{'type':'object','required':['value','status','basis'],'properties':{'value':{},'status':{'enum':['PASS','UNKNOWN','NOT_APPLICABLE','NOT_TESTED']},'basis':{'type':'string'}}} for l in LAYERS}}
 if k=='observation':
  for f in ('direct','interpretation','hypotheses','unknown','next_tests','sharing'):props[f]={'type':'array','items':{'type':'string'}}
 if k=='evidence':props.update(sha256={'type':'string','pattern':'^[0-9a-f]{64}$'},size={'type':'integer','minimum':0})
 definitions[k]={'type':'object','required':['schema','kind','id',*fields],'properties':props}
Path('uab.schema.json').write_text(json.dumps({'$schema':'https://json-schema.org/draft/2020-12/schema','title':'UAB v0.1 record','oneOf':[{'$ref':'#/$defs/'+k} for k in definitions],'$defs':definitions},indent=2)+'\n')
