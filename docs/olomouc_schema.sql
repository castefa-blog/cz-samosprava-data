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
CREATE TABLE zastupitele(zastupitel_id INTEGER PRIMARY KEY, jmeno TEXT, klic TEXT, prvni_hlasovani TEXT,
  posledni_hlasovani TEXT, strany TEXT, pocet_hlasu INTEGER);
CREATE TABLE hlasovani(hlasovani_id INTEGER PRIMARY KEY, zasedani_id TEXT REFERENCES zasedani(zasedani_id),
  cislo_hlasovani INTEGER, datum TEXT, cas TEXT, bod_cislo TEXT, bod_nazev TEXT, poradi_bodu INTEGER,
  vysledek TEXT, neplatne INTEGER, zkusebni INTEGER, pro INTEGER, proti INTEGER, zdrzel INTEGER,
  nehlasoval INTEGER, kontrola_ok INTEGER);
CREATE TABLE hlasy(hlasovani_id INTEGER REFERENCES hlasovani(hlasovani_id),
  zastupitel_id INTEGER REFERENCES zastupitele(zastupitel_id), strana TEXT, hlas TEXT);
CREATE INDEX ix_hlasy_h ON hlasy(hlasovani_id);
CREATE INDEX ix_hlasy_z ON hlasy(zastupitel_id);
CREATE VIEW v_hlasy AS
  SELECT h.hlasovani_id, h.zasedani_id, z.volebni_obdobi, h.datum, h.bod_cislo, h.bod_nazev, h.vysledek, h.zkusebni,
         s.zastupitel_id, p.jmeno, s.strana, s.hlas
  FROM hlasy s JOIN hlasovani h USING(hlasovani_id) JOIN zastupitele p USING(zastupitel_id)
  LEFT JOIN zasedani z ON z.zasedani_id = h.zasedani_id;
CREATE TABLE rozpocet_roky(obdobi, rok, cely_rok, prijmy_schvaleny, prijmy_po_zmenach, prijmy_skutecnost, vydaje_schvaleny, vydaje_po_zmenach, vydaje_skutecnost, kapitalove_schvaleny, kapitalove_po_zmenach, kapitalove_skutecnost, bezne_skutecnost, dluh, dluhova_sluzba, uspory, danove_prijmy, provozni_saldo, obyvatele, plneni_vydaju_pct, plneni_investic_pct, investice_vs_schvaleny_pct, prijmy_vs_schvaleny_pct, podil_investic_pct, saldo_skutecnost, saldo_schvaleny);
CREATE TABLE rozpocet_odvetvi(obdobi TEXT, oblast TEXT, schvaleny_mil REAL, po_zmenach_mil REAL, skutecnost_mil REAL);
CREATE TABLE rozpocet_mesta(mesto TEXT, obyvatele INTEGER, prijmy_na_ob INTEGER, vydaje_na_ob INTEGER, investice_na_ob INTEGER, dluh_na_ob INTEGER, uspory_na_ob INTEGER, podil_investic_pct REAL, plneni_vydaju_pct REAL);
CREATE TABLE smlouvy(smlouva_id INTEGER PRIMARY KEY, predmet TEXT, typ TEXT, url TEXT, zverejneno TEXT, uzavreno TEXT,
 hodnota_bez_dph REAL, hodnota_s_dph REAL, hodnota_odhad_bez_dph REAL, cislo TEXT, podepsal TEXT, pocet_stran INTEGER);
CREATE TABLE smlouvy_strany(smlouva_id INTEGER, poradi INTEGER, nazev TEXT, ico TEXT, datova_schranka TEXT, adresa TEXT);
CREATE INDEX ix_ss ON smlouvy_strany(ico);
CREATE TABLE zakazky(zakazka_id TEXT PRIMARY KEY, nazev TEXT, zverejneno TEXT, druh TEXT, postup TEXT, stav TEXT, evidencni_cislo_vvz TEXT,
 pocet_nabidek INTEGER, dodavatel_ico TEXT, dodavatel TEXT, cena_bez_dph REAL, uzavreno TEXT, zdroj TEXT);
CREATE TABLE zakazky_nabidky(zakazka_id TEXT, ico TEXT, nazev TEXT, nabidkova_cena_bez_dph REAL, odstoupil_vyloucen INTEGER);
