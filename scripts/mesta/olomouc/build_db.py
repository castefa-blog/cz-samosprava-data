"""Sestavení databáze zasedání Zastupitelstva (ZMO) a Rady (RMO) města Olomouce.

Vstupy (raw/):
  zmo_index_rows.json, rmo_index_a_rows.json, rmo_index_b_rows.json  – přehledové tabulky zasedání
  agenda.json – {cesta_programu: {h1, rows}} stažené ze stránky programu každého zasedání
Výstupy (out/):
  olomouc_zasedani.sqlite, zasedani.csv, dokumenty.csv, body_programu.csv, body_priority.csv, priority_obcanu.csv

Použití: python3 build_db.py raw out
"""
import csv, json, re, sqlite3, sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from topics import classify, is_procurement
from priorities import COMPILED, ROUTINE, match

RAW = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(exist_ok=True)
DNES = date(2026, 12, 3)
REPO = "https://olomouc.eu/administrace/repository/gallery/articles/"
ZMO_BOD = "https://www.olomouc.eu/samosprava/zastupitelstvo-mesta/zasedani-zastupitelstva/materialy/usneseni/"
NAZEV_ORGANU = {"ZMO": "Zastupitelstvo města Olomouce", "RMO": "Rada města Olomouce"}
TYPY_DOKUMENTU = {"usnesení": "usneseni", "hlasování": "hlasovani", "zápis": "zapis",
                  "záznam jednání": "zaznam", "program a materiály": "program",
                  "program": "program_pdf", "program a materiály ke stažení": "materialy_zip",
                  "dodatek usnesení": "dodatek_usneseni"}
DNY = ["po", "út", "st", "čt", "pá", "so", "ne"]


def odkazy(bunka):
    """'popisek|url ; popisek|url' -> [(popisek, url)]"""
    vysl = []
    for cast in bunka.split(" ; "):
        if "|" in cast:
            pop, url = cast.rsplit("|", 1)
            vysl.append((pop.strip(), url.replace("@", REPO, 1) if url.startswith("@") else url))
    return vysl


def nacti_prehled(organ, soubory):
    radky = []
    for f in soubory:
        radky += json.load(open(RAW / f))
    zasedani = []
    for r in radky:
        if isinstance(r[0], int):          # export ZMO měl na začátku počet buněk
            r = r[1:]
        cislo, kdy, prog, dok, pozn = (r + [""] * 5)[:5]
        m = re.match(r"(\d+)\.(\d+)\.(\d{4})(?:\s+(\d+:\d+))?", kdy)
        d = date(int(m[3]), int(m[2]), int(m[1]))
        zruseno = "ZRUŠ" in pozn.upper()
        z = dict(organ=organ, cislo=int(cislo.rstrip(".")) if cislo.rstrip(".").isdigit() else None,
                 datum=d.isoformat(), cas=m[4] or "", poznamka="" if pozn == "–" else pozn,
                 stav="zrušené" if zruseno else "plánované" if d > DNES else "konané", dok=[])
        for pop, url in odkazy(prog) + odkazy(dok):
            z["dok"].append((TYPY_DOKUMENTU.get(pop.lower(), pop.lower()), pop, url))
        if "není v el. podobě" in dok:
            z["poznamka"] = (z["poznamka"] + "; " if z["poznamka"] else "") + "hlasování není v el. podobě"
        zasedani.append(z)
    return zasedani


def prirad_obdobi(zasedani, hranice):
    """Volební období začíná ustavujícím zasedáním ZMO (zasedání č. 1 po volbách);
    odcházející rada úřaduje až do něj."""
    for z in zasedani:
        minule = [h for h in hranice if h <= z["datum"]]
        zac = minule[-1][:4] if minule else "1994"
        z["obdobi"] = f"{zac}–{int(zac) + 4}"
    return sorted(zasedani, key=lambda z: (z["datum"], z["cislo"] or 0))


def main():
    zmo = nacti_prehled("ZMO", ["zmo_index_rows.json"])
    hranice = sorted(z["datum"] for z in zmo if z["cislo"] == 1)
    zmo = prirad_obdobi(zmo, hranice)
    rmo = prirad_obdobi(nacti_prehled("RMO", ["rmo_index_a_rows.json", "rmo_index_b_rows.json"]), hranice)
    programy = json.load(open(RAW / "agenda.json"))

    db = OUT / "olomouc_zasedani.sqlite"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript("""
    CREATE TABLE zasedani(
      zasedani_id TEXT PRIMARY KEY, organ TEXT, organ_nazev TEXT, volebni_obdobi TEXT,
      cislo_zasedani INTEGER, datum TEXT, rok INTEGER, den_v_tydnu TEXT, cas TEXT, stav TEXT,
      program_url TEXT, verze_programu TEXT, usneseni_url TEXT, hlasovani_url TEXT,
      zapis_url TEXT, zaznam_url TEXT, pocet_dokumentu INTEGER, pocet_bodu INTEGER, poznamka TEXT);
    CREATE TABLE dokumenty(zasedani_id TEXT REFERENCES zasedani(zasedani_id),
      typ_dokumentu TEXT, popisek TEXT, url TEXT);
    CREATE TABLE body_programu(zasedani_id TEXT REFERENCES zasedani(zasedani_id),
      poradi INTEGER, cislo_bodu TEXT, nazev TEXT, cislo_usneseni TEXT, tema TEXT,
      verejna_zakazka INTEGER, rutinni INTEGER, detail_url TEXT);
    CREATE TABLE priority_obcanu(priorita TEXT PRIMARY KEY, podil_respondentu_2023 REAL, poznamka TEXT);
    CREATE TABLE body_priority(zasedani_id TEXT, poradi INTEGER, priorita TEXT REFERENCES priority_obcanu(priorita));
    """)
    con.executemany("INSERT INTO priority_obcanu VALUES(?,?,?)", [
        (n, s, "Podíl respondentů průzkumu spokojenosti 2023 (n = 1 221), kteří oblast uvedli jako problém"
               if s is not None else "Není kategorií otevřené otázky; mezi nejdůležitějšími oblastmi kvality života")
        for n, s, _ in COMPILED])
    videno = set()
    for z in zmo + rmo:
        zid = f"{z['organ']}-{z['datum']}"
        if zid in videno:                    # dvě zasedání v jeden den -> přípona
            zid = f"{zid}-{z['cislo'] or 'x'}"
        videno.add(zid)
        d = {t: u for t, _, u in z["dok"]}
        program_url = d.get("program", "")
        verze = ("upravene" if program_url.endswith("/upravene") else
                 "neupravene" if program_url.endswith("/neupravene") else "")
        body, prio = [], []
        if program_url:
            a = programy.get(re.sub(r"^https?://(www\.)?olomouc\.eu", "", program_url))
            for i, r in enumerate((a or {}).get("rows") or [], 1):
                if z["organ"] == "ZMO" and len(r) >= 3:
                    cislo_bodu, t, usn = r[0].rstrip("."), r[1], r[2]
                else:
                    cislo_bodu, t, usn = r[0], r[1] if len(r) > 1 else "", r[0]
                nazev, url = t.rsplit("|", 1) if "|" in t else (t, "")
                nazev = nazev.strip()
                if url.startswith("~"):
                    url = ZMO_BOD + url[1:]
                body.append((zid, i, cislo_bodu, nazev, usn, classify(nazev),
                             int(is_procurement(nazev)), int(bool(ROUTINE.search(nazev))), url))
                prio += [(zid, i, p) for p in match(nazev)]
        con.executemany("INSERT INTO body_programu VALUES(?,?,?,?,?,?,?,?,?)", body)
        con.executemany("INSERT INTO body_priority VALUES(?,?,?)", prio)
        con.executemany("INSERT INTO dokumenty VALUES(?,?,?,?)", [(zid, t, p, u) for t, p, u in z["dok"]])
        dd = date.fromisoformat(z["datum"])
        con.execute("INSERT INTO zasedani VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            zid, z["organ"], NAZEV_ORGANU[z["organ"]], z["obdobi"], z["cislo"], z["datum"],
            dd.year, DNY[dd.weekday()], z["cas"], z["stav"], program_url, verze,
            d.get("usneseni", ""), d.get("hlasovani", ""), d.get("zapis", ""), d.get("zaznam", ""),
            len(z["dok"]), len(body) if program_url else None, z["poznamka"]))
    con.executescript("""
    CREATE INDEX ix_body_zasedani ON body_programu(zasedani_id);
    CREATE INDEX ix_body_tema ON body_programu(tema);
    CREATE INDEX ix_dok_zasedani ON dokumenty(zasedani_id);
    CREATE INDEX ix_prio ON body_priority(zasedani_id, poradi);
    CREATE VIEW v_body AS
      SELECT z.organ, z.volebni_obdobi, z.datum, z.rok, z.cislo_zasedani, b.*
      FROM body_programu b JOIN zasedani z USING(zasedani_id);
    CREATE VIEW v_temata_podle_roku AS
      SELECT organ, rok, tema, COUNT(*) pocet FROM v_body GROUP BY 1,2,3;
    CREATE VIEW v_priority_podle_obdobi AS
      SELECT z.volebni_obdobi, p.priorita, COUNT(*) pocet_bodu,
             ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM v_body v WHERE v.volebni_obdobi = z.volebni_obdobi), 2) podil_pct
      FROM body_priority p JOIN zasedani z USING(zasedani_id)
      WHERE z.stav = 'konané' GROUP BY 1,2;
    """)
    con.commit()
    for t in ("zasedani", "dokumenty", "body_programu", "body_priority", "priority_obcanu"):
        cur = con.execute(f"SELECT * FROM {t} ORDER BY 1")
        with open(OUT / f"{t}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow([c[0] for c in cur.description]); w.writerows(cur)
        print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])


if __name__ == "__main__":
    main()
