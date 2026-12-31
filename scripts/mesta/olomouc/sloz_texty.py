"""Složí přenesené části (tag, i, n, base64-gzip-JSON) do textových souborů hlasování."""
import json,glob,base64,gzip,re,os,shutil,sys
tag=sys.argv[1]; out=sys.argv[2]
D='/tmp/claude-tool-results/bae563cb-b09b-558b-8feb-e81fac34d130/'
parts={}
def scan(s):
    for m in re.finditer(r'\[\\?"'+tag+r'\\?",(\d+),(\d+),\\?"([A-Za-z0-9+/=]+)\\?"\]',s):
        parts[int(m.group(1))]=(int(m.group(2)),m.group(3))
for f in glob.glob(D+'mcp-remote-devices-Claude_Browser__browser_batch-*.txt'):
    raw=open(f).read(); scan(raw)
    try:
        for it in json.loads(raw): scan(it.get('text',''))
    except Exception: pass
n=parts[0][0]; assert sorted(parts)==list(range(n)), sorted(parts)
res=json.loads(gzip.decompress(base64.b64decode(''.join(parts[i][1] for i in range(n)))))
import sqlite3
db=sys.argv[3] if len(sys.argv)>3 else None
url2z={}
if db:
    for z,u in sqlite3.connect(db).execute("SELECT zasedani_id,url FROM dokumenty"):
        url2z[re.sub(r'^https?://(www\.)?','',u)]=z
shutil.rmtree(out,ignore_errors=True); os.makedirs(out)
for u,t in res.items():
    z=url2z.get(re.sub(r'^https?://(www\.)?','',u))
    if not z:
        m=re.search(r'(\d{3})-zmo-(\d{4})(\d{2})(\d{2})',u); z=f'ZMO-{m[2]}-{m[3]}-{m[4]}'
    open(f'{out}/{z}.txt','w').write(t)
print(len(res),'souborů')
