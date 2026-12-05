import json, hashlib, urllib.request, pathlib, datetime, concurrent.futures
from urllib.parse import urlparse
P=pathlib.Path(__file__).parent
DB=json.loads((P/'docs/policy.json').read_text())
state=P/'monitor-state.json'; old=json.loads(state.read_text()) if state.exists() else {}
def check(item):
 k,url=item
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'PolicyChangeMonitor/2.0'}),timeout=20) as r:
   if urlparse(r.url).hostname != urlparse(url).hostname: raise ValueError('redirect host changed')
   b=r.read(5_000_001)
   if len(b)>5_000_000: raise ValueError('response too large')
   if not b: raise ValueError('empty response')
  h=hashlib.sha256(b).hexdigest(); prev=old.get(k,{}).get('sha256'); return k,{'url':url,'sha256':h,'status':'baseline' if not prev else 'changed' if prev!=h else 'unchanged'}
 except Exception as e: return k,{**old.get(k,{}),'url':url,'status':'error','error':str(e)}
targets=dict(DB['sources'])
for r in DB['rules']:
 url=r['source']; targets['rule:'+hashlib.sha256(url.encode()).hexdigest()[:16]]=url
for r in json.loads((P/'docs/policy-research.json').read_text())['rules']:
 url=r['source']; targets['research:'+hashlib.sha256(url.encode()).hexdigest()[:16]]=url
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: new=dict(ex.map(check,targets.items()))
state.write_text(json.dumps(new,ensure_ascii=False,indent=2))
for k,v in new.items(): print(k,v['status'],v.get('error',''))
# HTML hash is only a change signal, never evidence of a legal change.

today=datetime.date.today(); limit=(today+datetime.timedelta(days=45)).isoformat()
report={'checked_on':today.isoformat(),'changed':[k for k,v in new.items() if v['status']=='changed'],'errors':[k for k,v in new.items() if v['status']=='error'],'expiring':[{'key':r['key'],'scope':r['scope'],'effective_to':r['effective_to']} for r in DB['rules'] if r.get('effective_to') and r['effective_to']<=limit]}
(P/'docs'/'policy-alerts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
