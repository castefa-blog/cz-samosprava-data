"""Soutěž v zakázkách (profil zadavatele) + data pro web (souhrn smluv a zakázek, seznam smluv)."""
import sqlite3,json,collections
con=sqlite3.connect('out/olomouc_zasedani.sqlite'); q=lambda s,*a:con.execute(s,a).fetchall()
roky=list(range(2016,2027))
JM={}
for ico,n,c in q("select ico,nazev,count(*) from smlouvy_strany where ico is not null group by ico,nazev order by 3"): JM[ico]=n
for ico,n,c in q("select ico,nazev,count(*) from zakazky_nabidky where ico is not null group by ico,nazev order by 3"): JM.setdefault(ico,n)
for ico,n,c in q("select dodavatel_ico,dodavatel,count(*) from zakazky where dodavatel_ico is not null group by 1,2 order by 3"): JM.setdefault(ico,n)
rz=[]
for y in roky:
    r=q("select count(*),avg(pocet_nabidek),sum(pocet_nabidek=1) from zakazky where pocet_nabidek>0 and substr(zverejneno,1,4)=?",str(y))[0]
    rz.append([r[0],round(r[1],2) if r[1] else None,round(100*r[2]/r[0],1) if r[0] else None])
POST={'zakázka malého rozsahu':'Malého rozsahu','otevřená výzva':'Malého rozsahu','zjednodušené podlimitní řízení':'Zjednodušené podlimitní','otevřené řízení':'Otevřené řízení','jednací řízení bez uveřejnění':'Jednací bez uveřejnění'}
pz=collections.defaultdict(lambda:[0,0,0])
for p,n in q("select postup,pocet_nabidek from zakazky where pocet_nabidek>0 and zverejneno>='2016'"):
    k=POST.get(p,'Ostatní'); pz[k][0]+=1; pz[k][1]+=n; pz[k][2]+=(n==1)
postupy=[[k,v[0],round(v[1]/v[0],2),round(100*v[2]/v[0],1)] for k,v in sorted(pz.items(),key=lambda kv:-kv[1][0])]
rozlozeni=collections.Counter(min(n,6) for (n,) in q("select pocet_nabidek from zakazky where pocet_nabidek>0 and zverejneno>='2016'"))
vitezove=[[JM.get(r[1],r[0])]+list(r[1:]) for r in q("""select max(dodavatel),dodavatel_ico,count(*),round(sum(cena_bez_dph)),round(avg(pocet_nabidek),1),sum(pocet_nabidek=1)
 from zakazky where dodavatel is not null and dodavatel_ico not in ('0000000','') and zverejneno>='2016' group by dodavatel_ico order by 4 desc limit 20""")]
ucast=[[JM.get(r[1],r[0])]+list(r[1:]) for r in q("""select max(n.nazev),n.ico,count(*),sum(z.dodavatel_ico=n.ico) from zakazky_nabidky n join zakazky z using(zakazka_id)
 where z.zverejneno>='2016' and n.ico is not null group by n.ico order by 3 desc limit 20""")]
tot=q("select count(*),sum(pocet_nabidek>0),round(avg(case when pocet_nabidek>0 then pocet_nabidek end),2),round(100.0*sum(pocet_nabidek=1)/sum(pocet_nabidek>0),1),sum(stav like '%zruš%') from zakazky where zverejneno>='2016'")[0]
zak={'roky':roky,'po_rocich':rz,'postupy':postupy,'rozlozeni':[rozlozeni[i] for i in range(1,7)],'vitezove':vitezove,'ucastnici':ucast,
     'celkem':tot[0],'s_nabidkami':tot[1],'prumer_nabidek':tot[2],'jedna_nabidka_pct':tot[3],'zruseno':tot[4]}
sm=json.load(open('analyza/smlouvy_analyza.json'))
json.dump({'smlouvy':sm,'zakazky':zak},open('analyza/smlouvy_zakazky.json','w'),ensure_ascii=False,indent=1)
# data pro web
TYPY=[r[0] for r in q('select typ from smlouvy group by typ order by count(*) desc')]
seznam=[[int(url.rsplit('/',1)[1]),zv,pr[:120],TYPY.index(t),round(h) if h else None,(n or '')[:60]] for url,zv,pr,t,h,n in q("""select m.url,m.zverejneno,m.predmet,m.typ,m.hodnota_odhad_bez_dph,
 (select nazev from smlouvy_strany s where s.smlouva_id=m.smlouva_id order by poradi limit 1) from smlouvy m order by zverejneno desc""")]
json.dump({'typy':TYPY,'s':seznam},open('web/data/smlouvy_seznam.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump({'smlouvy':sm,'zakazky':zak},open('web/data/smlouvy.json','w'),ensure_ascii=False,separators=(',',':'))
print(json.dumps(zak,ensure_ascii=False)[:3000])
