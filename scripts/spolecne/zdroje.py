"""Společné funkce: seznam subjektů, stahování, zápis tabulek."""
import csv, gzip, os, time, urllib.request
KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def subjekty(typ=None):
    with open(os.path.join(KOREN, 'subjekty.csv'), encoding='utf-8') as f:
        return [r for r in csv.DictReader(f) if typ is None or r['typ'] == typ]

def stahni(url, opakovani=6, timeout=180):
    """Stáhne URL (bajty). V prostředí bez přístupu na web vyhodí chybu s vysvětlením."""
    for i in range(opakovani):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'cz-samosprava-data (otevrena data)'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            if i == opakovani - 1:
                raise RuntimeError(f'Nelze stáhnout {url}: {e}. Je doména povolená v síťovém nastavení?')
            time.sleep(10 * (i + 1))

def cesta(*cast):
    p = os.path.join(KOREN, *cast); os.makedirs(os.path.dirname(p), exist_ok=True); return p

def zapis_tabulku(kod, tabulka, sloupce, radky):
    """Uloží tabulku subjektu jako data/<kod>/<tabulka>.csv.gz s prvním sloupcem 'subjekt'."""
    with gzip.open(cesta('data', kod, tabulka + '.csv.gz'), 'wt', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['subjekt'] + list(sloupce))
        n = 0
        for r in radky: w.writerow([kod, *r]); n += 1
    return n
