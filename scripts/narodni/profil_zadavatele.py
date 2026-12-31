"""Profil zadavatele: XML export zakázek (vyhláška o profilu zadavatele, starý i nový formát) a převod na tabulky.
Adresa profilu je ve sloupci profil_zadavatele v subjekty.csv (adresa, na kterou se připojí /XMLdataVZ?od=DDMMRRRR&do=DDMMRRRR).
Použití: python3 scripts/narodni/profil_zadavatele.py stahni <kod|vse>
         python3 scripts/narodni/profil_zadavatele.py zpracuj <kod|vse>
Výsledek: raw/<kod>/profil_xml.json.gz (texty XML po obdobích), data/<kod>/zakazky.csv.gz, data/<kod>/zakazky_nabidky.csv.gz
"""
import sys, os, re, json, gzip, datetime, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, stahni, cesta, zapis_tabulku

def stahni_subjekt(s):
    if not s['profil_zadavatele']: print(s['kod'], 'chybí adresa profilu zadavatele'); return
    R = {}
    for y in range(2016, datetime.date.today().year + 1):
        for a, b, k in [('0101', '3112', '')]:
            t = stahni(f"{s['profil_zadavatele'].rstrip('/')}/XMLdataVZ?od={a}{y}&do={b}{y}", timeout=600).decode('utf-8', 'ignore')
            if '<profil' not in t[:2000]:  # některé profily celý rok nevydají, zkusit pololetí
                for a2, b2, k2 in [('0101', '3006', 'a'), ('0107', '3112', 'b')]:
                    t2 = stahni(f"{s['profil_zadavatele'].rstrip('/')}/XMLdataVZ?od={a2}{y}&do={b2}{y}", timeout=600).decode('utf-8', 'ignore')
                    if '<profil' in t2[:2000]: R[f'{y}{k2}'] = t2
            else: R[str(y)] = t
        print(s['kod'], y, sum(v.count('<zakazka>') for k, v in R.items() if k.startswith(str(y))))
    with gzip.open(cesta('raw', s['kod'], 'profil_xml.json.gz'), 'wt', encoding='utf-8') as f: json.dump(R, f, ensure_ascii=False)

def zpracuj_subjekt(subj):
    p = cesta('raw', subj['kod'], 'profil_xml.json.gz')
    if not os.path.exists(p): print(subj['kod'], 'žádná data'); return
    R = json.load(gzip.open(p, 'rt', encoding='utf-8'))
    def strip(t): return re.sub(r'\s\w+:\w+="[^"]*"','',re.sub(r'\sxmlns(:\w+)?="[^"]+"','',t))
    def tx(e,p):
        x=e.find(p); return x.text.strip() if x is not None and x.text else None
    def f(x):
        try: return float(x)
        except: return None
    Z={}; N=[]
    for k,t in sorted(R.items()):
        root=ET.fromstring(strip(t).encode())
        for z in root.iter('zakazka'):
            vz=z.find('VZ')
            if vz is not None:  # starý formát
                zid='P:'+tx(vz,'kod_vz_na_profilu')
                uc=[(tx(u,'ico'),tx(u,'nazev_ucastnika'),f(tx(u,'cena_bez_dph')),tx(u,'odstoupil')=='1') for u in z.findall('ucastnik')]
                d=z.find('dodavatel')
                Z[zid]=dict(id=zid,nazev=tx(vz,'nazev_vz'),zverejneno=(tx(vz,'datum_cas_zverejneni') or '')[:10] or None,druh=None,
                    postup=tx(vz,'druh_zadavaciho_rizeni'),stav=tx(vz,'stav_vz'),vvz=tx(vz,'kod_vz_na_vvz'),
                    dodavatel_ico=tx(d,'ico') if d is not None else None,dodavatel=tx(d,'nazev_dodavatele') if d is not None else None,
                    cena=f(tx(d,'cena_celkem_dle_smlouvy_bez_DPH')) if d is not None else None,uzavreno=(tx(vz,'datum_uzavreni_smlouvy') or '')[:10] or None,uc=uc,zdroj=k)
            else:  # nový formát (od 7/2024), po částech
                for c in z.iter('cast_zakazky'):
                    zid='N:'+tx(z,'id_objektu')+':'+(tx(c,'id_objektu') or '')
                    p=c.find('zadavaci_postup_casti')
                    if p is None: p=c
                    lh=[tx(l,'datum_zacatku_lhuty') for l in c.iter('lhuta') if tx(l,'datum_zacatku_lhuty')]
                    uc=[(tx(u,'subjekt/ico'),tx(u,'subjekt/nazev_subjektu'),f(tx(u,'nabidkova_cena_bez_dph')),tx(u,'ucastnik_odstoupil')=='1' or tx(u,'ucastnik_vyloucen')=='1') for u in c.iter('ucastnik')]
                    v=c.find('.//vybrany_dodavatel'); s=c.find('.//uzavrena_smlouva_nebo_rd')
                    zr=c.find('.//datum_zruseni_rizeni')
                    Z[zid]=dict(id=zid,nazev=tx(c,'nazev_casti_vz') or tx(z,'nazev_vz'),zverejneno=min(lh)[:10] if lh else None,druh=tx(c,'druh_casti_vz'),
                        postup=tx(p,'druh_zadavaciho_postupu'),stav='zrušeno' if zr is not None else tx(p,'stav_zadavaciho_postupu'),vvz=tx(c,'.//evidencni_cislo_vvz') or tx(z,'.//evidencni_cislo_vvz'),
                        dodavatel_ico=tx(v,'subjekt/ico') if v is not None else None,dodavatel=tx(v,'subjekt/nazev_subjektu') if v is not None else None,
                        cena=f(tx(s,'smluvni_cena_bez_DPH')) if s is not None else None,uzavreno=(tx(s,'datum_uzavreni_smlouvy') or '')[:10] if s is not None else None,uc=uc,zdroj=k)
    # duplicity mezi starým a novým formátem v roce 2024 (stejný název)
    old={(z['nazev'] or '').lower():i for i,z in Z.items() if i.startswith('P:')}
    for i,z in list(Z.items()):
        if i.startswith('N:') and (z['nazev'] or '').lower() in old and z['zdroj']=='2024b': Z.pop(old[(z['nazev'] or '').lower()],None)
    zk, nb = [], []
    for z in Z.values():
        zk.append((z['id'], z['nazev'], z['zverejneno'], z['druh'], z['postup'], z['stav'], z['vvz'] if z['vvz'] not in ('není',) else None,
                   len(z['uc']), z['dodavatel_ico'], z['dodavatel'], z['cena'], z['uzavreno'], subj['profil_zadavatele']))
        nb += [(z['id'], *u[:3], int(u[3])) for u in z['uc']]
    a = zapis_tabulku(subj['kod'], 'zakazky', ['zakazka_id', 'nazev', 'zverejneno', 'druh', 'postup', 'stav', 'evidencni_cislo_vvz', 'pocet_nabidek', 'dodavatel_ico', 'dodavatel', 'cena_bez_dph', 'uzavreno', 'zdroj'], zk)
    b = zapis_tabulku(subj['kod'], 'zakazky_nabidky', ['zakazka_id', 'ico', 'nazev', 'nabidkova_cena_bez_dph', 'odstoupil_vyloucen'], nb)
    print(subj['kod'], a, 'zakázek', b, 'nabídek')

if __name__ == '__main__':
    akce, kod = sys.argv[1], sys.argv[2]
    for s in subjekty():
        if kod in ('vse', s['kod']):
            (stahni_subjekt if akce == 'stahni' else zpracuj_subjekt)(s)
