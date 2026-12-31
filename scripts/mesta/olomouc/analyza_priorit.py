"""Porovnání priorit občanů s tím, kolik prostoru dostávají na zasedáních ZMO a RMO.

Použití: python3 analyza_priorit.py out/olomouc_zasedani.sqlite analyza
"""
import sys, sqlite3, json, re, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from priorities import COMPILED, HOUSING_SUPPLY, ROUTINE, match

db, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(exist_ok=True)
c = sqlite3.connect(db)
radky = list(c.execute("""SELECT zasedani_id, organ, volebni_obdobi, datum, rok, nazev FROM v_body
                          WHERE datum >= '2003-01-01' AND datum <= '2026-12-03'"""))
OBDOBI = ["2002–2006", "2006–2010", "2010–2014", "2014–2018", "2018–2022", "2022–2026"]
priority = [n for n, _, _ in COMPILED]
pruzkum = {n: s for n, s, _ in COMPILED}
VZ = re.compile(r"veřejn\w* zakázk|\bvz\b|\bvz ?\d", re.I)

celkem = collections.Counter(); celkem_podst = 0
poc = collections.Counter(); poc_podst = collections.Counter(); poc_zmo = collections.Counter()
poc_vz = collections.Counter(); za_obdobi = collections.Counter(); obdobi_celkem = collections.Counter()
za_rok = collections.Counter()
for _, organ, obd, datum, rok, nazev in radky:
    rutina = bool(ROUTINE.search(nazev))
    celkem[organ] += 1; obdobi_celkem[obd] += 1
    celkem_podst += not rutina
    for p in match(nazev):
        poc[p] += 1; poc_podst[p] += not rutina; poc_zmo[p] += organ == "ZMO"
        poc_vz[p] += bool(VZ.search(nazev)); za_obdobi[(p, obd)] += 1; za_rok[(p, rok)] += 1
N = sum(celkem.values())
pct = lambda a, b: round(a / b * 100, 1) if b else 0

souhrn = [dict(priorita=p, podil_respondentu=pruzkum[p], pocet_bodu=poc[p], podil_agendy=pct(poc[p], N),
               podil_bez_rutiny=pct(poc_podst[p], celkem_podst), rutinni_pct=round(pct(poc[p] - poc_podst[p], poc[p])),
               bodu_zmo=poc_zmo[p], zakazky_pct=round(pct(poc_vz[p], poc[p])),
               **{f"podil_{o}": pct(za_obdobi[(p, o)], obdobi_celkem[o]) for o in OBDOBI[-3:]})
          for p in priority]
trend = {p: {o: pct(za_obdobi[(p, o)], obdobi_celkem[o]) for o in OBDOBI} for p in priority}
rocne = {p: {r: za_rok[(p, r)] for r in range(2003, 2027)} for p in priority}

# Bydlení: nová výstavba / bytová politika vs. správa stávajícího fondu
bydleni = collections.defaultdict(lambda: {"vystavba_a_politika": 0, "sprava_fondu": 0})
for *_, obd, datum, rok, nazev in radky:
    if "Bydlení" in match(nazev):
        nove = HOUSING_SUPPLY.search(nazev) and not re.search(r"městské bytové domy|energetick", nazev, re.I)
        bydleni[obd]["vystavba_a_politika" if nove else "sprava_fondu"] += 1

# Případové studie: počet bodů ročně
PRIPADY = {
    "Parkovací politika a zóny": r"parkovací politik|zón\w* placeného parkování|placené parkování|parkovací zón|p\+r|parkovací dům",
    "Multifunkční / hokejová hala": r"multifunkční hal|hokejov\w* hal|zimní stadion|ledov\w* ploch|malá hala|malé haly",
    "Tramvajové tratě (Nové Sady, Povel, Slavonín…)": r"tramvajov\w* trať|tramvajové trati|tramvaj\w* .*nové sady|povel",
    "Tržnice": r"tržnic",
    "Kapacity škol a školek": r"kapacit\w* .*(škol|mš)|síť\w* mateřských|navýšení kapacity|přístavb\w* .*(škol|mš)|nov\w* (mš|mateřsk)",
    "Petice": r"petic",
}
pripady = {}
for k, rx in PRIPADY.items():
    r = re.compile(rx, re.I)
    pr = collections.Counter(rok for *_, rok, nazev in radky if r.search(nazev))
    pripady[k] = {rok: pr.get(rok, 0) for rok in range(2003, 2027)}
petice = [(datum, organ, nazev) for _, organ, _, datum, _, nazev in radky if re.search(r"petic", nazev, re.I)]

json.dump(dict(souhrn=souhrn, trend_podle_obdobi=trend, pocty_rocne=rocne, bydleni=dict(bydleni),
               pripadove_studie=pripady, petice=petice,
               celkem=dict(bodu=N, podle_organu=dict(celkem), bez_rutiny=celkem_podst, podle_obdobi=dict(obdobi_celkem))),
          open(out / "analyza_priorit.json", "w"), ensure_ascii=False, indent=1)

print(f"analyzováno bodů: {N} {dict(celkem)}, bez rutiny: {celkem_podst}")
print(f"{'priorita':32} {'průzk%':>6} {'bodů':>5} {'podíl':>6} {'b.rut':>6} {'rut%':>5} {'ZMO':>4} {'VZ%':>4} {'14-18':>6} {'18-22':>6} {'22-26':>6}")
for s in sorted(souhrn, key=lambda s: -(s["podil_respondentu"] or 0)):
    print(f"{s['priorita']:32} {str(s['podil_respondentu']):>6} {s['pocet_bodu']:>5} {s['podil_agendy']:>6} "
          f"{s['podil_bez_rutiny']:>6} {s['rutinni_pct']:>5} {s['bodu_zmo']:>4} {s['zakazky_pct']:>4} "
          f"{s['podil_2014–2018']:>6} {s['podil_2018–2022']:>6} {s['podil_2022–2026']:>6}")
print("\nbydlení podle období:", dict(bydleni))
for k, v in pripady.items():
    print(k, {r: n for r, n in v.items() if n})
print("\npetic celkem:", len(petice))
