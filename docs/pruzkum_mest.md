# Průzkum zdrojů zasedání ve městech

Stav k 1. 1. 2027. Týká se zastupitelstev. „Jmenovitě“ = je vidět, jak hlasoval každý zastupitel; „počty“ = jen součty pro/proti/zdržel se. Co se nepodařilo otevřít, je označeno „neověřeno“.

| Město | Program / materiály | Zápis | Usnesení | Hlasování | Od roku | Formát | Kde |
|---|---|---|---|---|---|---|---|
| Olomouc | ano | ano | ano | jmenovitě | 2001 (hlasování 2002) | HTML + PDF | olomouc.eu, hotovo |
| Brno | ano | ano | ano | **jmenovitě** | hlasování 11/2018 | **JSON** (CC BY), jinak PDF | [data 2022–2026](https://zastupko.fit.vutbr.cz/flask//brno/zastupitelstvo/9/dataset), [data 2018–2022](https://zastupko.fit.vutbr.cz/flask//brno/zastupitelstvo/8/dataset), [zasedání](https://www.brno.cz/zasedani-zmb) |
| Ostrava | ano | ano | ano | **jmenovitě** | 11/2010 | HTML stránka na každé hlasování, PDF/DOC | [usnesení a hlasování](https://ostrava.cz/cs/urad/mesto-a-jeho-organy/zastupitelstvo-mesta/usneseni) |
| České Budějovice | ano | ano | ano | **jmenovitě** | seznam hlasování od 6/1999 | HTML tabulky, zápisy PDF | [jak se hlasovalo](https://www.c-budejovice.cz/statistiky/jak-se-hlasovalo), [zasedání](https://www.c-budejovice.cz/zasedani-zastupitelstva-mesta) |
| Praha | ano | stenozápisy | ano | jmenovitě (starý web) | neověřeno | webová aplikace, PDF | [výsledky hlasování](https://praha.eu/vysledky-hlasovani), [usnesení](https://praha.eu/schvalena-usneseni) |
| Hradec Králové | neověřeno | neověřeno | ano | „Hlasovací protokoly“, obsah neověřen | neověřeno | neověřeno | [zastupitelstvo](https://www.hradeckralove.org/zastupitelstvo-mesta/ms-16912) |
| Pardubice | ano | ano | v zápisu | počty (ověřeno 2011) | 2011 | PDF, novější ZIP | [zápisy](https://pardubice.eu/zapisy-z-jednani) |
| Liberec | ano | ano | v zápisu | počty (ověřeno 2024) | nejstarší nalezený zápis 2009 | PDF | [podklady](https://podklady.liberec.cz), docs.liberec.cz |
| Zlín | program | nenalezen | ano | nenalezeno (ve výpisu z 11/2024 nejsou ani počty) | 2021 | PDF | [výpisy usnesení](https://zlin.eu/vypisy-usneseni-0) |
| Karlovy Vary | nenalezeno | nenalezen | ano | nenalezeno, obsah DOC neověřen | nejméně 2011 (filtr 2009) | DOC | [usnesení](https://mmkv.cz/cs/usneseni-zastupitelstva-mesta) |
| Jihlava | neověřeno | neověřeno | ano | neověřeno | nejméně 2011 | HTML | např. [usnesení 12/2020](https://www.jihlava.cz/usneseni-zm-12-2020/d-539021) |
| Ústí nad Labem | ano | ano | ano | neověřeno; docházka od 2006 | zápisy nejméně 2020 | PDF | [materiály](https://www.usti.cz/cz/uredni-portal/sprava-mesta/mesto-jeho-organy/zastupitelstvo-mesta/materialy.html) |
| Plzeň | ano | ano | ano | neověřeno | neověřeno | webová aplikace | [usneseni.plzen.eu](https://usneseni.plzen.eu) |

## Poznámky
- **Brno:** data zveřejňuje město přes OpenDataBrno, zpracovává je VUT FIT. Kódy hlasů (A, N, Z, X, –) nejsou v datech vysvětleny, před použitím ověřit proti zápisu. Zápisy v PDF mají jen počty.
- **Ostrava:** jmenovité hlasy ověřeny u zasedání 23. 9. 2026. Období 2010–2014 má odkazy na hlasování od 2. zasedání, ale zkoušený odkaz nešel otevřít. 2014–2018 má hlasování u všech 37 zasedání.
- **České Budějovice:** jmenovitá tabulka ověřena u zasedání 2020012. U roku 1999 web sám upozorňuje na možné nepřesnosti.
- **Praha:** stránky s hlasy jednotlivých zastupitelů jsou ve vyhledávači na starém webu, ale zkoušená adresa už nefunguje. Nová stránka se načítá z vložené aplikace, kterou se nepodařilo přečíst.
- **Plzeň:** aplikace usneseni.plzen.eu v robots.txt zakazuje automatické čtení. Neobcházet; požádat město o data nebo o souhlas.
- **Liberec (hlavní web), Hradec Králové, Jihlava, Ústí:** weby se z cloudu nepodařilo načíst, údaje jsou z vyhledávače. Ověřit v běžném prohlížeči.

## Přístup k síti
Pro stahování je potřeba povolit: `zastupko.fit.vutbr.cz`, `www.brno.cz`, `ostrava.cz`, `www.ostrava.cz`, `www.c-budejovice.cz`; později `praha.eu`, `zastupitelstvo.praha.eu`, `pardubice.eu`, `podklady.liberec.cz`, `docs.liberec.cz`, `zlin.eu`, `mmkv.cz`.

## Doporučené pořadí
1. Brno (hotový JSON), 2. Ostrava, 3. České Budějovice: jmenovité hlasy, srovnatelné s Olomoucí.
4. Praha, 5. Hradec Králové: jmenovité hlasy pravděpodobné, nejdřív ověřit přístup.
6. Pardubice, 7. Liberec: zápisy s počty hlasů.
8. Jihlava, Ústí, Karlovy Vary, Zlín: nejspíš jen usnesení, případně zápisy.
9. Plzeň: až po dohodě s městem.
