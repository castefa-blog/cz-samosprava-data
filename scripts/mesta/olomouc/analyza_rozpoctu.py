"""Analýza rozpočtu Olomouce z MONITORu MF (2010–2025, 2026 do října) a srovnání s krajskými městy.
Vstup: monitor_raw.json (stažené přes rozhraní monitor.statnipokladna.gov.cz/api)
Výstup: rozpocet_analyza.json + tabulky v SQLite (rozpocet_roky, rozpocet_odvetvi, rozpocet_mesta)
Použití: python3 analyza_rozpoctu.py monitor_raw.json <db> <vystup.json>
"""
import json, sys, sqlite3, collections

R = json.load(open(sys.argv[1])); db = sys.argv[2]; out = sys.argv[3]
O = R["olomouc"]
ROKY = [f"{y:02d}12" for y in range(10, 26)]
M = lambda x: round(x / 1e6, 1)

# oblasti výdajů podle paragrafů rozpočtové skladby (4místné kódy, prefixy)
OBLASTI = [
    ("MHD a dopravní obslužnost", ["2221", "2292", "2293", "2294", "2295", "2242", "2251"]),
    ("Silnice", ["2212"]),
    ("Chodníky, parkoviště a ostatní komunikace", ["2219", "2223", "2229", "2271", "2299"]),
    ("Školy a školky", ["31", "32"]),
    ("Kultura", ["33"]),
    ("Sport a volný čas", ["34"]),
    ("Zdravotnictví", ["35"]),
    ("Bydlení", ["3612", "3613"]),
    ("Veřejné osvětlení, sítě a územní rozvoj", ["3631", "3632", "3633", "3634", "3635", "3636", "3639"]),
    ("Zeleň a ochrana přírody", ["374", "375", "376", "377", "378", "379"]),
    ("Odpady a čistota", ["372", "371", "373"]),
    ("Voda a kanalizace", ["23"]),
    ("Sociální služby", ["41", "42", "43", "44"]),
    ("Bezpečnost (městská policie, hasiči)", ["52", "53", "54", "55"]),
    ("Správa města a samospráva", ["61", "62"]),
    ("Finanční operace a ostatní", ["63", "64"]),
    ("Hospodářství, obchod, zemědělství", ["10", "21", "24", "25", "26", "27", "28", "29"]),
]


def oblast(kod):
    for nazev, pref in OBLASTI:
        if any(kod.startswith(p) for p in pref):
            return nazev
    return "Ostatní"


def sektory(odv):
    agg = collections.defaultdict(lambda: [0, 0, 0])
    for kod, nazev, a, c, r, d in odv:
        if d == 4 and len(kod) == 4:
            o = oblast(kod)
            agg[o][0] += a; agg[o][1] += c; agg[o][2] += r
    return agg


def druh(rows, kod):
    for k, n, a, c, r, d in rows:
        if k == kod: return a, c, r
    return 0, 0, 0


roky = []
for p in ROKY + ["2610"]:
    d = O.get(p)
    if not d or not d["roz"]: continue
    u = d["uk"] or {}
    g = lambda k: (u.get(k) or [None])[0]
    kap = druh(d["druhV"], "6"); bez = druh(d["druhV"], "5")
    roky.append(dict(
        obdobi=p, rok=2000 + int(p[:2]), cely_rok=p.endswith("12"),
        prijmy_schvaleny=M(d["roz"]["incomes"]["approved"]), prijmy_po_zmenach=M(d["roz"]["incomes"]["afterChanges"]),
        prijmy_skutecnost=M(d["roz"]["incomes"]["reality"]),
        vydaje_schvaleny=M(d["roz"]["outgoings"]["approved"]), vydaje_po_zmenach=M(d["roz"]["outgoings"]["afterChanges"]),
        vydaje_skutecnost=M(d["roz"]["outgoings"]["reality"]),
        kapitalove_schvaleny=M(kap[0]), kapitalove_po_zmenach=M(kap[1]), kapitalove_skutecnost=M(kap[2]),
        bezne_skutecnost=M(bez[2]),
        dluh=M(g("dluh_celkem") or g("dluh") or 0) if (g("dluh_celkem") or g("dluh")) is not None else None,
        dluhova_sluzba=M(g("dluhova_sluzba")) if g("dluhova_sluzba") is not None else None,
        uspory=M(g("stav_bu_celkem")) if g("stav_bu_celkem") is not None else None,
        danove_prijmy=M(g("danove_prijmy_kons")) if g("danove_prijmy_kons") is not None else None,
        provozni_saldo=M(g("provozni_saldo")) if g("provozni_saldo") is not None else None,
        obyvatele=g("obyvatele")))
for r in roky:
    if not r["cely_rok"]:
        for k in ("dluh", "uspory", "dluhova_sluzba"):
            if not r[k]: r[k] = None
    r["plneni_vydaju_pct"] = round(100 * r["vydaje_skutecnost"] / r["vydaje_po_zmenach"], 1) if r["vydaje_po_zmenach"] else None
    r["plneni_investic_pct"] = round(100 * r["kapitalove_skutecnost"] / r["kapitalove_po_zmenach"], 1) if r["kapitalove_po_zmenach"] else None
    r["investice_vs_schvaleny_pct"] = round(100 * r["kapitalove_skutecnost"] / r["kapitalove_schvaleny"], 1) if r["kapitalove_schvaleny"] else None
    r["prijmy_vs_schvaleny_pct"] = round(100 * r["prijmy_skutecnost"] / r["prijmy_schvaleny"], 1) if r["prijmy_schvaleny"] else None
    r["podil_investic_pct"] = round(100 * r["kapitalove_skutecnost"] / r["vydaje_skutecnost"], 1) if r["vydaje_skutecnost"] else None
    r["saldo_skutecnost"] = round(r["prijmy_skutecnost"] - r["vydaje_skutecnost"], 1)
    r["saldo_schvaleny"] = round(r["prijmy_schvaleny"] - r["vydaje_schvaleny"], 1)

# odvětví po letech (skutečnost)
odvetvi = {}
for p in ROKY + ["2610"]:
    d = O.get(p)
    if not d or not d["odv"]: continue
    odvetvi[p] = {k: [M(v[0]), M(v[1]), M(v[2])] for k, v in sektory(d["odv"]).items()}

# srovnání měst (2025, na obyvatele)
def mesto(nm, y):
    u = y["uk"] or {}; g = lambda k: (u.get(k) or [None])[0]
    ob = g("obyvatele") or 0
    if not ob or not y["roz"]: return None
    pc = lambda x: round(x / ob) if x is not None else None
    s = sektory(y["odv"]) if y.get("odv") else {}
    vyd = y["roz"]["outgoings"]["reality"]
    return dict(mesto=nm, obyvatele=ob, prijmy_na_ob=pc(y["roz"]["incomes"]["reality"]), vydaje_na_ob=pc(vyd),
                investice_na_ob=pc(g("kapitalove_vydaje_kons")), dluh_na_ob=pc(g("dluh_celkem") or g("dluh")),
                uspory_na_ob=pc(g("stav_bu_celkem")),
                podil_investic_pct=round(100 * (g("kapitalove_vydaje_kons") or 0) / vyd, 1) if vyd else None,
                plneni_vydaju_pct=round(100 * vyd / y["roz"]["outgoings"]["afterChanges"], 1) if y["roz"]["outgoings"]["afterChanges"] else None,
                sektory_pct={k: round(100 * v[2] / vyd, 1) for k, v in s.items()} if s else None)
mesta = [mesto("Olomouc", {"roz": O["2512"]["roz"], "uk": O["2512"]["uk"], "odv": O["2512"]["odv"]})]
for nm, d in R["peers"].items():
    m = mesto(nm, d["y"]["2512"])
    if m: mesta.append(m)
# dluh na obyvatele v čase (města)
dluh_cas = {}
for nm, d in [("Olomouc", {"y": {p: O[p] for p in O}})] + list(R["peers"].items()):
    dluh_cas[nm] = {}
    for p in ["1512", "1812", "2112", "2212", "2312", "2412", "2512"]:
        y = d["y"].get(p)
        if not y or not y.get("uk"): continue
        u = y["uk"]; ob = (u.get("obyvatele") or [None])[0]; dl = (u.get("dluh_celkem") or u.get("dluh") or [None])[0]
        if ob and dl is not None: dluh_cas[nm][p] = round(dl / ob)

res = dict(roky=roky, odvetvi=odvetvi, mesta=mesta, dluh_cas=dluh_cas, oblasti=[o for o, _ in OBLASTI] + ["Ostatní"])
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)

con = sqlite3.connect(db)
con.executescript("""DROP TABLE IF EXISTS rozpocet_roky; DROP TABLE IF EXISTS rozpocet_odvetvi; DROP TABLE IF EXISTS rozpocet_mesta;""")
cols = list(roky[0].keys())
con.execute(f"CREATE TABLE rozpocet_roky({', '.join(cols)})")
con.executemany(f"INSERT INTO rozpocet_roky VALUES({','.join('?' * len(cols))})", [tuple(r[c] for c in cols) for r in roky])
con.execute("CREATE TABLE rozpocet_odvetvi(obdobi TEXT, oblast TEXT, schvaleny_mil REAL, po_zmenach_mil REAL, skutecnost_mil REAL)")
con.executemany("INSERT INTO rozpocet_odvetvi VALUES(?,?,?,?,?)", [(p, k, *v) for p, d in odvetvi.items() for k, v in d.items()])
con.execute("CREATE TABLE rozpocet_mesta(mesto TEXT, obyvatele INTEGER, prijmy_na_ob INTEGER, vydaje_na_ob INTEGER, investice_na_ob INTEGER, dluh_na_ob INTEGER, uspory_na_ob INTEGER, podil_investic_pct REAL, plneni_vydaju_pct REAL)")
con.executemany("INSERT INTO rozpocet_mesta VALUES(?,?,?,?,?,?,?,?,?)", [(m["mesto"], m["obyvatele"], m["prijmy_na_ob"], m["vydaje_na_ob"], m["investice_na_ob"], m["dluh_na_ob"], m["uspory_na_ob"], m["podil_investic_pct"], m["plneni_vydaju_pct"]) for m in mesta])
con.commit()

print(f"{'rok':6}{'příjmy S/Z/R':>22}{'výdaje S/Z/R':>22}{'invest S/Z/R':>20}{'plnění inv%':>12}{'dluh':>8}{'úspory':>8}{'obyv':>8}")
for r in roky:
    print(f"{r['obdobi']:6}{r['prijmy_schvaleny']:>7.0f}{r['prijmy_po_zmenach']:>7.0f}{r['prijmy_skutecnost']:>8.0f}"
          f"{r['vydaje_schvaleny']:>7.0f}{r['vydaje_po_zmenach']:>7.0f}{r['vydaje_skutecnost']:>8.0f}"
          f"{r['kapitalove_schvaleny']:>6.0f}{r['kapitalove_po_zmenach']:>6.0f}{r['kapitalove_skutecnost']:>8.0f}"
          f"{str(r['plneni_investic_pct']):>12}{str(r['dluh']):>8}{str(r['uspory']):>8}{str(r['obyvatele']):>8}")
print("\nODVĚTVÍ 2025 (skutečnost, mil. Kč):", sorted(((k, v[2]) for k, v in odvetvi['2512'].items()), key=lambda x: -x[1]))
print("ODVĚTVÍ 2010:", sorted(((k, v[2]) for k, v in odvetvi['1012'].items()), key=lambda x: -x[1]))
print("\nMĚSTA 2025:")
for m in sorted(mesta, key=lambda m: -m["investice_na_ob"]):
    print(f"  {m['mesto']:18}{m['obyvatele']:>8}{m['vydaje_na_ob']:>8}{m['investice_na_ob']:>7}{m['dluh_na_ob']:>7}{m['uspory_na_ob']:>7}{m['podil_investic_pct']:>6}{m['plneni_vydaju_pct']:>6}")
