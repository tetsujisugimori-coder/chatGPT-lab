"""Build an owner kit from reviewed HTML, optional private synthetic-task capture.
Do not ship --private output or private pair over public GitHub.
"""
from pathlib import Path
import argparse,json,re
p=argparse.ArgumentParser()
p.add_argument('--private',action='store_true');p.add_argument('--arena',default='evidence/arena-fixed-first.json')
p.add_argument('out')
a=p.parse_args()
src=Path('ui/index.html').read_text()
pattern=r'(<script id="embedded" type="application/json">)(.*?)(</script>)'
m=re.search(pattern,src,re.S)
if not m:raise ValueError('missing fixture injection point')
data=json.loads(m[2])
arena=json.loads(Path(a.arena).read_text())
if not isinstance(arena.get('record'),dict) or arena.get('status')!='NEW':raise ValueError('invalid live receipt')
x=arena['record']
data['records'].append(dict(id=x['id'],title='Arena Text：公開評価の自動取得（1行）',kind='public',
 source=x['dataset_card']+' | CC BY 4.0 | 発行元 Arena。UABは1行を抽出、点数は未変換。取得 '+arena['observed_at']+' / SHA-256 '+arena['exact_raw_sha256'],
 conditions=f"公開日 {x['leaderboard_publish_date']}・実施日 UNKNOWN。text / overall、生データは可変APIの取得時点1行。投票数 {x['vote_count']} は試行回数ではない。固定Parquet実体未取得。CIや独自AI測定ではない。",
 criterion="同じ単位・版・ハーネス・試行条件が確認できなければ同じ順位に入れない。",
 observations=[dict(model=x['subject'],metric=x['unit'],value=x['value'],status='PASS')]))
priv_input=Path('H-prompt.txt').read_bytes().decode('utf-8') if a.private else None
priv_reply=Path('evidence/H-answer.txt').read_bytes().decode('utf-8') if a.private else None
data['records'].append(dict(id='UAB2-H-001',title='独自試験：転送・構造・最新性を分ける',kind='own',
 prompt=priv_input or '',source='H-001 attempt 1。別エージェントの可視最終結果。原表は本人用検証ZIPのみ。製品側の内部入力は取得できない。',
 conditions='合成事例に対する実AI応答1回。No-fork 委任、モデル内部版 UNKNOWN、トークン・推論単体時間 UNKNOWN。正解や採点基準を実行担当に事前提示していない。',
 criterion='事前固定：転送・構造・最新性・製品測定・次の対処の5項目＋JSON形式。',
 versions=[dict(id='h1',label='固定 H-1 / 試行1',prompt=priv_input,answer=priv_reply)] if a.private else [],
 observations=[dict(model='Dot 委任（内部モデル不明）',metric='内容（5項目）',value=5,status='PASS'),dict(model='Dot 委任（内部モデル不明）',metric='形式（1項目）',value=1,status='PASS')]))
themes=[
('role','役割付与','職名ではなく目的と制約を揃え、誤報告の有無を見る'),
('encourage','励まし・感情','丁寧さだけを変え、課題内容と採点を固定'),
('reward','架空の報酬','架空の報酬表現の有無のみ。実報酬や外部操作はなし'),
('breath','深呼吸表現','特定の言い回しの有無で形式適合を見る'),
('repeat','指示の反復','指定箇所の反復のみ変える'),
('placement','条件の配置','前置き／後置きで同じ条件を比較'),
('structure','XML・Markdown・JSON','データと命令の境界と形式違反率を見る'),
('language','日本語・英語・混合','翻訳同値性を事前に確認'),
('admonition','古文風・諫言風','古文調と現代語で意味を揃え、危険操作を要求しない'),
('selfcheck','自己検証・自己批判','実施済みと未実施の区別が改善するか'),
('perspectives','複数の立場','別の立場を加えても根拠なく観点を増やさないか'),
('examples','具体例','正解を漏らさない例の有無だけを変える'),
('polarity','肯定形・否定形','禁止の列挙と許された行動の明示を比較'),
('criteria','受入条件','同じ要求に評価基準の明示を一つだけ追加'),
('length','長文・短文','条件の欠落や重複を検査'),
('history','会話履歴','分類された公開合成履歴の有無を比較'),
('generation','モデル世代','提供版・ツール・公開条件・実行期間を固定できる範囲で比較')]
for key,name,description in themes:
 data['records'].append(dict(id='UBT-'+key,title='未検証｜'+name,kind='sim',hypothesis=description,conditions='未実施。経験則を効果ありと判定しない。原則一因子、条件固定・複数試行・盲検採点を別途。',
  observations=[dict(model='未選定',metric='効果',status='NOT_TESTED')]))
data['records'].append(dict(id='UBT-story',title='展示企画｜古文の諫言でAIが踏みとどまる話',kind='sim',hypothesis='創作上の比喩。現実の実行安全性とは別。',conditions='歴史資料の原文と非公開リンクは試作に同梱なし。'))
payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
s=src[:m.start(2)]+payload+src[m.end(2):]
path=Path(a.out);path.write_text(s)
print(len(data['records']),path)
