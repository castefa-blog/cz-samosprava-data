"""Zakázky z profilu zadavatele města Olomouce (eveza.cz, XML dle vyhlášky) -> tabulky zakazky, zakazky_nabidky."""
import json,re,sqlite3,xml.etree.ElementTree as ET
R=json.load(open('zakazky/raw/profil_xml.json'))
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
con=sqlite3.connect('out/olomouc_zasedani.sqlite'); c=con.cursor()
c.executescript('''DROP TABLE IF EXISTS zakazky; DROP TABLE IF EXISTS zakazky_nabidky;
CREATE TABLE zakazky(zakazka_id TEXT PRIMARY KEY, nazev TEXT, zverejneno TEXT, druh TEXT, postup TEXT, stav TEXT, evidencni_cislo_vvz TEXT,
 pocet_nabidek INTEGER, dodavatel_ico TEXT, dodavatel TEXT, cena_bez_dph REAL, uzavreno TEXT, zdroj TEXT);
CREATE TABLE zakazky_nabidky(zakazka_id TEXT, ico TEXT, nazev TEXT, nabidkova_cena_bez_dph REAL, odstoupil_vyloucen INTEGER);''')
for z in Z.values():
    c.execute('INSERT INTO zakazky VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(z['id'],z['nazev'],z['zverejneno'],z['druh'],z['postup'],z['stav'],z['vvz'] if z['vvz'] not in ('není',) else None,len(z['uc']),z['dodavatel_ico'],z['dodavatel'],z['cena'],z['uzavreno'],'eveza.cz profil zadavatele'))
    c.executemany('INSERT INTO zakazky_nabidky VALUES(?,?,?,?,?)',[(z['id'],*u[:3],int(u[3])) for u in z['uc']])
con.commit()
q=lambda s:c.execute(s).fetchall()
print(q('select count(*),sum(pocet_nabidek>0),sum(dodavatel is not null) from zakazky'))
print(q("select substr(zverejneno,1,4),count(*),round(avg(case when pocet_nabidek>0 then pocet_nabidek end),2),sum(pocet_nabidek=1) from zakazky group by 1"))
print(q('select postup,count(*) from zakazky group by 1 order by 2 desc'))
print(q('select stav,count(*) from zakazky group by 1 order by 2 desc'))
