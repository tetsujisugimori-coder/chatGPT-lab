from core import *
now='2026-12-11T22:43:00Z'
def public(id,subject,series,source,url,benchmark,version,dataset,scope,effort,tools,scoring,unit,direction,value,date,trials,limit):
 return dict(zip(('id','subject','series','source','source_url','benchmark','version','dataset','scope','effort','tools','scoring','unit','direction','value','evaluation_date','trials','limits'),(id,subject,series,source,url,benchmark,version,dataset,scope,effort,tools,scoring,unit,direction,value,date,trials,limit)),schema=V,kind='public',observed_at=now,evaluator=source)
scores=[
public('openai-gpt5','GPT-5 (high)','OFFICIAL_SELF','OpenAI','https://openai.com/index/introducing-gpt-5-for-developers/','SWE-bench Verified','UNKNOWN','Verified','477 / 500','high','OpenAI custom harness','resolved','%','higher',74.9,'UNKNOWN',None,'2025-08-07公表。477件は対象数で試行回数ではない。一般順位・現行値ではない。'),
public('swebench-sonnet','Claude 4.5 Sonnet + mini-SWE-agent','BENCHMARK_OPERATOR','SWE-bench','https://www.swebench.com/verified.html','SWE-bench Verified','UNKNOWN','Verified','500','UNKNOWN','mini-SWE-agent 1.13.3','resolved','%','higher',70.60,'UNKNOWN',None,'歴史的掲載行 2025-09-29。採点環境・対象件数が異なる。汚染・設問の妥当性に既知の懸念。'),
public('metr-rct','経験者16名・AI利用可 vs 不可','INDEPENDENT','METR','https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/','Early-2025 OSS developer RCT','2025-07','246 real tasks','16 developers / 246 tasks','NOT_APPLICABLE','主にCursor + Claude 3.5/3.7 Sonnet','completion time change vs no AI','%','lower',19,'2025-02/2025-06',None,'2025-07-10公表。特定モデルの得点ではない。')
]
products={'OpenAI':['ChatGPT','GPT/API','Astra','Work','Codex','八兵衛'],'Google':['Gemini','Gemini Live','Antigravity','Google Assistant'],'Anthropic':['Claude','Claude Code'],'Microsoft':['Microsoft 365 Copilot','GitHub Copilot','Windows統合AI'],'xAI':['Grok'],'DeepSeek':['DeepSeek'],'Apple':['Siri','Apple Intelligence'],'Amazon':['Alexa'],'Local':['Ollama'],'その他':['その他エージェント']}
axes='知識 推論 プログラミング 調査 長文理解 画像理解 動画理解 音声理解 視覚表現 工学設計 外部連携 自律実行 分業 障害復旧 規約遵守 実行信頼性 保存信頼性 経済性 再現性 操作性 音声操作 OS操作 日常生活支援 文脈保持 外部AI委任 オフライン能力 プライバシー アクセシビリティ'.split()
srcs=[
('OpenAI','https://openai.com/index/','公式／カード','閲覧、手動票実績','再配布未確認'),
('Google DeepMind','https://deepmind.google/models/','公式モデル','候補','個別確認'),
('Anthropic','https://www.anthropic.com/research','公式研究','候補','個別確認'),
('Microsoft','https://www.microsoft.com/en-us/research/','公式研究','候補','個別確認'),
('Apple','https://machinelearning.apple.com/','公式研究','候補','個別確認'),
('Artificial Analysis','https://artificialanalysis.ai/data-api/docs','独立API評価','API鍵未使用','利用規約とData Platform条件。自動取得・再配布未承認'),
('LMArena','https://arena.ai/leaderboard','ユーザー比較','候補','投票母集団・比較方式の版を固定'),
('SWE-bench','https://www.swebench.com/verified.html','解決率','手動票実績','ハーネスと対象範囲を固定。汚染懸念'),
('LiveBench','https://livebench.ai/','継続更新型評価','初期HTMLはJS必要、数値未取得','スコア・リリース別に確認'),
('Hugging Face','https://huggingface.co/datasets','データ・公開評価','候補','リポジトリ単位で許諾確認'),
('arXiv','https://arxiv.org/','論文','候補','版・個別ライセンスを保存'),
('METR','https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/','独立RCT','手動票実績','作業体系比較、モデル単体評価不可')]
aep=[]
for i,mode in enumerate(('Chat','Work Cloud','Work Local','Hybrid','Codex Cloud','Codex Local','API','Dot Cloud (この試作)')):
 layers={k:{'status':'UNKNOWN','value':None,'basis':'今回の固定試験なし'} for k in LAYERS}
 layers['mode']={'status':'PASS','value':mode,'basis':'実行構成の登録名称。利用可能性を意味しない'}
 if i==7:
  layers['environment']={'status':'PASS','value':'Debian 13 / Python 3.12.16','basis':'shell version and os-release'}
  layers['orchestration']={'status':'PASS','value':'八兵衛と別担当','basis':'親子作業記録'}
 aep.append(dict(schema=V,kind='aep',id='aep-'+str(i),layers=layers,observed_at=now,evidence=['Issue #17','今回の実行ログ'] if i==7 else ['Issue #17']))
def emit(name,o):Path(name).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
emit('public.json',scores);emit('aep.json',aep);emit('registry.json',{'products':products,'sources':srcs,'domains':[{'id':f'UB-{i:02}', 'label':a} for i,a in enumerate(axes,1)]})
for records in (scores,aep):
 for r in records:validate(r)
