"""Obecné složení částí [tag,i,n,b64] z uložených výstupů prohlížeče. Výstup: dekódované bajty (gunzip, pokud jde o gzip)."""
import json,glob,re,base64,gzip,sys
D='/tmp/claude-tool-results/bae563cb-b09b-558b-8feb-e81fac34d130/'
tag,out=sys.argv[1],sys.argv[2]; parts={}
for f in glob.glob(D+'*'):
    raw=open(f,errors='ignore').read()
    for _ in range(3):  # rozbalení vrstev escapování
        for m in re.finditer(r'\["'+tag+r'",(\d+),(\d+),"([A-Za-z0-9+/=]+)"\]',raw): parts[int(m[1])]=(int(m[2]),m[3])
        raw=raw.replace('\\\\','\\').replace('\\"','"')
n=parts[0][0]; assert sorted(parts)==list(range(n)),sorted(parts)
b=base64.b64decode(''.join(parts[i][1] for i in range(n)))
if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
open(out,'wb').write(b); print(len(b),'B')
