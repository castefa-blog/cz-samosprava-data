"""Analýza jmenovitého hlasování ZMO: jednomyslnost, soudržnost klubů, shoda mezi kluby,
docházka a odchylky zastupitelů od vlastního klubu, sporná témata.
Použití: python3 analyza_hlasovani.py <db> <vystupni_json>
"""
import sqlite3, sys, json, collections, itertools

db, out = sys.argv[1], sys.argv[2]
c = sqlite3.connect(db)
rows = c.execute("""SELECT h.hlasovani_id, z.volebni_obdobi, h.vysledek, s.zastupitel_id, s.strana, s.hlas,
                           COALESCE(b.tema,''), h.bod_nazev
                    FROM hlasy s JOIN hlasovani h USING(hlasovani_id) JOIN zasedani z ON z.zasedani_id=h.zasedani_id
                    LEFT JOIN body_programu b ON b.zasedani_id=h.zasedani_id AND b.poradi=h.poradi_bodu
                    WHERE h.zkusebni=0 AND h.neplatne=0""").fetchall()
PRITOMEN = {"pro", "proti", "zdržel se", "nehlasoval"}
votes = collections.defaultdict(list); meta = {}
for hid, obd, vys, zid, strana, hlas, tema, nazev in rows:
    votes[hid].append((zid, strana, hlas)); meta[hid] = (obd, vys, tema, nazev)

per_term = collections.defaultdict(lambda: collections.Counter())
coh = collections.defaultdict(lambda: [0.0, 0])           # (období, strana) -> součet AI, počet
pair = collections.defaultdict(lambda: [0, 0])            # (období, a, b) -> shoda, celkem
win = collections.defaultdict(lambda: [0, 0])             # (období, strana) -> na vítězné straně, celkem
ind = collections.defaultdict(lambda: collections.Counter())  # (zastupitel, období) -> počty
tema_spor = collections.defaultdict(lambda: [0, 0])
sporne = []

for hid, vs in votes.items():
    obd, vys, tema, nazev = meta[hid]
    pres = [v for v in vs if v[2] in PRITOMEN]
    Y = sum(v[2] == "pro" for v in pres); N = sum(v[2] == "proti" for v in pres); A = sum(v[2] == "zdržel se" for v in pres)
    if Y + N + A == 0: continue
    pt = per_term[obd]; pt["hlasovani"] += 1
    jednomysl = (N == 0 and A == 0); pt["jednomyslne"] += jednomysl
    pt["neprijato"] += (vys == "nepřijat")
    spor = (N + A) >= 0.25 * (Y + N + A)
    pt["sporne"] += spor
    tema_spor[(obd, tema or "Bez napojení")][0] += spor; tema_spor[(obd, tema or "Bez napojení")][1] += 1
    if spor and vys: sporne.append((obd, hid, nazev, Y, N, A, vys))
    # klubové pozice
    pos = {}
    by_party = collections.defaultdict(list)
    for zid, s, h in pres: by_party[s].append(h)
    for s, hs in by_party.items():
        if len(hs) < 2: continue
        y, n, a = hs.count("pro"), hs.count("proti"), hs.count("zdržel se")
        t = y + n + a
        if t == 0: continue
        m = max(y, n, a); coh[(obd, s)][0] += (m - 0.5 * (t - m)) / t; coh[(obd, s)][1] += 1
        pos[s] = "pro" if y > t / 2 else "ne"
        win[(obd, s)][1] += 1
        win[(obd, s)][0] += (pos[s] == "pro") == (vys == "přijat")
    for a_, b_ in itertools.combinations(sorted(pos), 2):
        pair[(obd, a_, b_)][0] += pos[a_] == pos[b_]; pair[(obd, a_, b_)][1] += 1
    # jednotlivci
    for zid, s, h in vs:
        k = ind[(zid, obd)]; k["celkem"] += 1; k[h] += 1; k["strana:" + s] += 1
        if h in ("pro", "proti", "zdržel se") and s in pos:
            k["s_klubem"] += ((h == "pro") == (pos[s] == "pro")); k["hlasoval_v_klubu"] += 1

jmena = dict(c.execute("SELECT zastupitel_id, jmeno FROM zastupitele"))
res = {"obdobi": {}, "soudrznost": {}, "shoda": {}, "vitezna_strana": {}, "zastupitele": [], "temata": {}}
for obd, pt in sorted(per_term.items()):
    n = pt["hlasovani"]
    res["obdobi"][obd] = dict(hlasovani=n, jednomyslne_pct=round(100 * pt["jednomyslne"] / n, 1),
                              sporne_pct=round(100 * pt["sporne"] / n, 1), neprijato=pt["neprijato"])
for (obd, s), (ai, n) in coh.items():
    if n >= 30: res["soudrznost"].setdefault(obd, {})[s] = round(100 * ai / n, 1)
for (obd, s), (w, n) in win.items():
    if n >= 30: res["vitezna_strana"].setdefault(obd, {})[s] = round(100 * w / n, 1)
for (obd, a_, b_), (sh, n) in pair.items():
    if n >= 30: res["shoda"].setdefault(obd, []).append([a_, b_, round(100 * sh / n, 1), n])
for (zid, obd), k in ind.items():
    if k["celkem"] < 40: continue
    nep = k["omluven"] + k["nepřítomen"] + k["nepřihlášen"]
    strana = max((x for x in k if x.startswith("strana:")), key=lambda x: k[x])[7:]
    res["zastupitele"].append(dict(id=zid, jmeno=jmena[zid], obdobi=obd, strana=strana, hlasovani=k["celkem"],
        nepritomen_pct=round(100 * nep / k["celkem"], 1), nehlasoval_pct=round(100 * k["nehlasoval"] / k["celkem"], 1),
        pro_pct=round(100 * k["pro"] / k["celkem"], 1),
        s_klubem_pct=round(100 * k["s_klubem"] / k["hlasoval_v_klubu"], 1) if k["hlasoval_v_klubu"] else None))
for (obd, t), (sp, n) in tema_spor.items():
    if n >= 15: res["temata"].setdefault(obd, {})[t] = [round(100 * sp / n, 1), n]
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)

# souhrn na obrazovku
print("OBDOBÍ"); [print(" ", o, v) for o, v in res["obdobi"].items()]
for o in ["2014–2018", "2018–2022", "2022–2026"]:
    print("\nSOUDRŽNOST", o, sorted(res["soudrznost"].get(o, {}).items(), key=lambda x: -x[1]))
    print("NA VÍTĚZNÉ STRANĚ", o, sorted(res["vitezna_strana"].get(o, {}).items(), key=lambda x: -x[1]))
    sh = sorted(res["shoda"].get(o, []), key=lambda x: -x[2]); print("SHODA nejvyšší", sh[:5]); print("SHODA nejnižší", sh[-4:])
    print("TÉMATA sporná %", sorted(res["temata"].get(o, {}).items(), key=lambda x: -x[1][0])[:6])
z = [x for x in res["zastupitele"] if x["obdobi"] == "2022–2026"]
print("\nNEJVYŠŠÍ NEPŘÍTOMNOST 2022–2026", sorted(((x["jmeno"], x["strana"], x["nepritomen_pct"]) for x in z), key=lambda x: -x[2])[:6])
print("NEJČASTĚJI PROTI KLUBU 2022–2026", sorted(((x["jmeno"], x["strana"], x["s_klubem_pct"]) for x in z if x["s_klubem_pct"] is not None), key=lambda x: x[2])[:6])
