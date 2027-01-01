"""Komunální volby (volby.gov.cz, otevřená data ČSÚ): výsledky stran a kandidátů pro zastupitelstva sledovaných měst, 2002–2026.
Použití: python3 scripts/narodni/volby.py stahni   (registry kandidátů a číselníky do raw/_volby/, zipy nejsou v repozitáři)
         python3 scripts/narodni/volby.py zpracuj  -> data/<kod>/volby_strany.csv.gz, volby_kandidati.csv.gz
Kandidáti: jméno, tituly, strana, počet a podíl hlasů, zvolení. Věk, povolání a bydliště se z registru záměrně nepřebírají.
"""
import sys, os, re, zipfile, glob, subprocess
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'spolecne'))
from zdroje import subjekty, cesta, zapis_tabulku
KODZASTUP = {'praha': '554782', 'brno': '582786', 'ostrava': '554821', 'plzen': '554791', 'liberec': '563889', 'hradec': '569810', 'pardubice': '555134',
             'budejovice': '544256', 'jihlava': '586846', 'usti': '554804', 'vary': '554961', 'zlin': '585068', 'olomouc': '500496'}
ROKY = [2002, 2006, 2010, 2014, 2018, 2022, 2026]
RAW = cesta('raw', '_volby', 'x')[:-1]

def stahni():
    for y in ROKY:
        p = subprocess.run(['curl', '-s', '-m', '60', '-L', f'https://volby.gov.cz/opendata/kv{y}/kv{y}_opendata.htm'], capture_output=True, text=True, errors='ignore').stdout
        for vzor in (r'href="([^"]*reg[^"]*csv\.zip)"', r'href="([^"]*ciselnik[^"]*csv\.zip)"'):
            m = re.search(vzor, p)
            if m: subprocess.run(['curl', '-s', '-m', '300', '--retry', '5', '--retry-all-errors', '-o', os.path.join(RAW, f'kv{y}_' + os.path.basename(m[1])), f'https://volby.gov.cz/opendata/kv{y}/{m[1]}'])
        print(y, 'staženo')

def cti(z, jmeno):
    n = next((x for x in z.namelist() if x.lower().endswith('/' + jmeno) and x.startswith('csv/')), None) or next((x for x in z.namelist() if x.lower().endswith(jmeno)), None)
    return pd.read_csv(z.open(n), sep=';', encoding='cp1250', dtype=str) if n else None

def zpracuj():
    cis = max(glob.glob(os.path.join(RAW, 'kv*ciselniky*csv.zip')))
    cz = zipfile.ZipFile(cis); cpp = cti(cz, 'cpp.csv')
    STR = dict(zip(cpp['PSTRANA'], cpp['ZKRATKAP30'])) if cpp is not None and 'ZKRATKAP30' in cpp else {}
    st, ka = {k: [] for k in KODZASTUP}, {k: [] for k in KODZASTUP}
    for y in ROKY:
        f = glob.glob(os.path.join(RAW, f'kv{y}_*reg*csv.zip'))
        if not f: print(y, 'chybí'); continue
        z = zipfile.ZipFile(f[0]); ros, rk = cti(z, 'kvros.csv'), cti(z, 'kvrk.csv')
        for kod, kz in KODZASTUP.items():
            r = ros[ros.KODZASTUP == kz]
            st[kod] += [(y, x.get('COBVODU'), x.POR_STR_HL, x.NAZEVCELK, x.get('ZKRATKAO30') or x.get('ZKRATKAO8'), x.get('SLOZENI'), x.HLASY_STR, x.PROCHLSTR, x.MAND_STR) for x in r.to_dict('records') and [type('R', (), {**d, 'get': staticmethod(d.get)}) for d in r.to_dict('records')]]
            k = rk[rk.KODZASTUP == kz]
            nz = dict(zip(r.POR_STR_HL, r['ZKRATKAO30'] if 'ZKRATKAO30' in r else r.NAZEVCELK))
            ka[kod] += [(y, getattr(x, 'COBVODU', None), x.POR_STR_HL, nz.get(x.POR_STR_HL), x.PORCISLO, x.JMENO, x.PRIJMENI, x.TITULPRED if isinstance(x.TITULPRED, str) else None,
                         x.TITULZA if isinstance(x.TITULZA, str) else None, STR.get(x.NSTRANA, x.NSTRANA), STR.get(x.PSTRANA, x.PSTRANA),
                         x.POCHLASU, x.POCPROCVSE, int(x.MANDAT == 'A'), x.PORADIMAND if x.MANDAT == 'A' else None) for x in k.itertuples()]
        print(y, 'zpracováno')
    for kod in KODZASTUP:
        a = zapis_tabulku(kod, 'volby_strany', ['rok', 'obvod', 'cislo_listiny', 'nazev', 'zkratka', 'slozeni', 'hlasy', 'procent', 'mandaty'], st[kod])
        b = zapis_tabulku(kod, 'volby_kandidati', ['rok', 'obvod', 'cislo_listiny', 'listina', 'poradi', 'jmeno', 'prijmeni', 'titul_pred', 'titul_za', 'navrhujici_strana', 'politicka_prislusnost', 'hlasy', 'procent', 'zvolen', 'poradi_mandatu'], ka[kod])
        print(kod, a, 'listin', b, 'kandidátů')

if __name__ == '__main__':
    stahni() if sys.argv[1] == 'stahni' else zpracuj()
