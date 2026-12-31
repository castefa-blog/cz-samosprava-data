"""Pravidlové přiřazení tématu bodům programu podle klíčových slov v názvu. Platí první shoda.
Pravidla jsou záměrně průhledná, aby se dala kontrolovat a dolaďovat."""
import re

RULES = [
    ("Veřejné zakázky", r"veřejn\w* zakázk|\bvz\b|\bvz ?\d|zadávací|e-aukc|soutěž"),
    ("Městské společnosti a organizace", r"akciov|a\.s\.|jediného akcionáře|valn\w* hromad|reporting|"
     r"příspěvkov\w* organizac|zřizovací|s\.r\.o\.|o\.p\.s\.|společnost|statutárních orgánů|dozorčí rad"),
    ("Procedurální a správní", r"kontrola usnesení|kontrolní činnost|\bprávní|svatb|obřad|radnic|smlouvy s médii|zpravodaj|kvality mmol|transformace státní|schválení programu|program\w* .{0,20}zasedání|termínu a návrh programu|"
     r"organizační záležitost|komis|výbor|změny v kmč|kmč|volb|jednací řád|slib člen|ověřovatel|"
     r"podněty zastupitel|rozpracování usnesení|různé|informace primátor|zpráva o činnosti|"
     r"přísedící|odměn|uvolněn|místostarost|náměst|primátor|ozv o |obecně závazn|vyhlášk|nařízení|"
     r"podpisového řádu|organizačního řádu|vnitřního předpisu|matrik|označení vlastníka|stížnost|petic"),
    ("Rozpočet a finance", r"rozpočt|financov|finanč|cash|pohledáv|úvěr|dluh|poplat|daň|závěrečný účet|cenov\w* map|"
     r"exekutor|hospodaření|audit|účetní|investiční plán|fond rozvoje bydlení|odpis|škodní"),
    ("Bydlení", r"\bbyt|bytov|\bdps\b|\bbps\b|bydlen|prodej domů|převody bytů|nájem bytů|domov pro seniory"),
    ("Majetek a pozemky", r"majetk|pozem|nemovit|výkup|směn\w|prodej|pronáj|nájem|věcné břemeno|darovac|bezúplatn"),
    ("Doprava a veřejný prostor", r"komunikac|doprav|mobilit|parkov|pěší zón|vjezd|jízdn|dpmo|tramvaj|cyklo|chodník|silnic|"
     r"\bmost|křižovat|předzahrád|zábor|karty typu|mhd|autobus|železnic|nádraží|ulic|pojmenování|zastávk|"
     r"park and ride|p\+r|tsmo"),
    ("Dotace a granty", r"dotac|příspěv|grant|žádost o podporu|sleva|slevy|fond pomoci|malé projekty|darů|dar\b|individuální podpor|"
     r"významné aktivit|program podpor|partnerství"),
    ("Sociální věci a zdraví", r"sociál|senior|zdravot|bezbariér|nemocnic|handicap|charit|azyl|bezdomov|"
     r"komunitní plán|rodin|děti|sluňákov|prevenc|drog|závislost|hospic"),
    ("Školství, kultura, sport a cestovní ruch", r"škol|mateřsk|kultur|sport|hřišť|hřiště|bál\b|\brun\b|mistrovství|olympiád|cykl\w* tour|slavnost|divadl|muze|knihov|zoo|aquapark|festival|"
     r"galeri|výstav|koncert|\bkin\w*|plavecký|stadion|zimní stadion|\bhal[ay]?\b|cestovní\w* ruch|region card|informační\w* centr|cena města|veletrh|tělocvič|ceny města|čestné občanství|"
     r"výročí|olomoucké letní|hanácké|svatý kopeček|flora|výstaviště"),
    ("Územní plánování, životní prostředí a památky", r"územní|průmyslov\w* zón|úpnsú|\búp\b|regulační|zelen|osvětlen|hřbitov|mauzole|lokalit|kasárn|šantovk|životní prostředí|odpad|ekolog|strom|"
     r"regenerace|památk|mpr\b|klima|energ|voda|kanaliz|povod|park\b|parků|\bles\w*|biotop|ovzduší|hluk|"
     r"strategi|smart|koncepc|generel|studi"),
    ("Investice a stavby", r"investic|rekonstrukc|výstavb|stavb|oprav|modernizac|revitalizac|"
     r"projekt|dokumentac|sanac|zateplen"),
    ("Bezpečnost a pořádek", r"policie|městská policie|krizov|hasič|požár|bezpečnost|alkohol|žebr|kamerov|hazard|"
     r"výherní|herní"),
    ("Vnější vztahy", r"zahraniční|evrop|europe|\biti\b|iprm|integrovan|partnersk\w* měst|služební cest|delegac|návštěv|euroregion|"
     r"spolupráce s|memorand"),
]
_COMPILED = [(name, re.compile(p, re.I)) for name, p in RULES]


def classify(title: str) -> str:
    t = title or ""
    for name, rx in _COMPILED:
        if rx.search(t):
            return name
    return "Ostatní"


def is_procurement(title: str) -> bool:
    return bool(re.search(r"veřejn\w* zakázk|\bvz\b|\bvz ?\d|zadávací", title or "", re.I))
