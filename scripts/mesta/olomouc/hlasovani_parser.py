"""Parser jmenovitého hlasování Zastupitelstva města Olomouce.

Zpracuje dva formáty textu vytaženého z PDF:
  * řádkový (2002–2024): blok začíná „HLASOVÁNÍ č. N - SCHVÁLENO“, každý řádek „jméno  strana  [místo]  hlas“
  * klubový (od 11/2024): blok „N. jednání Zastupitelstva…“, „Hlasování č. N“, sekce klubů „Klub (Pro: …)“

Výstupy (JSONL): hlasovani.jsonl (jedno hlasování na řádek), hlasy.jsonl (jeden hlas zastupitele na řádek),
kontrola.jsonl (srovnání sečtených hlasů s oficiálním souhrnem).
Použití: python3 hlasovani_parser.py <slozka_txt> <vystup>
"""
import json, re, sys, unicodedata
from pathlib import Path

HLASY = {"pro": "pro", "proti": "proti", "zdrželse": "zdržel se", "nehlasoval": "nehlasoval",
         "nepřítomen": "nepřítomen", "omluven": "omluven", "nepřihlášen": "nepřihlášen"}
RE_HLAS_KONEC = re.compile(r"(Proti|Pro|Zdrželse|Nehlasoval|Nepřítomen|Omluven|Nepřihlášen)$", re.I)
# kanonické názvy stran/klubů (bez mezer) -> zobrazení
STRANY = {"ANO2011": "ANO 2011", "ČSSD": "ČSSD", "ODS": "ODS", "KDU-ČSL": "KDU-ČSL", "ProOlomouc": "ProOlomouc",
          "KSČM": "KSČM", "PirátiSTAN": "Piráti a STAN", "SPOLU": "SPOLU", "spOLečně": "spOLečně",
          "ProOl.aPiráti": "ProOlomouc a Piráti", "TOP09": "TOP 09", "SPDSPOZ": "SPD a SPO", "Občané": "Občané",
          "SPDaTrikolora": "SPD a Trikolora", "STANaZELENÍ": "STAN a ZELENÍ", "Nezařazený": "nezařazený",
          "Piráti": "Piráti", "SZaŠ": "SZ a ŠANCE", "Olomouc21": "Olomouc 21", "US": "US", "SNK": "SNK",
          "SNK-ED": "SNK-ED", "SZ": "SZ", "Nezávislí": "nezávislí", "nezávislý": "nezávislý", "SPO": "SPO",
          "bezpol.př.": "bez polit. příslušnosti", "nez.(klubUS)": "nezávislý (klub US)", "SZaŠpO": "SZ a Šance pro Olomouc", "ProOlomoucaPiráti": "ProOlomouc a Piráti", "SPD": "SPD"}
RE_STRANA = re.compile("(" + "|".join(sorted(map(re.escape, STRANY), key=len, reverse=True)) + r")(\d{1,2})?$")
TITULY = re.compile(r"(?<![A-Za-záčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])(akad\.\s*soch\.?|Dip\.?\s*Mgmt|LL\.?M\.?|prof\.|doc\.|Ing\.arch\.|Ing\.|Mgr\.|Bc\.|RNDr\.|MUDr\.|MVDr\.|JUDr\.|PhDr\.|PaedDr\.|RSDr\.|ThDr\.|"
                    r"PharmDr\.|Dr\.|Ph\.D\.|CSc\.|DrSc\.|MBA|MPA|LL\.M\.|DiS\.|arch\.|BBA|MSc\.?|Th\.D\.|PhD\.)", re.I)


def jmeno_tokeny(s):
    """'Mgr.TichýMiloslav' / 'Miloslav Tichý, Ph.D.' -> ['Tichý','Miloslav'] (pořadí jak v textu)."""
    s = re.sub(r"\.(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])", ". ", s)
    s = TITULY.sub(" ", s.replace(",", " "))
    s = re.sub(r"(?<=[a-záčďéěíňóřšťúůýž])(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])", " ", s)
    STOP = {"ph", "d", "th", "csc", "mba", "dr", "mgr", "ing", "bc", "mpa", "arch", "ll", "m", "dis", "phd", "drsc", "doc", "prof", "ro", "ja", "dip", "mgmt", "llm", "akad", "soch", "mudr", "judr", "rndr", "phdr", "paeddr", "mvdr", "rsdr"}
    return [t.strip(".") for t in re.split(r"\s+", s) if len(t.strip(".")) > 1 and t.strip(".").lower() not in STOP]


def klic(tokeny):
    return " ".join(sorted(unicodedata.normalize("NFC", t).lower() for t in tokeny))


def parse_radkovy(text, zid):
    H, V, K = [], [], []
    text = re.sub(r"H\s*L\s*A\s*S\s*O\s*V\s*Á\s*N\s*Í", "HLASOVÁNÍ", text)
    text = re.sub(r"Z\s*K\s*U\s*Š\s*E\s*B\s*N\s*Í", "ZKUŠEBNÍ", text)
    bloky = re.split(r"(?=(?:ZKUŠEBNÍ\s*)?HLASOVÁNÍ\s*č\.)", text)
    for b in bloky:
        h = re.match(r"(ZKUŠEBNÍ\s*)?HLASOVÁNÍ\s*č\.\s*([\d\s]+?)\s*-\s*([A-ZÁČĚÍŠÝÉ\s-]+)", b)
        if not h:
            continue
        cislo = int(re.sub(r'\s', '', h.group(2))); stav = re.sub(r"\s+", "", h.group(3))
        radky = b.split("\n")
        datum = cas = ""; bod = ""
        for i, ln in enumerate(radky[1:6], 1):
            d = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})\s*([\d\s:]+)", ln)
            if d and not datum:
                datum = f"{d.group(3)}-{int(d.group(2)):02d}-{int(d.group(1)):02d}"; cas = re.sub(r"\s+", "", d.group(4))
                # název bodu: řádky po datu až po podtržítka
                nb = []
                for ln2 in radky[i + 1:i + 6]:
                    if "___" in ln2: break
                    nb.append(ln2.replace("   ", "").strip())
                bod = " ".join(x for x in nb if x)
                break
        bm = re.match(r"^(\d+(?:\.\d+)*)\.?\s*(.*)$", bod)
        rec = dict(zasedani_id=zid, cislo_hlasovani=cislo, datum=datum, cas=cas,
                   bod_cislo=bm.group(1).lstrip("0") if bm else "", bod_nazev=(bm.group(2) if bm else bod).strip(),
                   vysledek="přijat" if stav.startswith("SCHVÁLENO") else "nepřijat" if stav.startswith("NESCHV") else stav.lower(),
                   neplatne=int("NEPLATN" in stav), zkusebni=int(bool(h.group(1))), format="radkovy")
        s = re.search(r"Pro:(\d+)\(.*?Proti:(\d+)\(.*?Zdrželo?se:(\d+)\(.*?Nehlasoval[oa]?:(\d+)", re.sub(r"\s+", "", b))
        if s:
            rec.update(pro=int(s.group(1)), proti=int(s.group(2)), zdrzel=int(s.group(3)), nehlasoval=int(s.group(4)))
        H.append(rec)
        # formát 2019: jméno / strana / hlas na samostatných řádcích -> spojit
        spojene, i = [], 0
        while i < len(radky):
            if i + 2 < len(radky) and RE_STRANA.fullmatch(re.sub(r"\s+", "", radky[i + 1]) or "-") \
               and RE_HLAS_KONEC.fullmatch(re.sub(r"\s+", "", radky[i + 2]) or "-"):
                spojene.append(radky[i] + "   " + radky[i + 1] + "   " + radky[i + 2]); i += 3
            else:
                spojene.append(radky[i]); i += 1
        for ln in spojene:
            z = re.sub(r"\s+", "", ln)
            m = RE_HLAS_KONEC.search(z)
            if not m or len(z) < 8: continue
            zbytek = z[:m.start()]
            sm = RE_STRANA.search(zbytek)
            if not sm: continue
            jm = zbytek[:sm.start()]
            tok = jmeno_tokeny(jm)
            if not tok: continue
            V.append(dict(zasedani_id=zid, cislo_hlasovani=cislo, klic=klic(tok), jmeno_raw=" ".join(tok),
                          strana=STRANY[sm.group(1)], hlas=HLASY[m.group(1).lower()]))
    return H, V


def spoj_slova(text, slova):
    for w in slova:
        text = re.sub(r"\s*".join(map(re.escape, w)), w, text)
    return text


def parse_klubovy(text, zid):
    H, V = [], []
    text = spoj_slova(text, ["Zastupitelstva", "jednání", "Hlasování", "nepřítomen", "omluven", "Nehlasoval", "Zdržel"])
    bloky = re.split(r"(?=\d+\.\s*jednání Zastupitelstva ze dne)", text)
    for b in bloky:
        hd = re.search(r"jednání Zastupitelstva ze dne\s*(\d{2})\.(\d{2})\.(\d{4})\s*-\s*([\d:]+)", b)
        c = re.search(r"Hlasování č\.\s*(\d+)", b)
        if not (hd and c): continue
        cislo = int(c.group(1))
        bod = re.search(r"^\s*Bod\s+([0-9]+(?:\.[0-9]+)*)\.?\s*(.*)$", b, re.M)
        nazev = bod.group(2).strip() if bod else ""
        if bod:
            for ln in b[bod.end():].split("\n")[1:4]:
                if not ln.strip() or re.search(r"Návrh|Přítomno", ln): break
                nazev += " " + ln.strip()
        v = re.search(r"Návrh\s+(byl|nebyl)\s+přijat", b)
        s = re.search(r"Přítomno:\s*(\d+)\s+Pro:\s*(\d+)\s+Proti:\s*(\d+)\s+Zdržel se:\s*(\d+)\s+Nehlasoval:\s*(\d+)", b)
        rec = dict(zasedani_id=zid, cislo_hlasovani=cislo, datum=f"{hd.group(3)}-{hd.group(2)}-{hd.group(1)}", cas=hd.group(4),
                   bod_cislo=bod.group(1).lstrip("0") if bod else "", bod_nazev=re.sub(r"\s+", " ", nazev).strip(),
                   vysledek=("přijat" if v.group(1) == "byl" else "nepřijat") if v else "", neplatne=0,
                   zkusebni=int(bool(re.search(r"zkušební hlasování", b, re.I))), format="klubovy")
        if s: rec.update(pritomno=int(s.group(1)), pro=int(s.group(2)), proti=int(s.group(3)), zdrzel=int(s.group(4)), nehlasoval=int(s.group(5)))
        if H and H[-1]["cislo_hlasovani"] == cislo:
            continue
        H.append(rec)
        klub = ""
        for ln in b.split("\n"):
            k = re.match(r"^\s*(.+?)\s*\(Pro:\s*\d+,\s*Proti:\s*\d+,\s*Zdržel se:\s*\d+\s*\)\s*$", ln)
            if k: klub = re.sub(r"\s+", " ", k.group(1)).strip(); continue
            if not klub: continue
            for m in re.finditer(r"([^:]{2,60}?):\s*(Pro|Proti|Zdržel se|Nehlasoval|omluven|Omluven|nepřítomen|Nepřítomen)(?=\s{2,}|\s*$)", ln):
                tok = jmeno_tokeny(m.group(1).strip())
                if tok:
                    V.append(dict(zasedani_id=zid, cislo_hlasovani=cislo, klic=klic(tok), jmeno_raw=" ".join(tok),
                                  strana=klub, hlas=HLASY[m.group(2).lower().replace(" ", "")]))
    return H, V


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(exist_ok=True)
    H, V, K = [], [], []
    for f in sorted(src.glob("*.txt")):
        t = f.read_text(encoding="utf-8")
        h, v = (parse_klubovy if re.search(r"\(Pro:\s*\d+,\s*Proti", t) else parse_radkovy)(t, f.stem)
        # kontrola součtů
        for r in h:
            vs = [x["hlas"] for x in v if x["cislo_hlasovani"] == r["cislo_hlasovani"]]
            ok = all(r.get(k) is None or r.get(k) == vs.count(n) for k, n in
                     [("pro", "pro"), ("proti", "proti"), ("zdrzel", "zdržel se")])
            r["kontrola_ok"] = int(ok and bool(vs)); r["pocet_hlasu"] = len(vs)
        H += h; V += v
    for name, rows in (("hlasovani", H), ("hlasy", V)):
        with open(out / f"{name}.jsonl", "w") as fh:
            for r in rows: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    ok = sum(r["kontrola_ok"] for r in H)
    print(f"zasedání: {len({r['zasedani_id'] for r in H})}, hlasování: {len(H)}, hlasů: {len(V)}, součty sedí: {ok}/{len(H)}")


if __name__ == "__main__":
    main()
