"""Registr smluv (smlouvy.gov.cz): export všech smluv subjektu podle IČO (poslední verze) a převod na tabulky.
Použití: python3 scripts/narodni/registr_smluv.py stahni <kod|vse>
         python3 scripts/narodni/registr_smluv.py zpracuj <kod|vse>
Výsledek: raw/<kod>/registr_smluv/<období>.xlsx, data/<kod>/smlouvy.csv.gz, data/<kod>/smlouvy_strany.csv.gz
Vyhledávání vrací nejvýš 10 000 záznamů, proto se roky s více smlouvami dělí na měsíce.
"""
import sys, os, re, glob, html, calendar, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, stahni, cesta, zapis_tabulku

URL = 'https://smlouvy.gov.cz/vyhledavani'

def dotaz(ico, od, do, export=False):
    from urllib.parse import urlencode
    p = {'publication_date[from]': od, 'publication_date[to]': do, 'subject_idnum': ico, 'search_type': '0', 'do': 'detailedSearchForm-submit'}
    p['export' if export else 'search'] = 'Exportovat do XLSX' if export else 'Vyhledat'
    return URL + '?' + urlencode(p)

def pocet(ico, od, do):
    h = stahni(dotaz(ico, od, do)).decode('utf-8', 'ignore')
    m = re.search(r'Počet nalezných záznámů\s*(?:<[^>]+>\s*)*([\d\s]+)', h)
    return int(re.sub(r'\D', '', m[1])) if m else 0

def stahni_subjekt(s):
    letos = datetime.date.today().year
    for y in range(2016, letos + 1):
        od, do = f'01.01.{y}', f'31.12.{y}'
        n = pocet(s['ico'], od, do)
        if n == 0: continue
        useky = [(od, do, str(y))] if n < 9500 else [(f'01.{m:02d}.{y}', f'{calendar.monthrange(y, m)[1]}.{m:02d}.{y}', f'{y}-{m:02d}') for m in range(1, 13)]
        for a, b, nazev in useky:
            data = stahni(dotaz(s['ico'], a, b, export=True), timeout=600)
            if data[:2] != b'PK': raise RuntimeError(f'{s["kod"]} {nazev}: export nevrátil XLSX')
            open(cesta('raw', s['kod'], 'registr_smluv', nazev + '.xlsx'), 'wb').write(data)
        print(s['kod'], y, n)

TYPY = [('Úvěry a finanční operace', r'úvěr|vklad|\búčt|leasing|bankovní|akcionář|základního kapitálu|pohledávk|cenn[ýé]ch papír'),
 ('Kompenzace veřejné dopravy', r'závazku veřejné služby|kompenzac'),
 ('Dodatek', r'dodat|změn[ay] smlouvy|dohoda o ukončení|narovnání|vypořádání'),
 ('Dotace a dary', r'dotac|darovac|\bdar\b|příspěv|veřejnoprávní|finanční podpor|partnerství'),
 ('Nájem a výpůjčka', r'nájem|nájm|pacht|výpůjč|podnájem|užívání|úschov'),
 ('Prodej, koupě, směna', r'kupní|koupě|prodej|směnn|převod|jednotk[ay] v budově'),
 ('Věcná břemena, služebnosti', r'břemen|služebnost|právo stavby|smlouva o právu provést|budoucí|přeložk|honebních'),
 ('Objednávka', r'objednáv'),
 ('Stavby a projekty', r'o dílo|\bsod\b|zhotov|realizac|rekonstruk|oprav|stavb|\bPD\b|projektov|demolic|výsadb|výstavb|chodník|komunikac|cyklostezk|trať|kanaliz|zateplen|úprav[ay]|tds\b|technický dozor|dozor stavebník|zaměření'),
 ('Služby a dodávky', r'služ|dodáv|nákup|pořízení|servis|licenc|zajištění|poskyt|údržb|příkazní|školen|tisk|aktualizac|zpracování|kontrol|výrob|stravenk|benefit|energi|plyn|software|počítač|mobiliář|seč|čištění|zprostředkování|přezkoum|audit|poraden|právní|propagac|inzerc|reklam|vysílání|dopravn|odvoz|svoz|pojišt'),
 ('Kultura, sport, akce', r'festival|koncert|akce|vystoupení|svátky|bál|výstav|představení|turnaj|soutěž'),
 ('Ostatní', r'.')]
def typ(t):
    t = t.lower()
    for n, r in TYPY:
        if re.search(r, t): return n

def zpracuj_subjekt(s):
    import pandas as pd
    soubory = sorted(glob.glob(cesta('raw', s['kod'], 'registr_smluv', '*.xlsx')))
    if not soubory: print(s['kod'], 'žádná data'); return
    d = pd.concat([pd.read_excel(f, dtype=str) for f in soubory], ignore_index=True).drop_duplicates('ID smlouvy')
    num = lambda x: None if x is None or pd.isna(x) or x == 'Neuvedeno' else float(str(x).replace(' ', '').replace(',', '.'))
    def dat(x):
        m = re.match(r'(\d\d)\.(\d\d)\.(\d{4})', str(x)); return f'{m[3]}-{m[2]}-{m[1]}' if m else None
    sm, st = [], []
    for _, r in d.iterrows():
        b, sv = num(r['Hodnota smlouvy bez DPH']), num(r['Hodnota smlouvy vč. DPH'])
        odh = b if b is not None else (round(sv / 1.21) if sv is not None else None)
        pr = html.unescape(html.unescape(str(r['Textové označení smlouvy']))).strip()
        sid = int(r['ID smlouvy']); n = 0
        for i in range(1, 51):
            nz = r.get(f'Název protistrany č. {i}')
            if not isinstance(nz, str) or not nz.strip(): continue
            ico = r.get(f'Identifikace protistrany č. {i}')
            ico = re.sub(r'\D', '', ico).zfill(8) if isinstance(ico, str) and re.sub(r'\D', '', ico) else None
            if ico == s['ico']: continue
            n += 1; ad = r.get(f'Adresa protistrany č. {i}')
            st.append((sid, i, nz.strip(), ico, r.get(f'Datová schránka protistrany č. {i}') if isinstance(r.get(f'Datová schránka protistrany č. {i}'), str) else None, ad if isinstance(ad, str) else None))
        cs = r['Číslo smlouvy / č. j.']; pod = r['Podepisující osoba']
        sm.append((sid, pr, typ(pr), r['Adresa záznamu'], dat(r['Publikováno']), dat(r['Datum uzavření']), b, sv, odh,
                   cs if isinstance(cs, str) else None, pod if isinstance(pod, str) else None, n))
    a = zapis_tabulku(s['kod'], 'smlouvy', ['smlouva_id', 'predmet', 'typ', 'url', 'zverejneno', 'uzavreno', 'hodnota_bez_dph', 'hodnota_s_dph', 'hodnota_odhad_bez_dph', 'cislo', 'podepsal', 'pocet_stran'], sm)
    b = zapis_tabulku(s['kod'], 'smlouvy_strany', ['smlouva_id', 'poradi', 'nazev', 'ico', 'datova_schranka', 'adresa'], st)
    print(s['kod'], a, 'smluv', b, 'stran')

if __name__ == '__main__':
    akce, kod = sys.argv[1], sys.argv[2]
    for s in subjekty():
        if kod in ('vse', s['kod']):
            try: (stahni_subjekt if akce == 'stahni' else zpracuj_subjekt)(s)
            except Exception as e: print(s['kod'], 'CHYBA', e)
