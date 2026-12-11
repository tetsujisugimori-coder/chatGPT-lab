import json
from pathlib import Path
load=lambda name: json.loads(Path(name).read_text())
data={'scores':load('public.json'),'aep':load('aep.json'),'registry':load('registry.json')}
Path('UAB-比較研究室.html').write_text(Path('template.html').read_text().replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')))
