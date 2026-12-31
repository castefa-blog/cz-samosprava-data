"""MONITOR státní pokladny: rozpočty a jejich plnění podle IČO (roční období RRMM, např. 2512 = rok 2025).
Použití: python3 scripts/narodni/monitor.py stahni <kod|vse>
Výsledek: raw/<kod>/monitor.json.gz se surovými odpověďmi API pro každé období:
  rozpocet (souhrn), druhovy_v / druhovy_p (výdaje/příjmy podle druhového třídění), odvetvovy_v (výdaje podle paragrafů), ukazatele (dluh, úspory ...).
Použití: python3 scripts/narodni/monitor.py zpracuj <kod|vse>  -> data/<kod>/rozpocet_souhrn, rozpocet_ukazatele, rozpocet_druhy, rozpocet_odvetvi (.csv.gz)
Částky v Kč. Rok = rok období (2412 -> 2024). Ukazatele (dluh, úspory, obyvatelé ...) jsou z /api/ukazatele, popisky v angličtině jsou z API.
"""
import sys, os, json, gzip, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, stahni, cesta, zapis_tabulku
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

def strom(uzel, uroven=0, out=None):
    out = [] if out is None else out
    for c in uzel.get('children') or []:
        b = c.get('budget') or {}
        out.append((c.get('code'), c.get('name'), uroven + 1, b.get('approved'), b.get('afterChanges'), b.get('reality')))
        strom(c, uroven + 1, out)
    return out

def zpracuj_subjekt(s):
    R = json.load(gzip.open(cesta('raw', s['kod'], 'monitor.json.gz'), 'rt', encoding='utf-8'))
    souhrn, ukaz, druhy, odv = [], [], [], []
    for p, d in sorted(R.items()):
        rok = 2000 + int(p[:2]); r = d.get('rozpocet') or {}
        if 'outgoings' not in r: continue
        i, o = r['incomes'], r['outgoings']
        souhrn.append((rok, i['approved'], i['afterChanges'], i['reality'], o['approved'], o['afterChanges'], o['reality']))
        for k, v in (d.get('ukazatele') or {}).items():
            if isinstance(v, dict) and 'value' in v: ukaz.append((rok, k, v.get('label'), v.get('type'), v.get('value')))
        for cast in ('v', 'p'):
            t = d.get('druhovy_' + cast)
            if isinstance(t, dict): druhy += [(rok, 'výdaje' if cast == 'v' else 'příjmy', *x) for x in strom(t)]
        t = d.get('odvetvovy_v')
        if isinstance(t, dict): odv += [(rok, *x) for x in strom(t)]
    B = ['kod', 'nazev', 'uroven', 'schvaleny', 'po_zmenach', 'skutecnost']
    print(s['kod'], zapis_tabulku(s['kod'], 'rozpocet_souhrn', ['rok', 'prijmy_schvaleny', 'prijmy_po_zmenach', 'prijmy_skutecnost', 'vydaje_schvaleny', 'vydaje_po_zmenach', 'vydaje_skutecnost'], souhrn), 'let',
          zapis_tabulku(s['kod'], 'rozpocet_ukazatele', ['rok', 'ukazatel', 'popis', 'skupina', 'hodnota'], ukaz), 'ukazatelů',
          zapis_tabulku(s['kod'], 'rozpocet_druhy', ['rok', 'cast'] + B, druhy), 'druhových',
          zapis_tabulku(s['kod'], 'rozpocet_odvetvi', ['rok'] + B, odv), 'odvětvových řádků')

if __name__ == '__main__':
    akce, kod = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ('stahni', sys.argv[1])
    for s in subjekty():
        if kod in ('vse', s['kod']): (stahni_subjekt if akce == 'stahni' else zpracuj_subjekt)(s)
