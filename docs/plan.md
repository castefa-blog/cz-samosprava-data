# Plán

## 1. Celostátní vrstva pro všechny subjekty
Stejný postup pro 14 krajských měst a Úřad vlády:
- Registr smluv podle IČO (Praha bude potřebovat dělení po měsících kvůli limitu 10 000 záznamů na dotaz).
- MONITOR: rozpočet, plnění, dluh a úspory po letech.
- Profil zadavatele: zjistit adresu profilu každého města (Věstník veřejných zakázek / ISVZ), pak stejný XML parser.
- Volby: výsledky komunálních voleb a složení zastupitelstev (volby.cz).
- ČSÚ: počet obyvatel a věková struktura po letech (pro přepočty na obyvatele).

## 2. Průzkum zdrojů zasedání ve městech
Pro každé město zapsat do `docs/pruzkum_mest.md`: kde jsou programy, zápisy, usnesení a hlasování zastupitelstva a rady, od kterého roku, v jakém formátu (otevřená data / HTML / PDF / sken) a jak se dají stáhnout.

## 3. Sběr zasedání město po městu
Začít městy s otevřenými daty, potom HTML, nakonec PDF. Výstup ve stejných tabulkách jako Olomouc: zasedani, dokumenty, body_programu, hlasovani, hlasy, zastupitele.

## 4. Vláda a Poslanecká sněmovna
- Vláda: schůze vlády, program, usnesení (vlada.gov.cz). Hlasování jednotlivých ministrů se nezveřejňuje.
- Sněmovna: schůze, hlasování a hlasy poslanců z otevřených dat psp.cz.
