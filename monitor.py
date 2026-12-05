import json, hashlib, urllib.request, pathlib, datetime, concurrent.futures, time, os
from urllib.parse import urlsplit, urlunsplit, quote, parse_qsl, urlencode
P=pathlib.Path(__file__).resolve().parent

def load(p): return json.loads(p.read_text(encoding='utf-8'))
def save(p,obj):
 t=p.with_suffix(p.suffix+'.tmp'); t.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8'); os.replace(t,p)
def encoded(url):
 s=urlsplit(url); return urlunsplit((s.scheme,s.netloc,quote(s.path,safe='/%:@'),quote(s.query,safe='=&%+/:?'),''))
def allowed(url):
 s=urlsplit(url); h=s.hostname or ''
 return s.scheme=='https' and not s.username and not s.password and s.port in (None,443) and (h.endswith('.go.kr') or h in ('lh.or.kr','korea.kr') or h.endswith(('.lh.or.kr','.korea.kr')))
def canonical(url):
 s=urlsplit(url)
 if s.hostname in ('www.korea.kr','korea.kr') and s.path=='/multi/visualNewsView.do':
  return urlunsplit(('https','www.korea.kr',s.path,urlencode([(k,v) for k,v in parse_qsl(s.query) if k not in ('pWise','pWiseSub')]),''))
 return url
FALLBACK={'https://www.molit.go.kr/':'https://www.molit.go.kr/main.do'}
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not allowed(newurl): raise ValueError('unapproved redirect: '+newurl)
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def check(item,old,fetch=None):
 k,url=item; prev=old.get(k,{}); primary=canonical(url); errors=[]
 for attempt in range(3):
  target=FALLBACK.get(primary,primary) if attempt else primary
  try:
   if not allowed(url) or not allowed(target): raise ValueError('unapproved source')
   if fetch: b,final=fetch(encoded(target))
   else:
    opener=urllib.request.build_opener(Redirect()); req=urllib.request.Request(encoded(target),headers={'User-Agent':'Mozilla/5.0 (compatible; PolicyMonitor/1.2.2)','Accept':'text/html,application/xhtml+xml,application/json,*/*;q=0.5'})
    with opener.open(req,timeout=40 if k=='housing' else 20) as r: b,final=r.read(5_000_001),r.url
   if not allowed(final) or not b or len(b)>5_000_000: raise ValueError('invalid response')
   h=hashlib.sha256(b).hexdigest(); same=prev.get('fetch_url',prev.get('url'))==target
   status='baseline' if not prev.get('sha256') or not same else 'changed' if prev['sha256']!=h else 'unchanged'
   return k,{'url':url,'fetch_url':target,'final_url':final,'sha256':h,'status':status,'attempts':attempt+1,'prior_errors':errors}
  except Exception as e:
   errors.append(f'{type(e).__name__}: {e}')
   if attempt<2 and not fetch: time.sleep(2**attempt)
 return k,{**prev,'url':url,'status':'error','error':errors[-1],'attempts':3,'prior_errors':errors}
def collect(targets,old,fetch=None):
 groups={}
 for k,u in targets.items(): groups.setdefault(canonical(u),[]).append((k,u))
 def work(group):
  k,u=group[0]; _,result=check((k,u),old,fetch); out={}
  for alias,original in group:
   v=dict(result,url=original); prev=old.get(alias,{})
   if alias!=k:
    if v['status']=='error': v={**prev,**{x:y for x,y in v.items() if x not in ('sha256','final_url','fetch_url')}}
    else:
     same=prev.get('fetch_url',prev.get('url'))==v['fetch_url']; v['status']='baseline' if not same or not prev.get('sha256') else 'changed' if prev['sha256']!=v['sha256'] else 'unchanged'
   out[alias]=v
  return out
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
  return {k:v for group in ex.map(work,groups.values()) for k,v in group.items()}
def main():
 db=load(P/'docs/policy.json'); state=P/'monitor-state.json'; old=load(state) if state.exists() else {}; targets=dict(db['sources'])
 for prefix,rules in [('rule',db['rules']),('research',load(P/'docs/policy-research.json')['rules'])]:
  for r in rules:
   u=r['source']; targets[prefix+':'+hashlib.sha256(u.encode()).hexdigest()[:16]]=u
 new=collect(targets,old)
 today=datetime.date.today(); limit=(today+datetime.timedelta(days=45)).isoformat()
 report={'checked_on':today.isoformat(),'changed':[k for k,v in new.items() if v['status']=='changed'],'errors':[k for k,v in new.items() if v['status']=='error'],'expiring':[{'key':r['key'],'scope':r['scope'],'effective_to':r['effective_to']} for r in db['rules'] if r.get('effective_to') and r['effective_to']<=limit],'monitor_version':'1.2.2','change_meaning':'Raw response hash changed; legal change not verified','details':new}
 save(state,new); save(P/'docs/policy-alerts.json',report)
 for k,v in new.items(): print(k,v['status'],v.get('error',''))
if __name__=='__main__': main()
