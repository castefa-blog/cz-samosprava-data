"""Uloží jmenovité hlasování ZMO do databáze olomouc_zasedani.sqlite.

Tabulky:
  zastupitele(zastupitel_id, jmeno, prvni_hlasovani, posledni_hlasovani, strany, pocet_hlasu)
  hlasovani(hlasovani_id, zasedani_id, cislo_hlasovani, datum, cas, bod_cislo, bod_nazev, vysledek, neplatne,
            zkusebni, pro, proti, zdrzel, nehlasoval, pritomno_v_datech, kontrola_ok, poradi_bodu)
  hlasy(hlasovani_id, zastupitel_id, strana, hlas)
Použití: python3 hlasovani_db.py <parsed_dir> <db>
"""
import json, re, sqlite3, sys, collections, unicodedata

src, db = sys.argv[1], sys.argv[2]
H = [json.loads(l) for l in open(f"{src}/hlasovani.jsonl")]
V = [json.loads(l) for l in open(f"{src}/hlasy.jsonl")]

# --- úklid: rozdělené slovo „nepřítomen“ přilepené ke jménu
for v in V:
    t = v["klic"].split()
    if "nepřít" in t:
        t.remove("nepřít"); v["klic"] = " ".join(t); v["hlas"] = "nepřítomen"
        v["jmeno_raw"] = " ".join(x for x in v["jmeno_raw"].split() if x.lower() != "nepřít")

# --- sloučení neúplných klíčů (iniciály, useknutá jména) do úplných
cnt = collections.Counter(v["klic"] for v in V)
keys = sorted(cnt, key=lambda k: -cnt[k])
merge = {}
for k in keys:
    t = k.split()
    cands = [k2 for k2 in keys if k2 != k and cnt[k2] > cnt[k] and len(k2.split()) >= len(t)
             and all(any(x.startswith(y) for x in k2.split()) for y in t)]
    if len(cands) == 1 or (cands and cnt[cands[0]] > 10 * cnt[k]):
        merge[k] = cands[0]
def lev(a, b):
    if abs(len(a) - len(b)) > 2: return 9
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]
strana_k = collections.defaultdict(collections.Counter)
for v in V: strana_k[v["klic"]][v["strana"]] += 1
for k in keys:
    if k in merge: continue
    for k2 in keys:
        if k2 == k or k2 in merge or cnt[k2] < cnt[k]: continue
        if lev(k, k2) <= 2 and strana_k[k].most_common(1)[0][0] == strana_k[k2].most_common(1)[0][0]:
            merge[k] = k2; break
for v in V:
    while v["klic"] in merge:
        v["klic"] = merge[v["klic"]]

# --- zobrazované jméno „Jméno Příjmení“: křestní jména poznáme z formátů, kde je pořadí jméno–příjmení
H_by = {(h["zasedani_id"], h["cislo_hlasovani"]): h for h in H}
krestni = collections.Counter(); prijmeni = collections.Counter()
for v in V:
    h = H_by[(v["zasedani_id"], v["cislo_hlasovani"])]
    rok = int(h["datum"][:4]) if h.get("datum") else int(v["zasedani_id"][4:8])
    t = v["jmeno_raw"].split()
    if not t: continue
    if h["format"] == "klubovy" or rok <= 2013 or rok >= 2019:
        krestni[t[0]] += 1; prijmeni[t[-1]] += 1
    else:
        prijmeni[t[0]] += 1; krestni[t[-1]] += 1
jm_var = collections.defaultdict(collections.Counter)
for v in V:
    jm_var[v["klic"]][v["jmeno_raw"]] += 1


def zobraz(k):
    raw = jm_var[k].most_common(1)[0][0].split()
    if len(raw) >= 2:
        sk_prvni = krestni[raw[0]] - prijmeni[raw[0]]
        sk_posl = krestni[raw[-1]] - prijmeni[raw[-1]]
        if sk_posl > sk_prvni or (raw[0].endswith("ová") and not raw[-1].endswith("ová")):
            raw = [raw[-1]] + raw[:-1]
    return " ".join(raw)


con = sqlite3.connect(db)
con.executescript("""
DROP TABLE IF EXISTS hlasy; DROP TABLE IF EXISTS hlasovani; DROP TABLE IF EXISTS zastupitele;
DROP VIEW IF EXISTS v_hlasy;
CREATE TABLE zastupitele(zastupitel_id INTEGER PRIMARY KEY, jmeno TEXT, klic TEXT, prvni_hlasovani TEXT,
  posledni_hlasovani TEXT, strany TEXT, pocet_hlasu INTEGER);
CREATE TABLE hlasovani(hlasovani_id INTEGER PRIMARY KEY, zasedani_id TEXT REFERENCES zasedani(zasedani_id),
  cislo_hlasovani INTEGER, datum TEXT, cas TEXT, bod_cislo TEXT, bod_nazev TEXT, poradi_bodu INTEGER,
  vysledek TEXT, neplatne INTEGER, zkusebni INTEGER, pro INTEGER, proti INTEGER, zdrzel INTEGER,
  nehlasoval INTEGER, kontrola_ok INTEGER);
CREATE TABLE hlasy(hlasovani_id INTEGER REFERENCES hlasovani(hlasovani_id),
  zastupitel_id INTEGER REFERENCES zastupitele(zastupitel_id), strana TEXT, hlas TEXT);
""")
# napojení na body programu: číslo bodu v hlasování = číslo bodu v programu ZMO
body = collections.defaultdict(dict)
for zid, por, cb in con.execute("SELECT zasedani_id, poradi, cislo_bodu FROM body_programu WHERE zasedani_id LIKE 'ZMO-%'"):
    body[zid].setdefault(cb.lstrip("0").split(".")[0], por)
zasedani = {r[0] for r in con.execute("SELECT zasedani_id FROM zasedani")}
zmo_data = sorted(r[0] for r in con.execute("SELECT datum FROM zasedani WHERE organ='ZMO' AND stav='konané'"))
from datetime import date as _d
def najdi_zasedani(zid):
    if zid in zasedani: return zid
    d0 = _d.fromisoformat(zid[4:14]); best = min(zmo_data, key=lambda x: abs((_d.fromisoformat(x) - d0).days))
    return f"ZMO-{best}" if abs((_d.fromisoformat(best) - d0).days) <= 7 else zid
for h in H:
    h["zasedani_id_puv"] = h["zasedani_id"]; h["zasedani_id"] = najdi_zasedani(h["zasedani_id"])
    if not h.get("datum"): h["datum"] = h["zasedani_id_puv"][4:14]
H_by = {(h["zasedani_id"], h["cislo_hlasovani"]): h for h in H}
for v in V:
    v["zasedani_id"] = najdi_zasedani(v["zasedani_id"])
    v["strana"] = re.sub(r"\s*-\s*", "-", v["strana"]).strip()

zid_map = {}
for k in cnt:
    pass
klice = sorted({v["klic"] for v in V})
for i, k in enumerate(klice, 1):
    zid_map[k] = i
hid = {}
for i, h in enumerate(sorted(H, key=lambda h: (h["datum"], h["zasedani_id"], h["cislo_hlasovani"])), 1):
    hid[(h["zasedani_id"], h["cislo_hlasovani"])] = i
    bc = (h["bod_cislo"] or "").split(".")[0]
    con.execute("INSERT INTO hlasovani VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
        i, h["zasedani_id"] if h["zasedani_id"] in zasedani else h["zasedani_id"], h["cislo_hlasovani"], h["datum"],
        h["cas"], h["bod_cislo"], h["bod_nazev"], body[h["zasedani_id"]].get(bc), h["vysledek"], h.get("neplatne", 0),
        h.get("zkusebni", 0), h.get("pro"), h.get("proti"), h.get("zdrzel"), h.get("nehlasoval"), h["kontrola_ok"]))
con.executemany("INSERT INTO hlasy VALUES(?,?,?,?)", [
    (hid[(v["zasedani_id"], v["cislo_hlasovani"])], zid_map[v["klic"]], v["strana"], v["hlas"]) for v in V])
info = collections.defaultdict(lambda: {"d": [], "s": collections.Counter()})
for v in V:
    d = H_by[(v["zasedani_id"], v["cislo_hlasovani"])]["datum"]
    info[v["klic"]]["d"].append(d); info[v["klic"]]["s"][v["strana"]] += 1
con.executemany("INSERT INTO zastupitele VALUES(?,?,?,?,?,?,?)", [
    (zid_map[k], zobraz(k), k, min(info[k]["d"]), max(info[k]["d"]),
     "; ".join(s for s, _ in info[k]["s"].most_common()), sum(info[k]["s"].values())) for k in klice])
con.executescript("""
CREATE INDEX ix_hlasy_h ON hlasy(hlasovani_id); CREATE INDEX ix_hlasy_z ON hlasy(zastupitel_id);
CREATE VIEW v_hlasy AS
  SELECT h.hlasovani_id, h.zasedani_id, z.volebni_obdobi, h.datum, h.bod_cislo, h.bod_nazev, h.vysledek, h.zkusebni,
         s.zastupitel_id, p.jmeno, s.strana, s.hlas
  FROM hlasy s JOIN hlasovani h USING(hlasovani_id) JOIN zastupitele p USING(zastupitel_id)
  LEFT JOIN zasedani z ON z.zasedani_id = h.zasedani_id;
""")
con.commit()
print("zastupitelů:", len(klice), "hlasování:", len(H), "hlasů:", len(V),
      "napojeno na body programu:", con.execute("SELECT COUNT(*) FROM hlasovani WHERE poradi_bodu IS NOT NULL").fetchone()[0])
