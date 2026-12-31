"""Priority občanů (průzkum spokojenosti 2023 + témata kampaně 2026) převedené na klíčová slova v názvech bodů.
Jeden bod může odpovídat více prioritám."""
import re

# název, podíl respondentů průzkumu 2023, kteří oblast uvedli jako problém (None = nebyla kategorií otevřené otázky), regex
PRIORITIES = [
    ("Doprava a dopravní dostupnost", 23.2,
     r"doprav|křižovat|mhd|tramvaj|autobus|trolejbus|jízdn|cyklo|cyklist|silnic|obchvat|\bmost\b|mostu|"
     r"přechod|semafor|světeln|plán udržitelné mobility|mobilit|integrovan\w* doprav|dpmo|železnic|nádraží|"
     r"průjezd|nákladní"),
    ("Parkování", 19.8,
     r"parkov|p\+r|park and ride|parkovací|odstavn"),
    ("Bezpečnost a veřejný pořádek", 12.0,
     r"bezpečn|policie|kamerov|alkohol|žebr|kriminal|krizov|hasič|požár|noční klid|hazard|herní|výherní|"
     r"drogov|prevence kriminality"),
    ("Zeleň a životní prostředí", 11.5,
     r"zeleň|zelen[ěiýá]|strom|výsadb|(?<!technologický )(?<!technologického )(?<![a-zá-ž])park(u|y|ů|ech)?\b|(?<!nové )\bsad[yůa]?\b|ovzduší|klima|adaptac|retenc|dešťov|"
     r"životní prostředí|ekolog|biodiverz|les[yůa]?\b|alej|sluňákov|nábřeží|náplavk|řeka|morav[ay] "),
    ("Školy a občanská vybavenost", 10.6,
     r"škol|\bmš\b|\bzš\b|mateřsk|jesl|dětsk\w* skupin|knihovn|hřišť|hřiště|komunitní|kulturní dům|"
     r"sportoviš|tělocvič|koupališ|plavecký|zdravotní středisk|občansk\w* vybavenost"),
    ("Participace a přístup úřadu", 9.9,
     r"particip|veřejn\w* projednán|petic|anket|průzkum spokojen|dotazníkov|kmč|komise městské části|informovanost|"
     r"otevřen\w* radnic|zpravodaj|listy|komunikac\w* s občan|moje olomouc|stížnost"),
    ("Stav silnic a chodníků", 9.6,
     r"oprav\w* (komunikac|chodník|silnic|ulic|vozovk|povrch)|chodník|rekonstrukce ulic|"
     r"rekonstrukce komunikac|údržba komunikac|zimní údržb|povrch\w* komunikac|výtluk"),
    ("Veřejný prostor", 8.8,
     r"veřejn\w* prostranstv|veřejn\w* prostor|náměstí|revitalizac|mobiliář|lavičk|tržnic|pěší zón|"
     r"předzahrád|vnitroblok|urbanistick|architektonick\w* soutěž"),
    ("Bydlení", 7.0,
     r"byt|bydlen|nájemní agentur|startovací|dps\b|bps\b|domov\w* pro seniory|ubytovn"),
    ("Hluk a nepořádek", 5.9,
     r"hluk|nepořád|úklid|čistot|odpad|kontejner|graffiti|noční klid|skládk"),
    ("Finance města", 5.7,
     r"rozpočet|rozpočt|úvěr|dluh|závěrečný účet|hospodaření|finanční výhled|střednědob"),
    ("Zdravotnictví", None,
     r"zdravot|nemocnic|lékař|ambulan|pohotovost|záchranná služba|zdravotnická záchrann|hospic|fnol|fakultní nemocnic"),
    ("Pracovní místa a ekonomika", 4.9,
     r"průmyslov\w* zón|podnikat|investor|zaměstnan(?!c)|pracovní mís|inovac|technologick|startup|"
     r"ekonomick\w* rozvoj"),
]
COMPILED = [(n, s, re.compile(p, re.I)) for n, s, p in PRIORITIES]

# Bydlení: nová výstavba a bytová politika vs. správa stávajícího městského fondu
HOUSING_SUPPLY = re.compile(
    r"výstavb\w* byt|bytov\w* (dům|domy|domů|výstavb)|nájemní agentur|startovací|dostupn\w* bydlen|"
    r"koncepce bydlen|bytov\w* politik|fond rozvoje bydlen|nové byty|nových bytů", re.I)

# Rutinní agenda (povolení, přidělování bytů, kontrola usnesení) na rozdíl od politických rozhodnutí
ROUTINE = re.compile(
    r"^kontrola usnesení|zvláštní užívání komunikac|povolení výjimky|povolení vjezdu|karty typu|"
    r"^bytové záležitosti|zřizovací\w* listin|^rozpočtové změny|odpis|^reporting|^majetkoprávní záležitosti|^prodej domů|předzahrádky$|označení vlastníka|"
    r"^organizační záležitosti|^různé$|schválení programu|stanovení termínu", re.I)


def match(title):
    t = title or ""
    return [n for n, _, rx in COMPILED if rx.search(t)]
