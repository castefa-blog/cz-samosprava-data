"""MONITOR státní pokladny: rozpočty a jejich plnění podle IČO (roční období RRMM, např. 2512 = rok 2025).
Použití: python3 scripts/narodni/monitor.py stahni <kod|vse>
Výsledek: raw/<kod>/monitor.json.gz se surovými odpověďmi API pro každé období:
  rozpocet (souhrn), druhovy_v / druhovy_p (výdaje/příjmy podle druhového třídění), odvetvovy_v (výdaje podle paragrafů), ukazatele (dluh, úspory ...).
Zpracování do tabulek rozpocet_* dělá zatím skript pro Olomouc (scripts/mesta/olomouc/analyza_rozpoctu.py); po prvním stažení dalších měst se zobecní.
"""
import sys, os, json, gzip, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, stahni, cesta
API = 'https://monitor.statnipokladna.gov.cz/api'

def get(u):
    try: return json.loads(stahni(u))
    except Exception as e: return {'chyba': str(e)}

def stahni_subjekt(s):
    obdobi = [f'{y % 100:02d}12' for y in range(2010, datetime.date.today().year)]
    R = {}
    for p in obdobi:
        q = f'obdobi={p}&ic={s["ico"]}'
        R[p] = {'rozpocet': get(f'{API}/rozpocet?{q}'),
                'druhovy_v': get(f'{API}/rozpocet/druhovy?{q}&cast=v'), 'druhovy_p': get(f'{API}/rozpocet/druhovy?{q}&cast=p'),
                'odvetvovy_v': get(f'{API}/rozpocet/odvetvovy?{q}&cast=v'), 'ukazatele': get(f'{API}/ukazatele?ic={s["ico"]}&obdobi={p}')}
        print(s['kod'], p, 'chyba' if 'chyba' in R[p]['rozpocet'] else 'ok')
    with gzip.open(cesta('raw', s['kod'], 'monitor.json.gz'), 'wt', encoding='utf-8') as f: json.dump(R, f, ensure_ascii=False)

if __name__ == '__main__':
    kod = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
    for s in subjekty():
        if kod in ('vse', s['kod']): stahni_subjekt(s)
