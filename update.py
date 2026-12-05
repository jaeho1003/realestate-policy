"""Publish reviewed candidates atomically; never scrape guesses into production."""
import json, pathlib, datetime, sys, urllib.parse, math, os
p=pathlib.Path(__file__).parent; target=p/'docs'/'policy.json'; db=json.loads(target.read_text()); incoming=json.loads(pathlib.Path(sys.argv[1]).read_text()); today=datetime.date.today().isoformat()
if not isinstance(incoming,list): raise ValueError('candidate array required')
for r in incoming:
 for k in ('key','scope','value','unit','source','effective_from','checked_on','status','reviewer','evidence','conditions'): assert k in r,k
 assert r['key'] in db['catalog'] and r['scope'] and r['status']=='verified' and r['reviewer'] and r['evidence'] and r['conditions']
 assert type(r['value']) in (int,float) and math.isfinite(r['value']) and r['value']>=0
 u=urllib.parse.urlparse(r['source']); assert u.scheme=='https' and any(u.hostname==h or u.hostname.endswith('.'+h) for h in ('go.kr','lh.or.kr'))
 for k in ('effective_from','checked_on'): datetime.date.fromisoformat(r[k])
 assert r['checked_on']<=today
 if r.get('effective_to'): assert datetime.date.fromisoformat(r['effective_to'])>datetime.date.fromisoformat(r['effective_from'])
 old=[x for x in db['rules'] if (x['key'],x['scope'],x['effective_from'])==(r['key'],r['scope'],r['effective_from'])]
 if old==[r]: continue
 if r.get('calculation_mode')!='reference_only' and not r.get('legal_effective_date'): raise ValueError('legal effective date required for automatic use')
 if old and any(x.get('calculation_mode')=='reference_only' for x in old) and r.get('calculation_mode')!='reference_only': raise ValueError('publish a new reviewed period instead of promoting historical reference')
 db['rules']=[x for x in db['rules'] if x not in old]+[r];db['history'].append({'date':today,'before':old,'after':r})
for i,a in enumerate(db['rules']):
 for b in db['rules'][i+1:]:
  if (a['key'],a['scope'])==(b['key'],b['scope']) and a['effective_from'] < (b.get('effective_to') or '9999-12-31') and b['effective_from'] < (a.get('effective_to') or '9999-12-31'): raise ValueError('overlapping periods')
if db['history']!=json.loads(target.read_text())['history']:
 db['version']+=1;db['published_at']=today;tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(db,ensure_ascii=False,indent=2));os.replace(tmp,target)
print('version',db['version'])
