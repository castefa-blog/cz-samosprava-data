"""Registr smluv z měsíčních otevřených dat (data.smlouvy.gov.cz): projde měsíční XML dumpy celé ČR
a ponechá záznamy, kde je sledovaný subjekt (subjekty.csv) zveřejňující stranou nebo smluvní stranou.
Použití: python3 scripts/narodni/registr_smluv_dump.py stahni [od_RRRR_MM] [do_RRRR_MM]
         python3 scripts/narodni/registr_smluv_dump.py zpracuj
Suroviny: raw/_registr_smluv_dump/RRRR_MM.jsonl.gz (jen vybrané záznamy; celé dumpy se po zpracování mažou)
Tabulky: data/<kod>/smlouvy.csv.gz a smlouvy_strany.csv.gz (poslední platná verze každé smlouvy)
Pozn.: dump měsíce obsahuje záznamy zveřejněné (nebo změněné) v daném měsíci; novější verze přepíše starší.
"""
import sys, os, re, json, gzip, glob, subprocess, time, html
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, cesta, zapis_tabulku
sys.path.insert(0, os.path.dirname(__file__))
from registr_smluv import typ

NS = '{http://portal.gov.cz/rejstriky/ISRS/1.2/}'
ICO = {s['ico']: s['kod'] for s in subjekty()}
TMP = f'/tmp/_dump_{os.getpid()}.xml'

def stahni_soubor(url):
    if os.path.exists(TMP): os.remove(TMP)
    for i in range(20):
        r = subprocess.run(['curl', '-s', '-f', '-m', '900', '-C', '-', '-o', TMP, url]).returncode
        if r == 33: os.remove(TMP)  # server nepodporuje navázání, znovu od začátku
        if r == 0: return True
        time.sleep(5)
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

def stahni(od='2016_05', do='2099_12'):
    idx = ''
    for i in range(30):
        idx = subprocess.run(['curl', '-s', '-f', '-m', '300', 'https://data.smlouvy.gov.cz/'], capture_output=True, text=True).stdout
        if 'dump_' in idx: break
        time.sleep(5)
    mes = sorted(set(re.findall(r'https://data\.smlouvy\.gov\.cz/dump_(\d{4}_\d{2})\.xml', idx)))
    for m in mes:
        if not (od <= m <= do): continue
        cil = cesta('raw', '_registr_smluv_dump', m + '.jsonl.gz')
        if os.path.exists(cil): continue
        t0 = time.time()
        if not stahni_soubor(f'https://data.smlouvy.gov.cz/dump_{m}.xml'): print(m, 'CHYBA stahování', flush=True); continue
        try: z = prochazej(TMP)
        except ET.ParseError as e: print(m, 'CHYBA XML', e, flush=True); continue
        with gzip.open(cil, 'wt', encoding='utf-8') as f:
            for r in z: f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(m, len(z), 'záznamů', round(time.time() - t0), 's', flush=True)
    if os.path.exists(TMP): os.remove(TMP)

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
            strany = [(r['sub_nazev'], r['sub_ico'])] if not zverejnil else []
            strany += [(s['nazev'], s['ico']) for s in r['strany'] if s['ico'] != ico]
            sm, st = po[kod]
            sm.append((int(r['id']), pr, typ(pr), r['url'], (r['zverejneno'] or '')[:10], r['uzavreno'], b, sv, odh, r['cislo'], r['schvalil'], len(strany), int(zverejnil)))
            st += [(int(r['id']), i + 1, n, ic, None, None) for i, (n, ic) in enumerate(strany)]
    for kod, (sm, st) in po.items():
        if not sm: continue
        a = zapis_tabulku(kod, 'smlouvy', ['smlouva_id', 'predmet', 'typ', 'url', 'zverejneno', 'uzavreno', 'hodnota_bez_dph', 'hodnota_s_dph', 'hodnota_odhad_bez_dph', 'cislo', 'podepsal', 'pocet_stran', 'zverejnil_subjekt'], sm)
        zapis_tabulku(kod, 'smlouvy_strany', ['smlouva_id', 'poradi', 'nazev', 'ico', 'datova_schranka', 'adresa'], st)
        print(kod, a, 'smluv (z toho zveřejnil sám', sum(x[-1] for x in sm), ')')

if __name__ == '__main__':
    if sys.argv[1] == 'stahni': stahni(*sys.argv[2:4])
    else: zpracuj()
