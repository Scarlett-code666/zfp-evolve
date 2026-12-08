import hashlib,pathlib,sys
root=pathlib.Path(__file__).resolve().parent.parent
d=pathlib.Path(sys.argv[1])
for l in (root/'input_sha256.txt').read_text().splitlines():
 expected,name=l.split();p=d/name;h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 if h.hexdigest()!=expected:raise SystemExit('Unexpected SHA256: '+str(p))
 print(name,h.hexdigest())
