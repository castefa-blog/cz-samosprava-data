# cz-samosprava-data

Otevřená data o tom, jak rozhodují krajská města, vláda a Poslanecká sněmovna: zasedání, program, hlasování, rozpočty, smlouvy a veřejné zakázky. Slouží jako datový základ pro dashboardy (první z nich: [Jak se rozhoduje v Olomouci](https://castefa-blog.github.io/olomouc-dashboard/)).

Všechna data pocházejí z veřejných zdrojů. Repozitář obsahuje suroviny (stažené exporty), skripty, které z nich dělají tabulky, a hotové tabulky.

## Struktura

```
subjekty.csv              seznam sledovaných subjektů: kód, název, typ, IČO, web, profil zadavatele
data/<kód>/<tabulka>.csv.gz   hotové tabulky, první sloupec vždy 'subjekt'
raw/<kód>/                stažené suroviny (komprimované), z nichž se tabulky dají znovu vytvořit
scripts/narodni/          sběr z celostátních zdrojů, stejný pro všechny subjekty
scripts/mesta/<kód>/      sběr z webu konkrétního města (zasedání, hlasování)
scripts/spolecne/         společné funkce
scripts/sestav_db.py      složí všechna data do jedné SQLite databáze
docs/                     popis tabulek, plán, průzkum zdrojů jednotlivých měst
```

Databázi si sestavíte příkazem `python3 scripts/sestav_db.py`, vznikne `cz_samosprava.sqlite` (není v repozitáři, je vždy odvozená z `data/`).

## Subjekty

Krajská města (13 včetně Prahy, která je sídlem i pro Středočeský kraj), Úřad vlády ČR a Poslanecká sněmovna. Všechna IČO jsou ověřena podle názvu, který vrací MONITOR.

## Zdroje

| Vrstva | Zdroj | Skript | Stav |
|---|---|---|---|
| Smlouvy | Registr smluv: měsíční otevřená data data.smlouvy.gov.cz (od 7/2016) | `narodni/registr_smluv_dump.py` | hotovo pro všech 15 subjektů, 7/2016–18. 12. 2026 (487 666 záznamů) |
| Veřejné zakázky | Profil zadavatele, XML podle vyhlášky | `narodni/profil_zadavatele.py` | Olomouc hotovo |
| Rozpočty | MONITOR státní pokladny, API | `narodni/monitor.py` | hotovo pro všech 13 měst, Úřad vlády a Kancelář PS, 2010–2025 |
| Komunální volby | volby.gov.cz, otevřená data ČSÚ | `narodni/volby.py` | hotovo: 13 měst, 2002–2026 (strany, kandidáti, zvolení) |
| Obyvatelstvo | ČSÚ | – | plánováno |
| Zasedání, program, usnesení | weby měst | `mesta/<kód>/` | Olomouc hotovo |
| Hlasování zastupitelů | weby měst | `mesta/<kód>/` | Olomouc hotovo (ZMO 2002–2026) |
| Jednání vlády | vlada.gov.cz | – | plánováno |
| Hlasování poslanců | psp.cz, otevřená data | – | plánováno |

Podrobný postup je v [docs/plan.md](docs/plan.md), tabulky Olomouce popisuje [docs/olomouc_tabulky.md](docs/olomouc_tabulky.md).

## Obnova dat

```
python3 scripts/narodni/registr_smluv_dump.py stahni      # měsíční dumpy, ponechá jen sledované subjekty
python3 scripts/narodni/registr_smluv_dump.py zpracuj
python3 scripts/narodni/volby.py stahni
python3 scripts/narodni/volby.py zpracuj
python3 scripts/narodni/profil_zadavatele.py stahni <kód|vse>
python3 scripts/narodni/profil_zadavatele.py zpracuj <kód|vse>
python3 scripts/narodni/monitor.py stahni <kód|vse>
python3 scripts/narodni/monitor.py zpracuj <kód|vse>
python3 scripts/sestav_db.py
```

Skripty potřebují přístup na příslušné domény (smlouvy.gov.cz, monitor.statnipokladna.gov.cz, profily zadavatelů, weby měst). Skripty pro Olomouc v `scripts/mesta/olomouc/` jsou původní pracovní postup: suroviny se stahovaly přes prohlížeč a cesty v nich odpovídají tehdejší pracovní složce.

## Upozornění

Tabulka `smlouvy` obsahuje i smlouvy, které zveřejnila druhá strana; smlouvy zveřejněné přímo subjektem mají `zverejnil_subjekt` = 1. Smlouva mezi dvěma sledovanými subjekty je u obou. Hodnoty smluv se nedají prostě sčítat jako výdaje: dodatky často opakují celkovou hodnotu, smlouvy mohou být příjmové nebo úvěrové a část záznamů hodnotu nemá nebo ji má chybně. Neukončený měsíc je v `raw/_registr_smluv_dump/` s příponou `_neuplny` a při dalším spuštění se stáhne znovu.

Druh smlouvy a téma bodu programu jsou odvozeny z textu podle klíčových slov, nejsou to úřední kategorie. Hodnoty smluv bez DPH jsou tam, kde chybí, přepočteny z hodnoty s DPH koeficientem 1,21. Projekt je nezávislý a neobsahuje hodnocení konkrétních politiků.
