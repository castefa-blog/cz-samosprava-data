# Databáze zasedání Zastupitelstva a Rady města Olomouce

Zdroj: olomouc.eu, staženo 3. 12. 2026
- Zastupitelstvo (ZMO): /samosprava/zastupitelstvo-mesta/zasedani-zastupitelstva
- Rada (RMO): /samosprava/rada-mesta/zasedani-rady
- Program každého zasedání („program a materiály“), celkem 899 stránek

## Tabulky
Databáze je v souboru `olomouc_zasedani.sqlite`. Stejné tabulky jsou i v CSV souborech.

**zasedani**: jeden řádek na jedno zasedání (1 100 řádků: 194 ZMO, 906 RMO, od roku 1997 do zveřejněného harmonogramu na rok 2027)
- `zasedani_id`: ORGÁN-RRRR-MM-DD, např. ZMO-2026-11-09
- `organ`: ZMO, nebo RMO
- `volebni_obdobi`: období začíná ustavujícím zasedáním ZMO. Odcházející rada úřaduje až do něj.
- `cislo_zasedani`: v každém období se číslování restartuje. Město v něm má několik nesrovnalostí (2001, 2008). Dvě zrušená zasedání RMO z roku 2021 číslo nemají.
- `stav`: konané, plánované, nebo zrušené (k 3. 12. 2026)
- `den_v_tydnu`: po, út, st, čt, pá, so, ne
- `program_url`, `usneseni_url`, `hlasovani_url`, `zapis_url`, `zaznam_url`: odkazy na zdrojové stránky a soubory. Prázdné pole znamená, že město daný dokument nezveřejnilo.
- `verze_programu`: upravene (finální), nebo neupravene (návrh)
- `pocet_bodu`: počet bodů programu
- `poznamka`: poznámka města, např. „ZRUŠENA“, „podkladové materiály ZMO“ nebo „rozpočtová rada“

**dokumenty**: jeden řádek na jeden odkazovaný soubor (2 764 řádků)
- `typ_dokumentu`: program, program_pdf, usneseni, dodatek_usneseni, hlasovani, zapis, zaznam, materialy_zip

**body_programu**: jeden řádek na jeden bod programu / usnesení (25 274 řádků)
- `poradi`, `cislo_bodu`, `cislo_usneseni`: u RMO je číslo usnesení stejné jako číslo bodu.
- `nazev`: název bodu přesně tak, jak ho město zveřejnilo
- `tema`: pravidlové zařazení podle klíčových slov v názvu (scripts/topics.py). Jde o první verzi: zhruba 11 % bodů spadá do kategorie „Ostatní“ a pravidla se mohou splést.
- `verejna_zakazka`: 1 u bodů týkajících se veřejných zakázek
- `rutinni`: 1 u rutinní agendy (povolení, přidělování bytů, rozpočtové změny, kontrola usnesení apod.)
- `detail_url`: jen u bodů ZMO. Vede na stránku bodu s důvodovou zprávou a textem usnesení.

**priority_obcanu**: 13 oblastí, které občané uvádějí jako problémy nebo priority. Vycházejí z průzkumu spokojenosti 2023 (n = 1 221) a z témat kampaně 2026. U každé oblasti je podíl respondentů, kteří ji uvedli jako problém.

**body_priority**: přiřazení bodů programu k prioritám občanů podle klíčových slov (scripts/priorities.py). Jeden bod může patřit k více prioritám.


**hlasovani**: jedno jmenovité hlasování zastupitelstva na řádek (3 873 hlasování ze 146 zasedání, 2002–2026)
- `zasedani_id`, `cislo_hlasovani`, `datum`, `cas`
- `bod_cislo`, `bod_nazev`: bod programu tak, jak je uveden v protokolu
- `poradi_bodu`: napojení na `body_programu.poradi` (u 3 612 hlasování)
- `vysledek`: přijat / nepřijat
- `zkusebni`: 1 u zkušebního hlasování (2024+)
- `neplatne`: 1 u zmatečného hlasování
- `pro`, `proti`, `zdrzel`, `nehlasoval`: oficiální souhrn
- `kontrola_ok`: 1, když se sečtené hlasy shodují se souhrnem (99,8 % hlasování)

**hlasy**: jeden hlas jednoho zastupitele (174 318 řádků)
- `strana`: klub nebo strana, jak je uvedena v protokolu
- `hlas`: pro, proti, zdržel se, nehlasoval, omluven, nepřítomen

**zastupitele**: 190 zastupitelů se sjednoceným jménem
- `jmeno`: bez titulů
- `strany`: všechny kluby, za které zastupitel hlasoval
- `prvni_hlasovani`, `posledni_hlasovani`


**rozpocet_roky**: rozpočet města po letech 2010–2025 a 2026 do října (MONITOR MF, konsolidované údaje, mil. Kč)
- příjmy a výdaje: schválený rozpočet, rozpočet po změnách, skutečnost
- kapitálové výdaje (investice) ve stejném členění a jejich plnění (`plneni_investic_pct`)
- dluh, dluhová služba, zůstatky na účtech (`uspory`), daňové příjmy, provozní saldo, počet obyvatel

**rozpocet_odvetvi**: výdaje podle oblastí po letech, ve třech hodnotách: schválený, po změnách, skutečnost
- Oblasti vznikly seskupením paragrafů odvětvového třídění. Mapování je ve skriptu `analyza_rozpoctu.py`.
- Propad sociálních výdajů od roku 2012 souvisí se sociální reformou: dávky od té doby vyplácí stát.

**rozpocet_mesta**: srovnání 12 krajských měst bez Prahy za rok 2025 v přepočtu na obyvatele
- výdaje, investice, dluh a peníze na účtech

Pohled `v_hlasy`: hlasy s datem, obdobím, bodem a jménem.

Chybí:
- zasedání ze 6. 4. 2020, mimořádné zasedání v jiném formátu,
- zasedání z 8. 3. 2021, kde je protokol jen v archivu ZIP.

Text protokolů z let 2007–2008 obsahoval neúplné kódování českých znaků. Znaky byly doplněny podle kontextu (např. „m?sta“ → „města“).

Pohledy:
- `v_body`: body programu doplněné o datum, organ a období
- `v_temata_podle_roku`
- `v_priority_podle_obdobi`: počet bodů a podíl na agendě podle priority a období

## Mezery v datech (na straně zdroje)
- Seznamy bodů programu začínají u ZMO rokem 2001 a u RMO rokem 2003. Starší zasedání mají jen PDF s usnesením.
- Hlasování ZMO jsou k dispozici od roku 2002. Hlasování i zápisy jsou kompletní od roku 2014. Videozáznamy existují od března 2019.
- RMO hlasování nezveřejňuje. Zápisy RMO jsou k dispozici od roku 2019.

## Skripty
- `build_db.py`: sestaví databázi ze stažených dat (`python3 build_db.py raw out`)
- `topics.py`: pravidla pro přiřazení témat
- `priorities.py`: klíčová slova pro priority občanů
- `analyza_priorit.py`: porovná priority občanů s agendou (výstup `analyza_priorit.json`)
- `hlasovani_parser.py`, `hlasovani_db.py`: převod textu protokolů hlasování do tabulek
- `analyza_rozpoctu.py`: analýza rozpočtu z MONITORu (vstup `monitor_raw.json`)
- `analyza_hlasovani.py`: soudržnost klubů, shoda mezi kluby, docházka (výstup `hlasovani_analyza.json`)

## smlouvy, smlouvy_strany
Smlouvy města (IČO 00299308) z Registru smluv, poslední verze, zveřejněné 7/2016–12/2026 (18 223 smluv, z toho 15 301 zveřejnilo město samo, `zverejnil_subjekt` = 1; zbytek zveřejnila druhá strana). `typ` je odvozen z předmětu podle klíčových slov. `hodnota_odhad_bez_dph` = hodnota bez DPH, případně hodnota s DPH / 1,21. `smlouvy_strany` = protistrany (bez města samotného), IČO doplněno nulami na 8 číslic.

## zakazky, zakazky_nabidky
Zakázky z XML exportu profilu zadavatele (eveza.cz), 1 738 zakázek/částí. Do poloviny 2024 starý formát (na úrovni zakázky), pak nový formát (na úrovni části). `pocet_nabidek` = počet zveřejněných účastníků; 0 znamená, že účastníci nejsou uvedeni.
