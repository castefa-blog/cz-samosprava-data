"""Načte exporty Registru smluv (město Olomouc) do tabulek smlouvy a smlouvy_strany."""
import html,pandas as pd,glob,sqlite3,re,sys
DB=sys.argv[1] if len(sys.argv)>1 else 'out/olomouc_zasedani.sqlite'
d=pd.concat([pd.read_excel(f,dtype=str) for f in sorted(glob.glob('smlouvy/raw/*.xlsx'))],ignore_index=True)
def num(x):
    if x is None or pd.isna(x) or x=='Neuvedeno': return None
    try: return float(str(x).replace(' ','').replace(',','.'))
    except: return None
def dat(x):
    m=re.match(r'(\d\d)\.(\d\d)\.(\d{4})',str(x)); return f'{m[3]}-{m[2]}-{m[1]}' if m else None
def typ(t):
    t=t.lower()
    R=[('Úvěry a finanční operace',r'úvěr|vklad|\búčt|leasing|bankovní|akcionář|základního kapitálu|pohledávk|cenn[ýé]ch papír'),
       ('Kompenzace MHD (DPMO)',r'závazku veřejné služby|kompenzac'),
       ('Dodatek',r'dodat|změn[ay] smlouvy|dohoda o ukončení|narovnání|vypořádání'),
       ('Dotace a dary',r'dotac|darovac|\bdar\b|příspěv|veřejnoprávní|finanční podpor|partnerství'),
       ('Nájem a výpůjčka',r'nájem|nájm|pacht|výpůjč|podnájem|užívání|úschov'),
       ('Prodej, koupě, směna',r'kupní|koupě|prodej|směnn|převod|jednotk[ay] v budově'),
       ('Věcná břemena, služebnosti',r'břemen|služebnost|právo stavby|smlouva o právu provést|budoucí|přeložk|honebních'),
       ('Objednávka',r'objednáv'),
       ('Stavby a projekty',r'o dílo|\bsod\b|zhotov|realizac|rekonstruk|oprav|stavb|\bPD\b|projektov|demolic|výsadb|výstavb|chodník|komunikac|cyklostezk|trať|kanaliz|zateplen|úprav[ay]|tds\b|technický dozor|dozor stavebník|zaměření'),
       ('Služby a dodávky',r'služ|dodáv|nákup|pořízení|servis|licenc|zajištění|poskyt|údržb|příkazní|školen|tisk|aktualizac|zpracování|kontrol|výrob|stravenk|benefit|energi|plyn|software|počítač|mobiliář|seč|čištění|zprostředkování|přezkoum|audit|poraden|právní|propagac|inzerc|reklam|vysílání|dopravn|odvoz|svoz|pojišt'),
       ('Kultura, sport, akce',r'festival|koncert|akce|vystoupení|svátky|bál|výstav|představení|turnaj|soutěž'),
       ('Ostatní',r'.')]
    for n,r in R:
        if re.search(r,t): return n
con=sqlite3.connect(DB); c=con.cursor()
c.executescript('''DROP TABLE IF EXISTS smlouvy; DROP TABLE IF EXISTS smlouvy_strany;
CREATE TABLE smlouvy(smlouva_id INTEGER PRIMARY KEY, predmet TEXT, typ TEXT, url TEXT, zverejneno TEXT, uzavreno TEXT,
 hodnota_bez_dph REAL, hodnota_s_dph REAL, hodnota_odhad_bez_dph REAL, cislo TEXT, podepsal TEXT, pocet_stran INTEGER);
CREATE TABLE smlouvy_strany(smlouva_id INTEGER, poradi INTEGER, nazev TEXT, ico TEXT, datova_schranka TEXT, adresa TEXT);''')
for _,r in d.iterrows():
    b=num(r['Hodnota smlouvy bez DPH']); s=num(r['Hodnota smlouvy vč. DPH'])
    odh=b if b is not None else (round(s/1.21) if s is not None else None)
    strany=[]
    for i in range(1,31):
        n=r.get(f'Název protistrany č. {i}')
        if isinstance(n,str) and n.strip():
            ico=r.get(f'Identifikace protistrany č. {i}'); ico=re.sub(r'\D','',ico).zfill(8) if isinstance(ico,str) and re.sub(r'\D','',ico) else None
            strany.append((int(r['ID smlouvy']),i,n.strip(),ico,r.get(f'Datová schránka protistrany č. {i}'),r.get(f'Adresa protistrany č. {i}')))
    pr=html.unescape(html.unescape(str(r['Textové označení smlouvy']))).strip()
    c.execute('INSERT INTO smlouvy VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(int(r['ID smlouvy']),pr,typ(pr),r['Adresa záznamu'],dat(r['Publikováno']),dat(r['Datum uzavření']),b,s,odh,r['Číslo smlouvy / č. j.'] if isinstance(r['Číslo smlouvy / č. j.'],str) else None,r['Podepisující osoba'] if isinstance(r['Podepisující osoba'],str) else None,len(strany)))
    c.executemany('INSERT INTO smlouvy_strany VALUES(?,?,?,?,?,?)',[tuple(x if not (isinstance(x,float) and pd.isna(x)) else None for x in st) for st in strany])
c.execute("DELETE FROM smlouvy_strany WHERE ico='00299308'")
c.execute('UPDATE smlouvy SET pocet_stran=(SELECT count(*) FROM smlouvy_strany s WHERE s.smlouva_id=smlouvy.smlouva_id)')
c.execute('CREATE INDEX IF NOT EXISTS ix_ss ON smlouvy_strany(ico)')
con.commit()
print(c.execute('select count(*),sum(hodnota_odhad_bez_dph is not null) from smlouvy').fetchone())
for r in c.execute('select typ,count(*),round(sum(hodnota_odhad_bez_dph)/1e6) from smlouvy group by 1 order by 2 desc'): print(r)
