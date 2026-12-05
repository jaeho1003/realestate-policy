import json, hashlib, urllib.request, pathlib, datetime, concurrent.futures, time, os
from urllib.parse import urlsplit, urlunsplit, quote
P=pathlib.Path(__file__).resolve().parent

def load(p): return json.loads(p.read_text(encoding='utf-8'))
def save(p,obj):
 t=p.with_suffix(p.suffix+'.tmp'); t.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8'); os.replace(t,p)
def encoded(url):
 s=urlsplit(url); return urlunsplit((s.scheme,s.netloc,quote(s.path,safe='/%:@'),quote(s.query,safe='=&%+/:?'),''))
def allowed(url):
 s=urlsplit(url); h=s.hostname or ''; return s.scheme=='https' and (h.endswith('.go.kr') or h.endswith('.or.kr') and h.endswith('.lh.or.kr') or h=='lh.or.kr')
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not allowed(newurl): raise ValueError('unapproved redirect: '+newurl)
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def check(item,old,fetch=None):
 k,url=item; prev=old.get(k,{})
 for attempt in range(3):
  try:
   if not allowed(url): raise ValueError('unapproved source')
   if fetch: b,final=fetch(encoded(url))
   else:
    opener=urllib.request.build_opener(Redirect()); req=urllib.request.Request(encoded(url),headers={'User-Agent':'Mozilla/5.0 (compatible; PolicyMonitor/1.2.1)','Accept':'text/html,application/xhtml+xml,application/json,*/*;q=0.5'})
    with opener.open(req,timeout=20) as r: b,final=r.read(5_000_001),r.url
   if not allowed(final) or not b or len(b)>5_000_000: raise ValueError('invalid response')
   h=hashlib.sha256(b).hexdigest(); return k,{'url':url,'final_url':final,'sha256':h,'status':'baseline' if not prev.get('sha256') else 'changed' if prev['sha256']!=h else 'unchanged','attempts':attempt+1}
  except Exception as e:
   error=f'{type(e).__name__}: {e}'
   if attempt<2 and not fetch: time.sleep(2**attempt)
 return k,{**prev,'url':url,'status':'error','error':error,'attempts':3}
def main():
 db=load(P/'docs/policy.json'); state=P/'monitor-state.json'; old=load(state) if state.exists() else {}; targets=dict(db['sources'])
 for prefix,rules in [('rule',db['rules']),('research',load(P/'docs/policy-research.json')['rules'])]:
  for r in rules:
   u=r['source']; targets[prefix+':'+hashlib.sha256(u.encode()).hexdigest()[:16]]=u
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: new=dict(ex.map(lambda item:check(item,old),targets.items()))
 today=datetime.date.today(); limit=(today+datetime.timedelta(days=45)).isoformat()
 report={'checked_on':today.isoformat(),'changed':[k for k,v in new.items() if v['status']=='changed'],'errors':[k for k,v in new.items() if v['status']=='error'],'expiring':[{'key':r['key'],'scope':r['scope'],'effective_to':r['effective_to']} for r in db['rules'] if r.get('effective_to') and r['effective_to']<=limit],'monitor_version':'1.2.1','change_meaning':'Raw response hash changed; legal change not verified','details':new}
 save(state,new); save(P/'docs/policy-alerts.json',report)
 for k,v in new.items(): print(k,v['status'],v.get('error',''))
if __name__=='__main__': main()
