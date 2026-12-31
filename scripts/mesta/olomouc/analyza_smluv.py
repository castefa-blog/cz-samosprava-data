"""Analýza smluv z Registru smluv: přehled po letech, dodavatelé, hranice zakázek malého rozsahu."""
import sqlite3,json,re,collections,statistics
con=sqlite3.connect('out/olomouc_zasedani.sqlite')
NAKUP={'Stavby a projekty','Služby a dodávky','Objednávka','Ostatní','Kultura, sport, akce'}
SKUP={'Stavby a projekty':'Nákupy','Služby a dodávky':'Nákupy','Objednávka':'Nákupy','Ostatní':'Nákupy','Kultura, sport, akce':'Nákupy',
 'Dotace a dary':'Dotace a dary','Prodej, koupě, směna':'Majetek (prodej, nájem, břemena)','Nájem a výpůjčka':'Majetek (prodej, nájem, břemena)',
 'Věcná břemena, služebnosti':'Majetek (prodej, nájem, břemena)','Dodatek':'Dodatky a změny','Úvěry a finanční operace':'Finance a MHD','Kompenzace MHD (DPMO)':'Finance a MHD'}
MESTSKE=re.compile(r'města Olomouce|příspěvková organizace|Výstaviště Flora|Správa nemovitostí Olomouc|Sluňákov|Základní škola|Mateřská škola|Moravské divadlo|Moravská filharmonie|Zoologická zahrada|Knihovna města',re.I)
OBD=[('2014–2018','2014-11-10'),('2018–2022','2018-11-05'),('2022–2026','2022-10-21'),('2026–2030','2026-11-09')]
def obd(d):
    o=None
    for n,s in OBD:
        if d and d>=s: o=n
    return o or '2014–2018'
rows=con.execute('''SELECT m.smlouva_id,m.predmet,m.typ,m.uzavreno,m.zverejneno,m.hodnota_odhad_bez_dph,m.hodnota_bez_dph,
 (SELECT nazev FROM smlouvy_strany s WHERE s.smlouva_id=m.smlouva_id ORDER BY poradi LIMIT 1),
 (SELECT ico FROM smlouvy_strany s WHERE s.smlouva_id=m.smlouva_id ORDER BY poradi LIMIT 1) FROM smlouvy m''').fetchall()
def rok(r): return int((r[4] or r[3])[:4])  # rok zveřejnění
roky=list(range(2016,2027))
po_rocich={y:collections.Counter() for y in roky}; hodn_nak={y:0 for y in roky}; bez_hodnoty={y:[0,0] for y in roky}
dod=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,'']))
hist=collections.Counter(); hist_n=0
for sid,pr,typ,uz,zv,h,hb,naz,ico in rows:
    y=rok((sid,pr,typ,uz,zv)); g=SKUP[typ]; po_rocich[y][g]+=1
    if typ in NAKUP:
        bez_hodnoty[y][1]+=1
        if h is None: bez_hodnoty[y][0]+=1
        else: hodn_nak[y]+=h
        if naz and h and ico and not MESTSKE.search(naz) and naz!='Fyzická osoba':
            o=obd(uz or zv); x=dod[o][ico]; x[0]+=1; x[1]+=h; x[2]=naz
        if h:
            stav=typ=='Stavby a projekty'; d=uz or zv
            L=(9e6 if stav else 3e6) if d>='2025-04-03' else (6e6 if stav else 2e6)
            q=h/L
            if 0.5<=q<1.5: hist[int(q*20)]+=1
# koncentrace dodavatelů
dodavatele={}
for o,dd in dod.items():
    s=sorted(dd.items(),key=lambda kv:-kv[1][1]); tot=sum(v[1] for _,v in s)
    dodavatele[o]={'celkem':round(tot),'pocet_dodavatelu':len(s),'podil_top10':round(100*sum(v[1] for _,v in s[:10])/tot,1),
      'top':[[v[2],k,v[0],round(v[1])] for k,v in s[:20]]}
skupiny=['Nákupy','Dotace a dary','Majetek (prodej, nájem, břemena)','Dodatky a změny','Finance a MHD']
out={'roky':roky,'skupiny':skupiny,'pocty':{g:[po_rocich[y][g] for y in roky] for g in skupiny},
 'nakupy_hodnota':[round(hodn_nak[y]) for y in roky],'nakupy_bez_hodnoty_pct':[round(100*a/b,1) if b else None for a,b in (bez_hodnoty[y] for y in roky)],
 'dodavatele':dodavatele,'hranice':{'biny':[i/20 for i in range(10,30)],'pocty':[hist[i] for i in range(10,30)]},
 'celkem':len(rows),'od':min(r[4] for r in rows),'do':max(r[4] for r in rows)}
json.dump(out,open('analyza/smlouvy_analyza.json','w'),ensure_ascii=False,indent=1)
print(json.dumps({k:out[k] for k in ['pocty','nakupy_hodnota','nakupy_bez_hodnoty_pct','hranice']},ensure_ascii=False))
for o,v in dodavatele.items(): print(o,v['celkem']/1e6,v['pocet_dodavatelu'],v['podil_top10'],v['top'][:6])
