"""Registr smluv z měsíčních otevřených dat (data.smlouvy.gov.cz): projde měsíční XML dumpy celé ČR
a ponechá záznamy, kde je sledovaný subjekt (subjekty.csv) zveřejňující stranou nebo smluvní stranou.
Použití: python3 scripts/narodni/registr_smluv_dump.py stahni [od_RRRR_MM] [do_RRRR_MM]
         python3 scripts/narodni/registr_smluv_dump.py zpracuj
Suroviny: raw/_registr_smluv_dump/RRRR_MM.jsonl.gz (jen vybrané záznamy; celé dumpy se po zpracování mažou)
Tabulky: data/<kod>/smlouvy.csv.gz a smlouvy_strany.csv.gz (poslední platná verze každé smlouvy)
Pozn.: dump měsíce obsahuje záznamy zveřejněné (nebo změněné) v daném měsíci; novější verze přepíše starší.
"""
import sys, os, re, json, gzip, glob, subprocess, time, html, hashlib, multiprocessing
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, cesta, zapis_tabulku
sys.path.insert(0, os.path.dirname(__file__))
from registr_smluv import typ

NS = '{http://portal.gov.cz/rejstriky/ISRS/1.2/}'
ICO = {s['ico']: s['kod'] for s in subjekty()}
POKUSU = 150  # server často odmítá spojení, stahování proto trpělivě navazuje

def sha1(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def stahni_soubor(url, tmp, velikost, otisk):
    """Stáhne soubor s navazováním po přerušení a ověří velikost a SHA-1 podle indexu registru."""
    for i in range(POKUSU):
        ma = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        if ma == velikost and sha1(tmp) == otisk: return True
        if ma >= velikost: os.remove(tmp)
        r = subprocess.run(['curl', '-s', '-f', '--connect-timeout', '20', '-m', '900', '--speed-limit', '1000', '--speed-time', '30',
                            '-C', '-', '-o', tmp, url]).returncode
        if r == 33 and os.path.exists(tmp): os.remove(tmp)  # server nepodporuje navázání, znovu od začátku
        if r: time.sleep(min(3 + i, 20))
    return False

def t(e, p):
    x = e.find(p); return x.text.strip() if x is not None and x.text else None

def prochazej(path):
    out = []
    for ev, el in ET.iterparse(path, events=('end',)):
        if el.tag != NS + 'zaznam': continue
        sm = el.find(NS + 'smlouva')
        sub = sm.find(NS + 'subjekt') if sm is not None else None
        sico = (t(sub, NS + 'ico') or '').zfill(8) if sub is not None else ''
        strany = [{'nazev': t(s, NS + 'nazev'), 'ico': (t(s, NS + 'ico') or None), 'ds': t(s, NS + 'datovaSchranka'), 'adresa': t(s, NS + 'adresa'),
                   'prijemce': t(s, NS + 'prijemce')} for s in (sm.findall(NS + 'smluvniStrana') if sm is not None else [])]
        kody = set()
        if sico in ICO: kody.add(ICO[sico])
        for s in strany:
            i = re.sub(r'\D', '', s['ico'] or '').zfill(8) if s['ico'] else None
            s['ico'] = i
            if i in ICO: kody.add(ICO[i])
        if kody:
            out.append({'kody': sorted(kody), 'id': t(el, NS + 'identifikator/' + NS + 'idSmlouvy'), 'verze': t(el, NS + 'identifikator/' + NS + 'idVerze'),
                        'url': t(el, NS + 'odkaz'), 'zverejneno': t(el, NS + 'casZverejneni'), 'platny': t(el, NS + 'platnyZaznam'),
                        'sub_ico': sico, 'sub_nazev': t(sub, NS + 'nazev') if sub is not None else None,
                        'predmet': t(sm, NS + 'predmet'), 'uzavreno': t(sm, NS + 'datumUzavreni'), 'cislo': t(sm, NS + 'cisloSmlouvy'),
                        'schvalil': t(sm, NS + 'schvalil'), 'bez_dph': t(sm, NS + 'hodnotaBezDph'), 's_dph': t(sm, NS + 'hodnotaVcetneDph'),
                        'cizi': t(sm, NS + 'ciziMena/' + NS + 'hodnota'), 'mena': t(sm, NS + 'ciziMena/' + NS + 'mena'), 'strany': strany})
        el.clear()
    return out

def nacti_index():
    for i in range(POKUSU):
        r = subprocess.run(['curl', '-s', '-f', '--connect-timeout', '20', '-m', '120', 'https://data.smlouvy.gov.cz/'], capture_output=True)
        if r.returncode == 0:
            out = []
            for d in ET.fromstring(r.stdout).iter(NS + 'dump'):
                m = re.search(r'/dump_(\d{4}_\d{2})\.xml$', t(d, NS + 'odkaz') or '')  # jen měsíční, ne denní dumpy
                if m:
                    out.append((m.group(1), int(t(d, NS + 'velikostDumpu')), t(d, NS + 'hashDumpu'), t(d, NS + 'dokoncenyMesic') == '1'))
            return sorted(out)
        time.sleep(5)
    sys.exit('Index registru se nepodařilo stáhnout')

def soubor_mesice(m, hotovy):
    # neukončený měsíc má vlastní příponu a při každém běhu se stahuje znovu
    return cesta('raw', '_registr_smluv_dump', m + ('' if hotovy else '_neuplny') + '.jsonl.gz')

def zpracuj_mesic(ukol):
    m, velikost, otisk, hotovy = ukol
    cil = soubor_mesice(m, hotovy)
    tmp = f'/tmp/_dump_{m}.xml'
    t0 = time.time()
    if not stahni_soubor(f'https://data.smlouvy.gov.cz/dump_{m}.xml', tmp, velikost, otisk): return f'{m} CHYBA stahování'
    t1 = time.time()
    try: z = prochazej(tmp)
    except ET.ParseError as e: return f'{m} CHYBA XML {e}'
    with gzip.open(cil + '.cast', 'wt', encoding='utf-8') as f:
        for r in z: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(cil + '.cast', cil)
    os.remove(tmp)
    if hotovy and os.path.exists(soubor_mesice(m, False)): os.remove(soubor_mesice(m, False))
    return f'{m} {len(z)} záznamů, stažení {t1 - t0:.0f} s, zpracování {time.time() - t1:.0f} s'

def stahni(od='2016_05', do='2099_12'):
    ukoly = [u for u in nacti_index() if od <= u[0] <= do and not (u[3] and os.path.exists(soubor_mesice(u[0], True)))]
    print(len(ukoly), 'měsíců ke stažení', flush=True)
    chyby = 0
    with multiprocessing.Pool(3) as pool:
        for x in pool.imap_unordered(zpracuj_mesic, ukoly):
            chyby += 'CHYBA' in x
            print(x, flush=True)
    if chyby: sys.exit(f'{chyby} měsíců se nepodařilo, spusťte znovu')

def num(x):
    try: return float(x)
    except: return None

def zpracuj():
    posl = {}
    for f in sorted(glob.glob(cesta('raw', '_registr_smluv_dump', '*.jsonl.gz'))):
        for line in gzip.open(f, 'rt', encoding='utf-8'):
            r = json.loads(line)
            k = r['id']
            if k not in posl or (r['zverejneno'] or '') >= (posl[k]['zverejneno'] or ''): posl[k] = r
    po = {s['kod']: ([], []) for s in subjekty()}
    for r in posl.values():
        if r['platny'] == '0': continue
        b, sv = num(r['bez_dph']), num(r['s_dph'])
        odh = b if b is not None else (round(sv / 1.21) if sv is not None else None)
        pr = html.unescape(r['predmet'] or '').strip()
        for kod in r['kody']:
            ico = next(s['ico'] for s in subjekty() if s['kod'] == kod)
            zverejnil = r['sub_ico'] == ico
            strany = [(r['sub_nazev'], r['sub_ico'], None, None)] if not zverejnil else []
            strany += [(s['nazev'], s['ico'], s['ds'], s['adresa']) for s in r['strany'] if s['ico'] != ico]
            sm, st = po[kod]
            sm.append((int(r['id']), pr, typ(pr), r['url'], (r['zverejneno'] or '')[:10], r['uzavreno'], b, sv, odh, r['cislo'], r['schvalil'], len(strany), int(zverejnil)))
            st += [(int(r['id']), i + 1, *x) for i, x in enumerate(strany)]
    for kod, (sm, st) in po.items():
        if not sm: continue
        a = zapis_tabulku(kod, 'smlouvy', ['smlouva_id', 'predmet', 'typ', 'url', 'zverejneno', 'uzavreno', 'hodnota_bez_dph', 'hodnota_s_dph', 'hodnota_odhad_bez_dph', 'cislo', 'podepsal', 'pocet_stran', 'zverejnil_subjekt'], sm)
        zapis_tabulku(kod, 'smlouvy_strany', ['smlouva_id', 'poradi', 'nazev', 'ico', 'datova_schranka', 'adresa'], st)
        print(kod, a, 'smluv (z toho zveřejnil sám', sum(x[-1] for x in sm), ')')

if __name__ == '__main__':
    if sys.argv[1] == 'stahni': stahni(*sys.argv[2:4])
    else: zpracuj()
