import json, pathlib, hashlib, datetime, os
P=pathlib.Path(__file__).resolve().parent; D=P/'docs'; today=datetime.date.fromisoformat(os.environ.get("POLICY_TEST_DATE",datetime.date.today().isoformat())).isoformat()
raw=(D/'policy.json').read_bytes(); db=json.loads(raw); research=json.loads((D/'policy-research.json').read_text())
assert len(db['rules'])>=227 and len(db['history'])>=227
baseline=json.loads((P/'baseline-v3.json').read_text())
canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
assert all(canon(r) in {canon(x) for x in db['rules']} for r in baseline['rules']), 'original rule changed'
assert db['history'][:len(baseline['history'])]==baseline['history'], 'history changed'
records=[]
for r in db['rules']:
 records.append({**r,'review_due':r.get('effective_to'),'automatic_allowed':False,'review_status':'expired_review_required' if r.get('effective_to') and today>=r['effective_to'] else 'reference_only'})
for r in research['rules']: records.append({**r,'automatic_allowed':False,'review_status':'research_only','transition_status':'not_verified'})
out={'version':'4.2','generated_on':today,'legacy_sha256':hashlib.sha256(raw).hexdigest(),'legacy_count':len(db['rules']),'records':records,'history':db['history']}
tmp=D/'policy-v42.tmp'; tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2)); os.replace(tmp,D/'policy-v42.json'); assert (D/'policy.json').read_bytes()==raw
print('PASS legacy preserved:',len(db['rules']),'research:',len(research['rules']))
