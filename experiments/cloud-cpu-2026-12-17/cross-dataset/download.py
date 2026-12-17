import json,hashlib,subprocess,concurrent.futures
from pathlib import Path
def fetch(r):
 p=Path('data')/(r['name']+'.raw')
 if not p.exists() or p.stat().st_size!=r['bytes']:
  subprocess.run(['curl','--silent','--show-error','--fail','--location','--retry','2','--max-time','180',r['url'],'-o',str(p)],check=True)
 with p.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256'],p
 print(p,'verified',flush=True)
Path('data').mkdir(exist_ok=True)
with concurrent.futures.ThreadPoolExecutor(3) as ex: list(ex.map(fetch,json.load(open('datasets.json'))))
