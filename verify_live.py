import hashlib, pathlib, urllib.request, time
root=pathlib.Path(__file__).resolve().parent
manifest=root/'deployment-sha256.txt'
for line in manifest.read_text().splitlines():
 expected, path=line.split()
 name=pathlib.Path(path).name
 for attempt in range(12):
  try:
   url='https://jaeho1003.github.io/realestate-policy/'+name+'?verify='+str(time.time_ns())
   with urllib.request.urlopen(url,timeout=20) as r: actual=hashlib.sha256(r.read()).hexdigest()
   if actual==expected: break
  except Exception as e: print(type(e).__name__,str(e))
  time.sleep(15)
 else: raise SystemExit('Published JSON mismatch: '+name)
 print(name,expected,'PASS')
