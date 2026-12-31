"""Sestaví jednu SQLite databázi ze všech data/<subjekt>/*.csv.gz.
Použití: python3 scripts/sestav_db.py [vystup.sqlite]   (výchozí: cz_samosprava.sqlite, v .gitignore)
Každá tabulka má první sloupec 'subjekt' (kód ze subjekty.csv); klíč záznamu je (subjekt, id).
"""
import sys, os, glob, sqlite3, collections, pandas as pd
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(K, 'cz_samosprava.sqlite')
if os.path.exists(out): os.remove(out)
con = sqlite3.connect(out)
pd.read_csv(os.path.join(K, 'subjekty.csv'), dtype=str).to_sql('subjekty', con, index=False)
po = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(K, 'data', '*', '*.csv.gz'))):
    po[os.path.basename(f)[:-7]].append(f)
for t, fs in po.items():
    d = pd.concat([pd.read_csv(f, dtype={'subjekt': str, 'ico': str, 'dodavatel_ico': str}, low_memory=False) for f in fs], ignore_index=True)
    d.to_sql(t, con, index=False)
    con.execute(f'CREATE INDEX ix_{t}_subjekt ON {t}(subjekt)')
    print(t, len(d), 'řádků z', len(fs), 'subjektů')
con.commit(); print('hotovo:', out)
