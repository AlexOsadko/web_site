#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Канонічний білдер сайту адвоката Олександра Осадька.

Єдине джерело правди – файли даних content/articles/<slug>.json.
Скрипт генерує зі спільного шаблону:
  • articles/<slug>.html   – SEO-сторінка кожної статті (JSON-LD, FAQ, breadcrumbs, keywords, «читайте також»);
  • articles/index.html    – каталог статей із фільтром за категоріями;
  • index.html             – оновлює лічильник статей на головній (кількість змінюється автоматично);
  • sitemap.xml, robots.txt – для індексації в пошукових системах.

Кількість статей на сайті обчислюється автоматично з кількості файлів даних
і підставляється всюди, де вона згадується. Тобто після додавання нової статті
(вручну або через AI-генератор tools/generate_article.py) достатньо перезапустити
цей скрипт – і сайт оновиться сам.

Використання:
    python3 tools/build.py
"""
import hashlib
import os, re, json, glob, html, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content", "articles")
CONTENT_LANDINGS = os.path.join(ROOT, "content", "landings")
ART = os.path.join(ROOT, "articles")
POSLUGY = os.path.join(ROOT, "poslugy")
BASE_URL = "https://osadko.online/"
ART_BASE_URL = BASE_URL + "articles/"
POSLUGY_BASE_URL = BASE_URL + "poslugy/"
DATE_LABEL = "Липень 2026"
_UK_MONTHS = ["Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень", "Липень",
              "Серпень", "Вересень", "Жовтень", "Листопад", "Грудень"]


def date_label(iso):
    """«2026-11-13» → «Листопад 2026» (дата оновлення статті); без дати – DATE_LABEL."""
    try:
        y, m = iso.split("-")[:2]
        return f"{_UK_MONTHS[int(m) - 1]} {y}"
    except Exception:
        return DATE_LABEL

# ---------- АВТОР (блок автора в статтях + розмітка Person) ----------
# Дані свідоцтва й ЄРАУ людям на сторінках не показуються – лише в розмітці
# schema.org (Person.hasCredential, sameAs) і в llms.txt.
AUTHOR = {
    "name": "Олександр Осадько",
    "job": "Адвокат",
    "degree": "кандидат юридичних наук",   # науковий ступінь: видимий у підписі автора й у розмітці
    "degree_short": "к.\u00a0ю.\u00a0н.",
    "city": "Київ",
    "photo": "assets/photo.jpg",
    "bio": ("Веду справи особисто – від першої консультації до результату. "
            "Кримінальний захист, сімейні та цивільні спори, справи за ст. 130 КУпАП, "
            "питання мобілізації й ТЦК, спори з держорганами. Пояснюю складне простими словами."),
    "knows": ["кримінальне право", "сімейне право", "цивільне право", "адміністративне право",
              "ст. 130 КУпАП", "військове право та мобілізація", "трудове право"],
    "license_no": "серії\u00a0ЧК\u00a0№\u00a0001111",   # свідоцтво про право на заняття адвокатською діяльністю
    "license_date": "01.04.2019",        # дата видачі
    "license_by": "Рада адвокатів Черкаської області",  # рішення від 01.04.2019 № 247
    "erau_url": "https://erau.unba.org.ua/profile/68567",  # запис у Єдиному реєстрі адвокатів України
    "sameAs": ["https://t.me/adv_osadko", "https://www.instagram.com/adv.osadko/",
               "https://orcid.org/0009-0004-2537-9798",
               "https://scholar.google.com.ua/citations?user=kdFq9ugAAAAJ"],
    # Наукова складова – лише для розмітки schema.org (Person)
    "institute": "Науково-дослідний інститут вивчення проблем злочинності імені академіка В. В. Сташиса НАПрН України",
    "institute_url": "https://ivpz.kh.ua/",
    "institute_role": "Старший науковий співробітник",
    "alumni": ["Національний юридичний університет імені Ярослава Мудрого",
               "Науково-дослідний інститут правового забезпечення інноваційного розвитку НАПрН України"],
    "thesis": "Ділова репутація, честь та гідність працівника як обʼєкти захисту в трудовому праві",
    "thesis_year": "2017",
}


def author_person_ld():
    """Розмітка schema.org/Person автора (однаковий @id на всьому сайті)."""
    p = {"@type": "Person", "@id": BASE_URL + "#person", "name": AUTHOR["name"],
         "jobTitle": AUTHOR["job"], "url": BASE_URL, "image": BASE_URL + AUTHOR["photo"],
         "description": AUTHOR["bio"], "knowsAbout": AUTHOR["knows"],
         "address": {"@type": "PostalAddress", "addressLocality": AUTHOR["city"], "addressCountry": "UA"},
         "sameAs": AUTHOR["sameAs"] + ([AUTHOR["erau_url"]] if AUTHOR["erau_url"] else [])}
    if AUTHOR["license_no"]:
        cred = {"@type": "EducationalOccupationalCredential",
                "credentialCategory": "Свідоцтво про право на заняття адвокатською діяльністю",
                "identifier": AUTHOR["license_no"].replace("\u00a0", " ").replace("серії ", "")}
        if AUTHOR["license_by"]:
            cred["recognizedBy"] = {"@type": "Organization", "name": AUTHOR["license_by"]}
        if AUTHOR["license_date"]:
            d, m, y = AUTHOR["license_date"].split(".")
            cred["dateCreated"] = f"{y}-{m}-{d}"
        p["hasCredential"] = cred
    if AUTHOR.get("degree"):
        deg = {"@type": "EducationalOccupationalCredential", "credentialCategory": "degree",
               "name": AUTHOR["degree"][0].upper() + AUTHOR["degree"][1:]}
        if AUTHOR.get("thesis"):
            deg["educationalLevel"] = "PhD"
            deg["dateCreated"] = AUTHOR["thesis_year"]
            deg["about"] = {"@type": "Thesis", "name": AUTHOR["thesis"], "inLanguage": "uk",
                            "datePublished": AUTHOR["thesis_year"]}
        p["honorificSuffix"] = AUTHOR["degree_short"].replace("\u00a0", " ")
        p["hasCredential"] = [p["hasCredential"], deg] if p.get("hasCredential") else deg
    if AUTHOR.get("institute"):
        p["affiliation"] = {"@type": "ResearchOrganization", "name": AUTHOR["institute"],
                            "url": AUTHOR["institute_url"]}
        p["hasOccupation"] = [{"@type": "Occupation", "name": AUTHOR["job"]},
                              {"@type": "Occupation", "name": AUTHOR["institute_role"]}]
    if AUTHOR.get("alumni"):
        p["alumniOf"] = [{"@type": "EducationalOrganization", "name": n} for n in AUTHOR["alumni"]]
    return p


def author_box_html(prefix="../"):
    """Блок «Про автора» наприкінці статті. Свідоцтво й ЄРАУ – лише в розмітці Person."""
    return f"""  <aside class="author-box" id="author" aria-label="Про автора">
    <img class="author-photo" src="{prefix}{AUTHOR['photo']}" alt="Адвокат {esc(AUTHOR['name'])}" width="88" height="88" loading="lazy" decoding="async">
    <div class="author-info">
      <p class="author-kicker">Автор статті</p>
      <p class="author-name">{esc(AUTHOR['name'])}</p>
      <p class="author-role">{esc(AUTHOR['job'])}, {esc(AUTHOR['degree'])} · {esc(AUTHOR['city'])} та вся Україна</p>
      <p class="author-bio">{esc(AUTHOR['bio'])}</p>
      <p class="author-links"><a href="{prefix}pro-advokata/">Про мене</a><a href="{prefix}#contacts">Записатися на консультацію</a></p>
    </div>
  </aside>"""

# ---------- КАТЕГОРІЇ ----------
CATS = {
    "civil":    "Цивільні справи та борги",
    "family":   "Сімейні справи",
    "labor":    "Трудові спори",
    "criminal": "Кримінальні справи",
    "military": "Військове право та мобілізація",
    "auto":     "ДТП та автоправо",
    "realty":   "Нерухомість і спадщина",
    "business": "Бізнес і господарські спори",
    "admin":    "Адміністративні спори з держорганами",
    "social":   "Пенсійні та соціальні виплати",
    "process":  "Судовий процес",
}
SHORT_CAT = {
    "civil": "Борги та договори", "family": "Сімейне право", "labor": "Трудові спори",
    "criminal": "Кримінальні справи", "military": "Військове право", "auto": "ДТП та авто",
    "realty": "Нерухомість", "business": "Бізнес", "admin": "Адмінспори",
    "social": "Пенсії та соцвиплати", "process": "Судовий процес",
}
ORDER = ["civil", "family", "labor", "criminal", "military", "auto",
         "realty", "business", "admin", "social", "process"]

KW_BASE = {
    "civil": "стягнення боргу, цивільний адвокат, позов, договір, відшкодування шкоди",
    "family": "сімейний адвокат, розлучення, аліменти, поділ майна, батьківські права",
    "labor": "трудовий спір, незаконне звільнення, невиплата зарплати, трудовий адвокат",
    "criminal": "кримінальний адвокат, захисник, допит, обшук, запобіжний захід",
    "auto": "автоюрист, ДТП, позбавлення прав, страхове відшкодування, оскарження штрафу",
    "realty": "нерухомість, спадщина, заповіт, купівля квартири, земельні спори",
    "business": "адвокат для бізнесу, господарський спір, договір, ФОП, стягнення боргу",
    "military": "військовий адвокат, мобілізація, ВЛК, відстрочка, СЗЧ, звільнення з військової служби",
    "admin": "адміністративний спір, оскарження рішення, КАСУ, адвокат, держоргани, субсидія",
    "social": "пенсійний адвокат, перерахунок пенсії, соціальні виплати, ВПО, інвалідність, субсидія",
    "process": "судовий процес, позовна заява, апеляція, виконавче провадження, адвокат у суді",
}
CAT_NOTE = {
    "civil": "тут важливо правильно зібрати докази, дотримати строків і грамотно сформулювати вимоги.",
    "family": "тут на кону не лише майно, а й стосунки з близькими та інтереси дітей.",
    "labor": "тут діють скорочені строки й особливі гарантії, а роботодавець зазвичай має юриста.",
    "criminal": "тут кожне слово має значення, а помилка на початку може коштувати свободи.",
    "auto": "тут результат часто залежить від процедури оформлення та фіксації обставин.",
    "realty": "тут ціна помилки висока, а угоду чи спадщину можуть оскаржити роками пізніше.",
    "business": "тут важливо передбачити ризики заздалегідь і діяти на випередження.",
    "military": "тут ідеться про службу, свободу й життя, а строки на оскарження стислі – діяти треба швидко й точно.",
    "admin": "тут проти вас держорган зі штатними юристами, а процесуальні строки в адмінсправах особливо стислі.",
    "social": "тут кожна виплата рахується, а відмови органів часто ґрунтуються на формальностях, які можна оскаржити.",
    "process": "тут виграє той, хто знає процедуру і не пропускає процесуальних строків.",
}
NOTE_LINK = '<a href="../#contacts">зв\'яжіться зі мною</a>'

# Прив'язка тематичної категорії до профільного лендінгу послуги. Дає кожній
# статті контекстне посилання на «грошову» сторінку, а лендінгам – сотні
# вхідних посилань зі статей. Анкор варіюється за категорією (природніший
# профіль посилань), але веде на релевантний лендінг. Категорії без чіткого
# профільного лендінгу (labor, admin) залишаються без такого посилання.
LANDING_FOR_CAT = {
    "civil":    ("tsyvilne-pravo", "стягнення боргів і цивільних спорів"),
    "family":   ("rozluchennia", "розлучення та стягнення аліментів"),
    "criminal": ("kryminalnyi-zahyst", "кримінального захисту"),
    "military": ("tck", "спорів із ТЦК та питань мобілізації"),
    "social":   ("pensiine-sotsialne", "пенсійних і соціальних спорів"),
    "realty":   ("tsyvilne-pravo", "цивільних і майнових спорів"),
    "business": ("tsyvilne-pravo", "цивільних і договірних спорів"),
    "process":  ("tsyvilne-pravo", "ведення справ у суді"),
}

# Точніший вибір послуги за темою статті (заголовок/slug) – важливіше за категорію:
# стаття про ТЦК у розділі «Адмінспори» має вести на «Спори з ТЦК», а не нікуди.
LANDING_BY_TOPIC = [
    (("130", "сп'ян", "спʼян", "нетверез", "огляд на стан", "алкогол", "drunk", "st-130"),
     ("st-130-kupap", "захисту водіїв за ст. 130 КУпАП")),
    ("тцк мобіліз відстрочк повістк влк бронюван".split(), ("tck", "спорів із ТЦК та питань мобілізації")),
    ("пенсі впо субсидія субсидії субсидію інвалідн".split(), ("pensiine-sotsialne", "пенсійних і соціальних спорів")),
    ("спадк спадщ заповіт spadk spadsh spadsch zapovit".split(), ("spadshchyna", "спадкових справ")),
    (["майна подружжя", "майно подружжя", "боргів подружжя", "бізнесу подружжя", "шлюбний договір", "шлюбного договору", "podruzh"],
     ("podil-maina-podruzhzhia", "поділу майна подружжя")),
    (["аліменти", "аліментів", "батьківськ", "місце проживання дитини", "додаткові витрати на дитину", "участь у вихованні"],
     ("batkivski-prava-alimenty", "батьківських прав, аліментів і спорів про дітей")),
    ("аліменти аліментів розлучен розірвання шлюбу".split(" ")[:3] + ["розірвання шлюбу"],
     ("rozluchennia", "розлучення та стягнення аліментів")),
    ("борг борж позик розписк колектор судовий наказ виконавч".replace("судовий наказ", "судовий_наказ").split(),
     ("stiahnennia-borhiv", "стягнення боргів")),
]
LANDING_BY_TOPIC[-1] = ([k.replace("_", " ") for k in LANDING_BY_TOPIC[-1][0]], LANDING_BY_TOPIC[-1][1])
LANDING_FOR_CAT.update({
    "labor": ("trudovi-spory", "трудових спорів"),
})


def landing_for(cat, h1, slug=""):
    hay = f"{h1} {slug}".lower()
    for keys, target in LANDING_BY_TOPIC:
        if any(k.lower() in hay for k in keys):
            return target
    if cat == "auto" and any(k in hay for k in ("дтп", "страхов", "каско", "осцпв", "осаго", "тотал", "яму", "dtp", "пошкодження авто", "європротокол")):
        return ("dtp", "справ про ДТП і відшкодування шкоди")
    if cat == "auto" and any(k in hay for k in ("відшкод", "ремонт", "неякісн")):
        return ("tsyvilne-pravo", "цивільних спорів і відшкодування шкоди")
    if cat == "auto" and any(k in hay for k in ("штраф", "постанов", "позбавлення прав", "позбавлення водійських", "122", "124", "евакуац", "паркув", "камер", "shtraf", "pozbavlennya-prav")):
        return ("administratyvni-pravoporushennia", "оскарження штрафів і захисту від позбавлення прав")
    return LANDING_FOR_CAT.get(cat)


# Описи категорій для тематичних сторінок-хабів.
CAT_DESC = {
    "civil": "Борги, розписки, договори, відшкодування шкоди, захист прав споживачів. Пояснюю, як стягнути борг, скласти претензію й виграти цивільний спір.",
    "family": "Розлучення, поділ майна, аліменти, батьківські права та шлюбний договір. Розбираю сімейні питання зрозуміло, з увагою до інтересів дітей.",
    "labor": "Незаконне звільнення, невиплата зарплати, скорочення, трудові гарантії. Пояснюю строки звернення і як захистити права перед роботодавцем.",
    "criminal": "Допит, затримання, обшук, запобіжні заходи та права потерпілого. Тут кожне слово має значення – пояснюю, як діяти, щоб не нашкодити собі.",
    "auto": "ДТП, європротокол, позбавлення прав, штрафи та страхове відшкодування. Показую, як правильно зафіксувати обставини й отримати повну виплату.",
    "realty": "Спадщина, заповіт, купівля квартири, дарування та земельні спори. Допомагаю уникнути помилок, через які угоду чи спадщину оскаржують роками пізніше.",
    "business": "Договори, стягнення боргів, реєстрація та ліквідація ФОП, захист репутації. Раджу, як передбачити ризики заздалегідь і діяти на випередження.",
    "process": "Позовна заява, судовий збір, апеляція, виконавче провадження, мирова угода. Пояснюю процедуру крок за кроком і процесуальні строки.",
    "military": "Мобілізація, ВЛК, відстрочки, СЗЧ, звільнення зі служби, контракт і виплати військовим. Пояснюю, як діяти законно й захистити свої права.",
    "admin": "Оскарження рішень, дій і бездіяльності органів влади, штрафів, відмов у ліцензіях і дозволах. Показую, як судитися з державою за КАСУ.",
    "social": "Призначення й перерахунок пенсії, соціальні виплати, статус ВПО, інвалідність, субсидії. Допомагаю оскаржити відмови й отримати належні виплати.",
}

# Авто-перелінковка: ключова фраза → slug статті. Білдер робить першу згадку
# фрази у тексті посиланням на відповідну статтю (не більше MAX_AUTOLINKS на статтю,
# без самопосилань). Нові статті вплітаються автоматично – достатньо додати фразу.
MAX_AUTOLINKS = 12
LINK_TERMS = {
    "неустойки": "stiahnennia-neustojky-za-dogovorom", "неустойку": "stiahnennia-neustojky-za-dogovorom", "неустойка": "stiahnennia-neustojky-za-dogovorom",
    "прогул": "zvilnennia-za-prohul", "прогулу": "zvilnennia-za-prohul",
    "опікунство": "oformlennia-opikunstva-nad-dytynoyu", "опікунства": "oformlennia-opikunstva-nad-dytynoyu", "опікуном": "oformlennia-opikunstva-nad-dytynoyu",
    "корпоративного договору": "zminy-do-korporatyvnoho-dogovoru", "корпоративний договір": "zminy-do-korporatyvnoho-dogovoru",
    "фіктивний правочин": "spir-pro-vyznannya-pravochynu-fiktyvnym", "фіктивного правочину": "spir-pro-vyznannya-pravochynu-fiktyvnym",
    "зміни імені": "zmina-imeni-ta-prizvyshcha", "зміну імені": "zmina-imeni-ta-prizvyshcha", "зміна прізвища": "zmina-imeni-ta-prizvyshcha",
    "режим майна подружжя": "pravovyj-rezhym-mayna-podruzhzhya",
    "спадкування за заповітом": "spadkuvannya-za-zapovitom-osoblyvosti",
    "аліменти": "alimenty-na-dytynu", "аліментів": "alimenty-na-dytynu", "аліменти на дитину": "alimenty-na-dytynu",
    "розлучення": "rozirvannya-shlyubu", "розлученні": "rozirvannya-shlyubu", "розлучення в україні": "rozirvannya-shlyubu",
    "спадщині": "spadschyna-pryynyaty", "спадщиною": "spadschyna-pryynyaty",
    "заповіті": "zapovit",
    "претензію": "pretenziya", "претензії": "pretenziya",
    "позов": "yak-podaty-pozov", "позову": "yak-podaty-pozov", "позовом": "yak-podaty-pozov",
    "штраф": "oskarzhennia-shtrafu", "штрафу": "oskarzhennia-shtrafu",
    "виконавчої служби": "vykonavche-provadzhennya",
    "позовної давності": "pozovna-davnist", "позовна давність": "pozovna-davnist",
    "судовий наказ": "sudovyi-nakaz", "судового наказу": "sudovyi-nakaz",
    "досудову претензію": "pretenziya", "досудової претензії": "pretenziya", "досудова претензія": "pretenziya",
    "моральної шкоди": "moralna-shkoda", "моральну шкоду": "moralna-shkoda",
    "поділ майна": "podil-maina-podruzhzhya", "поділу майна": "podil-maina-podruzhzhya",
    "розірвання шлюбу": "rozirvannya-shlyubu", "розірванні шлюбу": "rozirvannya-shlyubu",
    "аліменти на дитину": "alimenty-na-dytynu", "аліментів на дитину": "alimenty-na-dytynu",
    "шлюбний договір": "shlyubnyi-dohovir", "шлюбного договору": "shlyubnyi-dohovir",
    "позбавлення батьківських прав": "pozbavlennya-batkivskyh-prav",
    "встановлення батьківства": "vstanovlennya-batkivstva",
    "незаконне звільнення": "nezakonne-zvilnennya", "незаконного звільнення": "nezakonne-zvilnennya",
    "невиплати зарплати": "nevyplata-zarplaty", "невиплата зарплати": "nevyplata-zarplaty",
    "скорочення штату": "skorochennya-shtatu",
    "європротокол": "evroprotokol",
    "запобіжний захід": "zapobizhnyi-zahid", "запобіжного заходу": "zapobizhnyi-zahid",
    "домашнього насильства": "domashnie-nasylstvo", "домашнє насильство": "domashnie-nasylstvo",
    "прийняти спадщину": "spadschyna-pryynyaty", "прийняття спадщини": "spadschyna-pryynyaty",
    "заповіту": "zapovit", "заповіт": "zapovit",
    "дарування": "daruvannya-neruhomosti",
    "купівлі квартири": "kupivlya-kvartyry", "купівля квартири": "kupivlya-kvartyry",
    "земельні спори": "zemelni-spory", "земельних спорів": "zemelni-spory",
    "довічного утримання": "dovichne-utrymannya",
    "реєстрація фоп": "reyestratsiya-fop", "реєстрації фоп": "reyestratsiya-fop",
    "банкрутства фізичної особи": "bankrutstvo-fizychnoi-osoby", "банкрутство фізичної особи": "bankrutstvo-fizychnoi-osoby",
    "виконавче провадження": "vykonavche-provadzhennya", "виконавчого провадження": "vykonavche-provadzhennya",
    "апеляційну скаргу": "apelyatsiya", "апеляційної скарги": "apelyatsiya",
    "судові витрати": "sudovi-vytraty", "судових витрат": "sudovi-vytraty",
    "судовий збір": "sudovi-vytraty", "судового збору": "sudovi-vytraty",
    "забезпечення позову": "zabezpechennya-pozovu",
    "мирову угоду": "myrova-uhoda", "мирова угода": "myrova-uhoda",
    "медіації": "dosudove-vrehulyuvannya", "медіація": "dosudove-vrehulyuvannya",
    "позовну заяву": "yak-podaty-pozov", "позовної заяви": "yak-podaty-pozov",
    "розписку": "rozpyska-pro-pozyku", "розписки": "rozpyska-pro-pozyku", "розписка": "rozpyska-pro-pozyku",
    "обшуку": "obshuk", "обшук": "obshuk",
    "затримання": "zatrymannya",
    "затоплення квартири": "zatoplennia-kvartyry", "затопили квартиру": "zatoplennia-kvartyry",
    "виїзд дитини за кордон": "vyizd-dytyny-za-kordon", "виїзду дитини за кордон": "vyizd-dytyny-za-kordon",
    "виробнича травма": "vyrobnycha-travma", "виробничої травми": "vyrobnycha-travma",
    "судимості": "znyattia-sudymosti", "судимість": "znyattia-sudymosti",
    "тотальне пошкодження": "total-avto",
    "іпотечного кредиту": "ipoteka-prava-pozychalnyka", "іпотеки": "ipoteka-prava-pozychalnyka",
    "податкова перевірка": "podatkova-perevirka", "податкової перевірки": "podatkova-perevirka",
    "податкове повідомлення-рішення": "podatkova-perevirka",
    "касаційної скарги": "kasatsiine-oskarzhennia", "касаційну скаргу": "kasatsiine-oskarzhennia", "касації": "kasatsiine-oskarzhennia",
    # --- додаткові фрази для щільнішої перелінковки ---
    "не повертають борг": "yak-povernuty-borh", "повернення боргу": "yak-povernuty-borh",
    "стягнення боргу з контрагента": "stiahnennia-borhu-kontragent",
    "договір оренди": "dohovir-orendy-kvartyry", "оренди квартири": "dohovir-orendy-kvartyry",
    "розірвання договору": "rozirvannya-dohovoru", "розірвати договір": "rozirvannya-dohovoru",
    "захист прав споживачів": "zahyst-spozhyvachiv", "права споживача": "zahyst-spozhyvachiv", "неякісний товар": "zahyst-spozhyvachiv",
    "неякісна послуга": "neyakisna-posluha", "неякісну послугу": "neyakisna-posluha",
    "матеріальної шкоди": "vidshkoduvannya-shkody", "відшкодування збитків": "vidshkoduvannya-shkody",
    "аліменти на дружину": "alimenty-na-druzhynu", "утримання подружжя": "alimenty-na-druzhynu",
    "поділ бізнесу": "podil-maina-podruzhzhya",
    "стягнення заборгованості з аліментів": "stiahnennia-zaborhovanosti-alimenty", "борг з аліментів": "stiahnennia-zaborhovanosti-alimenty",
    "місце проживання дитини": "mistse-prozhyvannya-dytyny", "місця проживання дитини": "mistse-prozhyvannya-dytyny",
    "трудовий договір": "trudovyi-vs-tsph", "договір цпх": "trudovyi-vs-tsph",
    "звільнення за власним бажанням": "zvilnennya-vlasne-bazhannya",
    "мобінг": "mobinh-na-roboti", "мобінгу": "mobinh-na-roboti",
    "виробничої травми на роботі": "vyrobnycha-travma",
    "на допит": "pershyi-dopyt", "виклик на допит": "pershyi-dopyt",
    "права потерпілого": "poterpilyi-prava", "потерпілого": "poterpilyi-prava",
    "заяву про злочин": "zayava-pro-zlochyn", "заява про злочин": "zayava-pro-zlochyn",
    "умовно-дострокове звільнення": "umovno-dostrokove",
    "закриття кримінального провадження": "zakryttia-kryminalnoho-provadzhennia",
    "дтп": "dtp-algorytm", "після дтп": "dtp-algorytm",
    "європротоколу": "evroprotokol",
    "позбавлення водійських прав": "pozbavlennya-prav", "водійських прав": "pozbavlennya-prav",
    "оскарження штрафу": "oskarzhennia-shtrafu", "штраф з камери": "oskarzhennia-shtrafu",
    "страхове відшкодування": "strahove-vidshkoduvannya", "виплату за осцпв": "strahove-vidshkoduvannya",
    "спадкові спори": "spory-pro-spadschynu", "спори про спадщину": "spory-pro-spadschynu",
    "договір дарування": "daruvannya-neruhomosti",
    "земельної ділянки": "zemelni-spory",
    "приватизація земельної ділянки": "pryvatyzatsiia-zemli", "приватизувати земельну ділянку": "pryvatyzatsiia-zemli",
    "договору довічного утримання": "dovichne-utrymannya",
    "ліквідація підприємства": "likvidatsiya-pidpryyemstva", "ліквідувати підприємство": "likvidatsiya-pidpryyemstva",
    "договір постачання": "dohovir-postachannya",
    "ділової репутації": "zahyst-reputatsiyi", "захист репутації": "zahyst-reputatsiyi",
    "судових витрат": "sudovi-vytraty",
    "заочне рішення": "zaochne-rishennia", "заочного рішення": "zaochne-rishennia",
    "усиновлення дитини": "usynovlennia-dytyny", "усиновлення": "usynovlennia-dytyny",
    "реєстрацію фоп": "reyestratsiya-fop",
    "персональних даних": "zahyst-personalnyh-danyh", "персональні дані": "zahyst-personalnyh-danyh",
    "опіка": "opika-pikluvannia", "опіку": "opika-pikluvannia", "опіки та піклування": "opika-pikluvannia",
    "невикористану відпустку": "kompensatsiia-vidpustka", "компенсацію за відпустку": "kompensatsiia-vidpustka",
    "апеляція на вирок": "apelyatsiia-na-vyrok", "вироку": "apelyatsiia-na-vyrok", "вирок": "apelyatsiia-na-vyrok",
    "регрес": "rehres-strakhovoi", "регресну вимогу": "rehres-strakhovoi",
    "самочинне будівництво": "uzakonennia-samobudu", "самочинного будівництва": "uzakonennia-samobudu", "самочинну споруду": "uzakonennia-samobudu",
    "торгову марку": "reyestratsiia-torhovoi-marky", "торгової марки": "reyestratsiia-torhovoi-marky", "торгова марка": "reyestratsiia-torhovoi-marky",
    "відвід судді": "vidvid-suddi", "відвід": "vidvid-suddi", "відводу": "vidvid-suddi",
    # --- військове право та мобілізація ---
    "влк": "vlk-oskarzhennia", "військово-лікарської комісії": "vlk-oskarzhennia", "військово-лікарська комісія": "vlk-oskarzhennia",
    "відстрочка від мобілізації": "vidstrochka-mobilizatsiya", "відстрочку від мобілізації": "vidstrochka-mobilizatsiya", "відстрочки від мобілізації": "vidstrochka-mobilizatsiya",
    "сзч": "szch-vidpovidalnist", "самовільне залишення частини": "szch-vidpovidalnist", "самовільного залишення частини": "szch-vidpovidalnist",
    "звільнення з військової служби": "zvilnennya-z-viyskovoi-sluzhby", "звільнення зі служби": "zvilnennya-z-viyskovoi-sluzhby",
    "тцк та сп": "oskarzhennia-tck", "рішень тцк": "oskarzhennia-tck", "рішення тцк": "oskarzhennia-tck",
    "статус убд": "vyplaty-viyskovym-ubd", "убд": "vyplaty-viyskovym-ubd", "виплати військовим": "vyplaty-viyskovym-ubd", "виплати військовослужбовцям": "vyplaty-viyskovym-ubd",
    # --- адміністративні спори ---
    "адміністративний позов": "administratyvnyi-pozov", "адміністративного позову": "administratyvnyi-pozov", "адміністративним позовом": "administratyvnyi-pozov",
    "бездіяльність органу": "bezdiyalnist-organu", "бездіяльності органу": "bezdiyalnist-organu", "протиправну бездіяльність": "bezdiyalnist-organu",
    "публічної інформації": "dostup-do-publichnoi-informatsii", "публічну інформацію": "dostup-do-publichnoi-informatsii", "запит на інформацію": "dostup-do-publichnoi-informatsii",
    "адміністративної послуги": "vidmova-administratyvna-posluha", "адміністративну послугу": "vidmova-administratyvna-posluha", "адміністративних послуг": "vidmova-administratyvna-posluha",
    "місцевого самоврядування": "oskarzhennia-mistsevoi-vlady", "органів місцевого самоврядування": "oskarzhennia-mistsevoi-vlady",
    "адміністративне правопорушення": "administratyvnyi-aresht", "адміністративного правопорушення": "administratyvnyi-aresht",
    # --- пенсійні та соціальні виплати ---
    "перерахунок пенсії": "pererahunok-pensii", "перерахунку пенсії": "pererahunok-pensii",
    "призначенні пенсії": "vidmova-u-pensii", "відмова у пенсії": "vidmova-u-pensii", "відмову у призначенні пенсії": "vidmova-u-pensii",
    "статус впо": "vyplaty-vpo", "впо": "vyplaty-vpo", "внутрішньо переміщеної особи": "vyplaty-vpo", "переселенця": "vyplaty-vpo",
    "інвалідності": "invalidnist-msek", "мсек": "invalidnist-msek", "групу інвалідності": "invalidnist-msek",
    "субсидію": "subsydiya", "субсидії": "subsydiya", "житлова субсидія": "subsydiya", "житлової субсидії": "subsydiya",
    "трудового стажу": "pidtverdzhennia-stazhu", "трудовий стаж": "pidtverdzhennia-stazhu", "страхового стажу": "pidtverdzhennia-stazhu",
    # --- ст. 130 КУпАП (керування у стані сп'яніння) ---
    "керування у стані сп'яніння": "st-130-kupap", "130 купап": "st-130-kupap", "стані сп'яніння": "st-130-kupap",
    "огляду на стан сп'яніння": "ogljad-na-spjaninnja", "огляд на стан сп'яніння": "ogljad-na-spjaninnja", "огляд на сп'яніння": "ogljad-na-spjaninnja",
    "відмова від огляду": "vidmova-vid-ogljadu", "відмову від огляду": "vidmova-vid-ogljadu", "відмови від огляду": "vidmova-vid-ogljadu",
    # --- нова партія ---
    "колектор": "zahyst-vid-kolektoriv", "колекторів": "zahyst-vid-kolektoriv", "колекторами": "zahyst-vid-kolektoriv", "колектори": "zahyst-vid-kolektoriv",
    "завдаток": "zavdatok-avans", "завдатку": "zavdatok-avans", "завдатком": "zavdatok-avans",
    "упущена вигода": "upushchena-vyhoda", "упущену вигоду": "upushchena-vyhoda", "упущеної вигоди": "upushchena-vyhoda",
    "дисциплінарне стягнення": "dystsyplinarne-styagnennia", "дисциплінарного стягнення": "dystsyplinarne-styagnennia", "догана": "dystsyplinarne-styagnennia", "догану": "dystsyplinarne-styagnennia", "догани": "dystsyplinarne-styagnennia",
    "аліменти на повнолітню дитину": "alimenty-povnolitni", "аліментів на повнолітню дитину": "alimenty-povnolitni",
    "забудовник": "spory-z-zabudovnykom", "забудовника": "spory-z-zabudovnykom", "забудовником": "spory-z-zabudovnykom", "новобудові": "spory-z-zabudovnykom", "новобудову": "spory-z-zabudovnykom",
    "поліса осцпв": "dtp-bez-strakhovky", "без поліса осцпв": "dtp-bez-strakhovky", "без страховки": "dtp-bez-strakhovky",
    "борг за комунальні послуги": "borg-za-komunalku", "заборгованість за комунальні послуги": "borg-za-komunalku", "борг за комуналку": "borg-za-komunalku",
}

# Головна: 6 обраних статей у секції «Статті» (curated).
FEATURED = ["yak-povernuty-borh", "rozirvannya-shlyubu", "pershyi-dopyt",
            "nezakonne-zvilnennya", "dtp-algorytm", "spadschyna-pryynyaty"]

# Плаваючі кнопки швидкого зв'язку (однакові на всіх сторінках).
FAB_HTML = """<div class="fab" aria-label="Швидкий зв'язок">
  <div class="fab-group">
  <a class="fab-btn fab-call" href="tel:+380934664443" aria-label="Подзвонити">
    <svg viewBox="0 0 24 24"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg>
  </a>
  <a class="fab-btn fab-tg" href="https://t.me/adv_osadko" target="_blank" rel="noopener" aria-label="Telegram">
    <svg viewBox="0 0 24 24"><path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/></svg>
  </a>
  <a class="fab-btn fab-wa" href="https://wa.me/380934664443" target="_blank" rel="noopener" aria-label="WhatsApp">
    <svg viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.885-9.885 9.885M20.52 3.449C18.24 1.245 15.24 0 12.045 0 5.463 0 .104 5.359.101 11.945c0 2.096.548 4.142 1.588 5.945L0 24l6.335-1.652a11.882 11.882 0 005.71 1.446h.005c6.585 0 11.946-5.359 11.949-11.945a11.821 11.821 0 00-3.479-8.4"/></svg>
  </a>
  <a class="fab-btn fab-vb" href="viber://chat?number=%2B380934664443" aria-label="Viber">
    <svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg>
  </a>
  </div>
  <button class="fab-btn fab-toggle" type="button" aria-expanded="false" aria-label="Зв'язатися" onclick="this.parentElement.classList.toggle('open');this.setAttribute('aria-expanded',this.parentElement.classList.contains('open'))">
    <span class="fab-swap"><svg class="fi fi-phone" viewBox="0 0 24 24" fill="currentColor"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg><svg class="fi fi-mail" viewBox="0 0 24 24" fill="currentColor"><path d="M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4.25-8 5-8-5V6l8 5 8-5v2.25z"/></svg><svg class="fi fi-close" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg></span>
  </button>
  <button class="fab-btn fab-top" type="button" onclick="window.scrollTo({top:0,behavior:'smooth'})" aria-label="Нагору">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M6 11l6-6 6 6"/></svg>
  </button>
</div>"""


def esc(s):
    return html.escape(s)


# Максимальна довжина <title>, за якою Google обрізає сніпет у видачі (~60 симв.).
TITLE_MAX = 60
BRAND_SUFFIX = " – адвокат Осадько"   # 18 симв.; коротший за повне ім'я, щоб не різати ключі


def seo_title(base):
    """Заголовок вкладки/сніпета: ключова частина спереду, короткий бренд-суфікс –
    лише якщо разом не перевищує ~60 символів. Інакше залишаємо чистий заголовок,
    щоб ключова фраза не обрізалася у видачі (обрізаний ключ = гірший CTR і позиція)."""
    base = base.strip()
    if len(base) + len(BRAND_SUFFIX) <= TITLE_MAX:
        return esc(base + BRAND_SUFFIX)
    return esc(base)


def plural_uk(n, forms):
    """forms = (one, few, many): 1 стаття / 2 статті / 5 статей."""
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return forms[0]
    if 2 <= n % 10 <= 4 and not (12 <= n % 100 <= 14):
        return forms[1]
    return forms[2]


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def reading_time(body_html):
    words = len(strip_tags(body_html).split())
    return max(2, round(words / 160))


# ---------- ЗАВАНТАЖЕННЯ ДАНИХ ----------
RATES_PATH = os.path.join(ROOT, "content", "rates.json")
_RATES = None
_RATE_TOKEN = re.compile(r"\{\{r:([a-z0-9_]+)\}\}")


def _load_rates():
    """Єдине джерело мінливих сум/ставок – content/rates.json."""
    global _RATES
    if _RATES is None:
        _RATES = {}
        if os.path.exists(RATES_PATH):
            with open(RATES_PATH, encoding="utf-8") as f:
                raw = json.load(f)
            _RATES = {k: v["value"] for k, v in raw.items()
                      if not k.startswith("_") and isinstance(v, dict) and "value" in v}
    return _RATES


def _sub_rates(text):
    """Підставляє токени {{r:КЛЮЧ}} значеннями з rates.json. Невідомий ключ – помилка збірки."""
    rates = _load_rates()

    def repl(m):
        k = m.group(1)
        if k not in rates:
            raise ValueError(f"Невідомий токен ставки {{{{r:{k}}}}} – додайте ключ у content/rates.json")
        return rates[k]

    return _RATE_TOKEN.sub(repl, text)


def _apply_rates(a):
    for b in a.get("blocks", []):
        if "text" in b:
            b["text"] = _sub_rates(b["text"])
        if "items" in b:
            b["items"] = [_sub_rates(i) for i in b["items"]]
    for f in a.get("faq", []):
        if "q" in f:
            f["q"] = _sub_rates(f["q"])
        if "a" in f:
            f["a"] = _sub_rates(f["a"])
    return a


def load_articles():
    arts = []
    for path in glob.glob(os.path.join(CONTENT, "*.json")):
        with open(path, encoding="utf-8") as f:
            a = json.load(f)
        a.setdefault("order", 10_000)
        if a["cat"] not in CATS:
            raise ValueError(f"{path}: невідома категорія '{a['cat']}'")
        _apply_rates(a)
        arts.append(a)
    # Стабільний, детермінований порядок: спочатку за полем order, потім за slug.
    arts.sort(key=lambda a: (a["order"], a["slug"]))
    return arts


# ---------- РЕНДЕР ТІЛА СТАТТІ ----------
def blocks_to_html(blocks):
    out = []
    # «Зміст» перед першим розділом – якщо розділів 3 і більше
    h2s = [b["text"] for b in blocks if b["type"] == "h2"]
    toc_done = len(h2s) < 3
    n = 0
    for b in blocks:
        t = b["type"]
        if t == "h2":
            n += 1
            if not toc_done:
                items = "".join(f'<li><a href="#r{i}">{re.sub(r"<[^>]+>", "", h)}</a></li>'
                                for i, h in enumerate(h2s, 1))
                out.append('  <nav class="art-toc" aria-label="Зміст статті"><b>Зміст</b>'
                           f'<ol>{items}</ol></nav>')
                toc_done = True
            out.append(f'  <h2 class="body-reveal" id="r{n}">{b["text"]}</h2>')
        elif t == "h3":
            out.append(f'  <h3 class="body-reveal">{b["text"]}</h3>')
        elif t == "p":
            out.append(f'  <p class="body-reveal">{b["text"]}</p>')
        elif t in ("ul", "ol"):
            items = "\n".join(f"    <li>{i}</li>" for i in b["items"])
            out.append(f'  <{t} class="body-reveal">\n{items}\n  </{t}>')
        elif t == "seealso":
            links = "".join(
                f'<a href="{it["slug"]}.html">{esc(it["title"])}</a>' for it in b["items"])
            out.append(
                '  <aside class="seealso body-reveal">'
                '<span class="seealso-label">Читайте також</span>'
                f'<span class="seealso-links">{links}</span></aside>')
    return "\n\n".join(out)


_UK_LETTER = "[а-яіїєґ'ʼ’]"
_MORPH_MIN_STEM = 5   # мінімальна незмінна основа слова
_MORPH_MAX_END = 4    # скільки літер закінчення може відрізнятися
_morph_cache = {}


def _morph_pattern(phrase):
    """Регекс, що зіставляє фразу з урахуванням українських відмінкових закінчень.
    Короткі слова (<5 літер) матчаться точно; довші – за основою + змінне закінчення."""
    pat = _morph_cache.get(phrase)
    if pat is not None:
        return pat
    words = phrase.split()
    if len(words) == 1:
        # Однослівні анкори – лише точний збіг (морфологія на одному слові
        # дає хибні збіги через спільні основи різних лексем, напр. завдаток/завдати).
        body = re.escape(phrase)
    else:
        parts = []
        for w in words:
            if len(w) < _MORPH_MIN_STEM:
                parts.append(re.escape(w))
            else:
                stem = w[:max(_MORPH_MIN_STEM, len(w) - 3)]
                parts.append(re.escape(stem) + _UK_LETTER + "{0,%d}" % _MORPH_MAX_END)
        body = r"\s+".join(parts)
    pat = re.compile(r"(?<![\w’ʼ'\-])(" + body + r")(?![\w’ʼ'\-])", re.IGNORECASE)
    _morph_cache[phrase] = pat
    return pat


def _autolink_text(text, cur_slug, valid_slugs, used, terms):
    """Вставляє посилання на першу згадку ключових фраз у рядку тексту."""
    if "<a " in text:
        return text
    for phrase, slug in terms:
        if len(used) >= MAX_AUTOLINKS:
            break
        if slug == cur_slug or slug in used or slug not in valid_slugs:
            continue
        pat = _morph_pattern(phrase)
        m = pat.search(text)
        if not m:
            continue
        before = text[:m.start()]
        if before.count("<a ") > before.count("</a>"):  # уже всередині посилання
            continue
        text = before + f'<a href="{slug}.html">{m.group(1)}</a>' + text[m.end():]
        used.add(slug)
    return text


def autolink_blocks(blocks, cur_slug, valid_slugs):
    """Робить перші згадки ключових фраз (в абзацах і списках) посиланнями на статті."""
    used = set()
    terms = sorted(LINK_TERMS.items(), key=lambda kv: -len(kv[0]))
    out = []
    first_p = True
    for b in blocks:
        if len(used) >= MAX_AUTOLINKS:
            out.append(b)
        elif b["type"] == "p" and first_p:
            # Перший абзац – це відповідь на запит читача: посиланнями його не дробимо.
            first_p = False
            out.append(b)
        elif b["type"] == "p":
            out.append({"type": "p", "text": _autolink_text(b["text"], cur_slug, valid_slugs, used, terms)})
        elif b["type"] in ("ul", "ol"):
            items = [_autolink_text(it, cur_slug, valid_slugs, used, terms) for it in b["items"]]
            out.append({"type": b["type"], "items": items})
        else:
            out.append(b)
    return out


# Кілька формулювань посилання на профільний лендінг. Обираються детерміновано
# за slug (щоб не було дослівного повтору того самого речення на сотнях сторінок –
# інакше однаковий «хвіст» виглядав би шаблонно й спамно). Усі варіанти
# граматично узгоджені з анкором у родовому відмінку («напряму {link}»).
LANDING_CTA_TEMPLATES = [
    'Ця тема належить до напряму {link} – там докладніше про те, з чим я допомагаю та як відбувається робота у таких справах.',
    'Це питання – частина ширшого напряму {link}, у межах якого я супроводжую клієнтів від консультації до результату.',
    'Такі справи я веду в межах напряму {link}: на сторінці послуги описано підхід, етапи роботи й типові ситуації.',
    'Це один із випадків, з якими я працюю в межах напряму {link} – деталі про порядок роботи є на сторінці послуги.',
    'Докладніше про мій підхід до напряму {link} та про те, як будується робота, – на сторінці відповідної послуги.',
]


def closing_blocks(cat, h1, slug=""):
    topic = h1[0].lower() + h1[1:]
    blocks = [
        {"type": "h2", "text": "Чим може допомогти адвокат"},
        {"type": "p", "text": f"Питання, як-от «{topic.rstrip('.')}», рідко бувають типовими: "
                              f"{CAT_NOTE[cat]} Адвокат Олександр Осадько проаналізує вашу ситуацію, "
                              f"чесно оцінить перспективи, підготує документи і візьме на себе спілкування "
                              f"із судом та іншою стороною. Це економить час, гроші й нерви, а головне – "
                              f"підвищує шанси на результат. Щоб отримати пораду саме для вашого випадку, "
                              + NOTE_LINK + "."},
    ]
    lp = landing_for(cat, h1, slug)
    if lp:
        target, phrase = lp
        link = f'<a href="../poslugy/{target}.html">{phrase}</a>'
        tpl = LANDING_CTA_TEMPLATES[zlib.crc32(slug.encode("utf-8")) % len(LANDING_CTA_TEMPLATES)]
        blocks.append({"type": "p", "text": tpl.format(link=link)})
    return blocks


# ---------- INLINE-ФОРМА ЗАЯВКИ (стаття / лендінг) ----------
# Ловить лід прямо там, де читач дочитав і «дозрів», а не відправляє його на
# головну. Той самий релей, що й форми на головній (див. assets/lead-form.js).
LEAD_CTA = """  <section class="lead-cta" id="consult">
    <div class="lead-cta-inner">
      <h2>{heading}</h2>
      <p class="lead-cta-sub">{sub}</p>
      <form class="lead-form js-lead-form" data-source="{source}">
        <label>Ваше ім'я
          <input name="name" type="text" required placeholder="Ім'я" autocomplete="name">
        </label>
        <label>Телефон
          <input name="phone" type="tel" required placeholder="+38 (0__) ___-__-__" inputmode="tel" autocomplete="tel">
        </label>
        <label>Коротко про ситуацію
          <textarea name="message" placeholder="Опишіть ваше питання"></textarea>
        </label>
        <input type="text" name="company" class="hp-field" tabindex="-1" autocomplete="off" aria-hidden="true">
        <button class="btn btn-primary" type="submit">Отримати безкоштовну консультацію</button>
        <p class="form-note">Передзвоню того ж робочого дня. Номер – лише для звʼязку.</p>
        <div class="form-ok">Дякую! Заявку надіслано – передзвоню того ж робочого дня.</div>
      </form>
      <p class="lead-cta-or">Або подзвоніть: <a href="tel:+380934664443">093&nbsp;466&nbsp;44&nbsp;43</a> · <button type="button" class="lead-cta-msg js-pick" aria-haspopup="true" aria-expanded="false" aria-controls="hmMenuHead">написати в месенджер</button></p>
    </div>
  </section>
  <script defer src="../assets/lead-form.js?v=3"></script>"""


def lead_cta_block(title, h1, kind="Стаття", sub=None):
    # Тему беремо до двокрапки – щоб у заклику не тягнути хвіст «: підстави та…».
    base = (h1 or title or "вашого питання").split(":")[0].strip()
    topic = (base[0].lower() + base[1:]).rstrip(".") if base else "вашого питання"
    heading = "Потрібна допомога у вашій ситуації?"
    sub = esc(sub) if sub else (f"Тема «{esc(topic)}» майже завжди має нюанси. Опишіть коротко свій "
           f"випадок – адвокат Олександр Осадько особисто вивчить його, чесно "
           f"оцінить перспективи й підкаже наступні кроки.")
    return (LEAD_CTA.replace("{heading}", heading)
                    .replace("{sub}", sub)
                    .replace("{source}", esc(f"{kind}: {title}")))


def build_faq_html(faq):
    out = []
    for item in faq:
        out.append(f'''    <details>
      <summary>{esc(item["q"])}</summary>
      <p>{esc(item["a"])}</p>
    </details>''')
    return "\n".join(out)


AUTO_ANCHOR_STOP = {
    "адвокат", "юрист", "консультація", "договір", "суд", "заява", "позов",
    "право", "права", "порядок", "питання", "справа", "стаття", "закон",
    "україні", "україна", "як", "що",
}
AUTO_ANCHOR_TAIL = {
    "і", "та", "й", "з", "із", "зі", "у", "в", "на", "за", "до", "для",
    "від", "про", "по", "а", "чи", "о", "як", "що", "цього", "цих",
    "через", "її", "його", "їх", "свого", "своїх", "цим", "цією",
}


def build_auto_anchors(arts):
    """Для статей без ручного анкора генерує анкор із заголовка – ширша перелінковка.
    Додаються лише однозначні (одна ціль) фрази, довші за 13 символів."""
    covered = set(LINK_TERMS.values())
    existing = set(LINK_TERMS.keys())
    cand = {}
    for a in arts:
        if a["slug"] in covered:
            continue
        # Беремо провідну частину заголовка (до двокрапки/тире/дужки/коми) та
        # прибираємо лапки-«ялинки» й друкарські лапки, інакше морфопатерн шукав
        # би їх буквально в тексті й ніколи не збігався (напр. «Декретна» відпустка).
        phrase = re.split(r"[:,––(]", a["h1"].lower())[0]
        phrase = re.sub(r"[«»“”\"]", "", phrase).strip(" .,:;")
        words = phrase.split()[:4]
        if words and words[0] in AUTO_ANCHOR_STOP:
            words = words[1:]
        while words and words[-1] in AUTO_ANCHOR_TAIL:
            words = words[:-1]
        phrase = " ".join(words)
        if len(words) < 2 or len(phrase) < 14 or phrase in existing:
            continue
        cand.setdefault(phrase, set()).add(a["slug"])
    added = 0
    for phrase, slugs in cand.items():
        if len(slugs) == 1:
            LINK_TERMS[phrase] = next(iter(slugs))
            added += 1
    return added


_KW_RE = re.compile(r"[Ѐ-ӿ]{4,}")


def _kw(a):
    return set(_KW_RE.findall((a["title"] + " " + a.get("desc", "")).lower()))


def build_related_html(cur_slug, cat, allmeta):
    cur = next((x for x in allmeta if x["slug"] == cur_slug), None)
    ck = _kw(cur) if cur else set()
    same = [a for a in allmeta if a["cat"] == cat and a["slug"] != cur_slug]
    rest = [a for a in allmeta if a["cat"] != cat and a["slug"] != cur_slug]
    # найрелевантніші з тієї ж теми (за перетином ключових слів) + суміжні з різних категорій
    same.sort(key=lambda a: -len(ck & _kw(a)))
    rest.sort(key=lambda a: -len(ck & _kw(a)))
    diverse, seen = [], set()
    for a in rest:
        if a["cat"] not in seen:
            diverse.append(a)
            seen.add(a["cat"])
        if len(diverse) >= 3:
            break
    pick = same[:3] + diverse
    if len(pick) < 6:
        extra = [a for a in (same + rest) if a not in pick]
        pick += extra[:6 - len(pick)]
    pick = pick[:6]
    out = []
    for a in pick:
        out.append(f'''      <a class="related-card reveal" href="{a['slug']}.html">
        <span class="cat cat-{a['cat']}">{esc(SHORT_CAT[a['cat']])}</span>
        <h3>{esc(a['title'])}</h3>
      </a>''')
    return "\n".join(out)


def build_inline_seealso(cur_slug, cat, allmeta, n=3):
    """Контекстний інлайн-блок «Читайте також» усередині статті – щільніша
    перелінковка незалежно від того, чи трапляються в тексті ключові фрази.
    Обирає найрелевантніші статті за перетином ключових слів; та ж категорія
    отримує невеликий бонус."""
    cur = next((x for x in allmeta if x["slug"] == cur_slug), None)
    if not cur:
        return None
    ck = _kw(cur)
    cands = [a for a in allmeta if a["slug"] != cur_slug]
    cands.sort(key=lambda a: (-(len(ck & _kw(a)) + (1 if a["cat"] == cat else 0)),
                              a["title"]))
    pick = cands[:n]
    if not pick:
        return None
    return {"type": "seealso",
            "items": [{"slug": a["slug"], "title": a["title"]} for a in pick]}


def build_all_seealso(allmeta, n=5, lam=0.4, floor=4):
    """Глобальний, збалансований підбір інлайн-блоків «Читайте також» для всіх
    статей одразу. Замість жадібного вибору топ-N за релевантністю (через що
    «хабові» статті збирали майже всі посилання, а вузькі лишалися сиротами)
    застосовуємо штраф за вже накопичені вхідні посилання (lam) і гарантуємо
    кожній статті мінімум `floor` контекстних вхідних посилань. Результат:
    жодних сиріт, але релевантні хаби все одно отримують більше посилань.
    Повертає dict slug -> блок seealso."""
    kw = {a["slug"]: _kw(a) for a in allmeta}
    cat = {a["slug"]: a["cat"] for a in allmeta}
    title = {a["slug"]: a["title"] for a in allmeta}
    slugs = [a["slug"] for a in allmeta]

    def rel(s, t):
        return len(kw[s] & kw[t]) + (1 if cat[s] == cat[t] else 0)

    inbound = {s: 0 for s in slugs}
    picks = {}
    for s in slugs:
        scored = sorted((t for t in slugs if t != s),
                        key=lambda t: (-(rel(s, t) - lam * inbound[t]), t))
        chosen = scored[:n]
        picks[s] = chosen
        for t in chosen:
            inbound[t] += 1

    # Гарантія мінімуму: «сироти» довставляємо в найрелевантніші статті,
    # витісняючи там найслабше посилання (але не забираючи нижче floor).
    for t in slugs:
        guard = 0
        while inbound[t] < floor and guard < 80:
            guard += 1
            cands = sorted((s for s in slugs if s != t and t not in picks[s]),
                           key=lambda s: -rel(s, t))
            placed = False
            for s in cands:
                worst = max(picks[s], key=lambda x: (inbound[x], -rel(s, x)))
                if inbound[worst] <= floor:
                    continue
                picks[s].remove(worst)
                inbound[worst] -= 1
                picks[s].append(t)
                inbound[t] += 1
                placed = True
                break
            if not placed:
                break

    result = {}
    for s in slugs:
        # Впорядковуємо остаточний список за релевантністю для акуратного вигляду.
        ordered = sorted(picks[s], key=lambda t: (-rel(s, t), title[t]))
        result[s] = {"type": "seealso",
                     "items": [{"slug": t, "title": title[t]} for t in ordered]}
    return result


def inject_seealso(blocks, seealso):
    """Вставляє інлайн-блок перелінковки в середину статті – між розділами,
    приблизно посередині, але не перед першим і не перед завершальними."""
    if not seealso:
        return blocks
    blocks = list(blocks)
    h2i = [i for i, b in enumerate(blocks) if b.get("type") == "h2"]
    if len(h2i) >= 4:
        pos = h2i[2]
    elif len(h2i) >= 2:
        pos = h2i[1]
    else:
        pos = len(blocks)
    blocks.insert(pos, seealso)
    return blocks


def _wordcount(blocks):
    n = 0
    for b in blocks:
        if b.get("type") == "p":
            n += len(strip_tags(b.get("text", "")).split())
        elif b.get("type") in ("ul", "ol"):
            for it in b.get("items", []):
                n += len(strip_tags(it).split())
    return n


def build_jsonld(a, faq):
    slug, cat, title, desc, h1 = a["slug"], a["cat"], a["title"], a["desc"], a["h1"]
    url = ART_BASE_URL + slug + ".html"
    wc = _wordcount(a.get("blocks", [])) + sum(len((it.get("a", "")).split()) for it in faq)
    article = {
        "@type": "Article", "headline": h1[:110], "description": desc, "inLanguage": "uk",
        "image": [BASE_URL + "assets/og-image.jpg"],
        "datePublished": a.get("date_published", "2026-07-01"),
        "dateModified": a.get("date_modified", "2026-07-11"),
        "articleSection": CATS[cat],
        "wordCount": wc,
        "isAccessibleForFree": True,
        "author": author_person_ld(),
        "publisher": {
            "@type": "Organization", "name": "Адвокат Олександр Осадько",
            "logo": {"@type": "ImageObject", "url": BASE_URL + "assets/logo-mark.png"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
    }
    crumbs = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": "Статті", "item": ART_BASE_URL},
            {"@type": "ListItem", "position": 3, "name": CATS[cat], "item": ART_BASE_URL + cat + ".html"},
            {"@type": "ListItem", "position": 4, "name": title, "item": url},
        ],
    }
    faqpage = {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": item["q"],
             "acceptedAnswer": {"@type": "Answer", "text": item["a"]}}
            for item in faq
        ],
    }
    graph = {"@context": "https://schema.org", "@graph": [article, crumbs, faqpage]}
    return json.dumps(graph, ensure_ascii=False)


ARTICLE_PAGE = """<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script>document.documentElement.classList.add('js')</script>
  <script defer src="../assets/ga.js?v=12"></script>
  <title>{titletag}</title>
  <meta name="description" content="{desc}">
  <meta name="keywords" content="{kw}">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="{robots}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta property="og:site_name" content="Адвокат Олександр Осадько">
  <meta property="og:locale" content="uk_UA">
  <meta property="og:image" content="{ogimg}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{ogimg}">
  <link rel="icon" type="image/png" href="../assets/logo-mark.png">
  <link rel="preload" as="font" type="font/woff2" href="../assets/fonts/ptserif.woff2" crossorigin>
  <link rel="preload" as="font" type="font/woff2" href="../assets/fonts/ptsans.woff2" crossorigin>
  <link rel="preload" as="font" type="font/woff2" href="../assets/fonts/oswald.woff2" crossorigin>
  <link rel="stylesheet" href="../css/fonts.css?v=5">
  <link rel="stylesheet" href="../css/style.css?v=148">
  <script>(function(){{try{{var t=localStorage.getItem('theme')||'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
  <script defer src="../assets/header-scroll.js?v=16"></script>
  <script defer src="../assets/callback-popup.js?v=23"></script>
  <script type="application/ld+json">{jsonld}</script>
</head>
<body>
<a class="skip-link" href="#main">Перейти до вмісту</a>

<header class="site-header">
  <div class="container header-inner">
    <a href="../" class="brand">
      <span class="brand-mark"><img src="../assets/logo-mark.png" alt="Логотип адвоката Осадька" width="36" height="36"></span>
      Адвокат Осадько Олександр
    </a>
    <nav class="site-nav" id="nav">
      <a href="../pro-advokata/">Про мене</a>
      <a href="../poslugy/">Послуги</a>
      <a href="../articles/">Статті</a>
      <a href="../kontakty/">Контакти</a>
      <a href="../#contacts" class="nav-cta">Консультація</a>
    </nav>
    <button class="theme-toggle" id="themeToggle" type="button" aria-label="Змінити тему (день/ніч)">
      <svg class="i-moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>
    </button>
    <button class="nav-toggle" id="navToggle" type="button" aria-label="Відкрити меню" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>

<main id="main" class="article-page">
  <nav class="crumbs" aria-label="Хлібні крихти">
    <a href="../">Головна</a><span>/</span>
    <a href="./">Статті</a><span>/</span>
    <a href="{cat}.html">{catname}</a><span>/</span>
    <span class="cur">{crumb}</span>
  </nav>
  <span class="cat cat-{cat}">{catname}</span>
  <h1>{h1}</h1>
  <p class="meta-line">Оновлено: {date} · <span>⏱ {read} хв читання</span> · <a href="#author">Адвокат Олександр Осадько, к.&nbsp;ю.&nbsp;н.</a></p>

{body}

  <h2 id="faq">Часті запитання</h2>
  <div class="faq">
{faq}
  </div>

  <p class="article-note">
    Ця стаття має загальний інформаційний характер і не є юридичною
    консультацією. Кожна ситуація індивідуальна – щоб отримати пораду саме для
    вашого випадку, <a href="../#contacts">зв'яжіться з адвокатом</a>.
  </p>

{author}

{leadcta}

  <aside class="related">
    <h2>Читайте також</h2>
    <div class="related-grid">
{related}
    </div>
  </aside>

</main>

{fab}

<footer class="site-footer">
  <div class="container footer-inner">
    <span class="brand">
      <span class="brand-mark" style="width:28px;height:28px"><img src="../assets/logo-mark.png" alt="" width="28" height="28" loading="lazy" decoding="async"></span>
      Адвокат Осадько Олександр
    </span>
    <span>© <span id="year"></span> Адвокат Олександр Осадько · <a href="../privacy/">Політика конфіденційності</a></span>
  </div>
</footer>

<script>
  document.getElementById('year').textContent = new Date().getFullYear();
  // Плавна поява тексту статті та карток при гортанні
  const io = new IntersectionObserver((es) => {
    es.forEach(x => { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll('.body-reveal, .reveal').forEach(el => io.observe(el));
</script>

</body>
</html>
"""


def render_article(a, allmeta, seealso_map=None):
    faq = a.get("faq", [])
    valid = {x["slug"] for x in allmeta}
    seealso = (seealso_map.get(a["slug"]) if seealso_map is not None
               else build_inline_seealso(a["slug"], a["cat"], allmeta))
    body_blocks = inject_seealso(a["blocks"], seealso)
    full_blocks = autolink_blocks(body_blocks, a["slug"], valid) + closing_blocks(a["cat"], a["h1"], a["slug"])
    body = blocks_to_html(full_blocks)
    kw = f"{a['title'].lower()}, адвокат, юрист, {KW_BASE[a['cat']]}, Україна, консультація адвоката"
    repl = {
        "{titletag}": seo_title(a.get("seo_title") or a["title"]),
        # "noindex": true у JSON статті – сторінка лишається на сайті, але закрита від пошуковиків
        "{robots}": "noindex, follow" if a.get("noindex") else "index, follow",
        "{title}": esc(a["title"]), "{desc}": esc(a["desc"]), "{kw}": esc(kw),
        "{url}": ART_BASE_URL + a["slug"] + ".html", "{jsonld}": build_jsonld(a, faq),
        "{cat}": a["cat"], "{catname}": CATS[a["cat"]], "{crumb}": esc(a["title"]),
        "{ogimg}": BASE_URL + "assets/og-image.jpg",
        "{h1}": esc(a["h1"]), "{date}": date_label(a.get("date_modified")), "{read}": str(reading_time(body)),
        "{body}": body, "{faq}": build_faq_html(faq), "{related}": build_related_html(a["slug"], a["cat"], allmeta),
        "{leadcta}": lead_cta_block(a["title"], a["h1"]),
        "{author}": author_box_html(),
        "{fab}": FAB_HTML,
    }
    page = ARTICLE_PAGE
    for k, v in repl.items():
        page = page.replace(k, v)
    return page


# ---------- СТОРІНКА-РЕДИРЕКТ (дубль → канонічна стаття) ----------
# Дублі-транслітерації (напр. zmina-tsilovoho-/zmina-cilovoho-) шкодять SEO:
# Google бачить дві сторінки, що конкурують за той самий запит. Дубль позначається
# у своєму JSON полем "redirect_to": "<slug-канонічної>", і білдер рендерить на його
# місці сторінку-редирект: rel=canonical + миттєвий meta refresh + JS на (без noindex –
# інакше GSC показує «Виключено тегом noindex» як помилку; Google сам трактує refresh=0 як переспрямування)
# канонічну. Це еквівалент 301 для статики GitHub Pages – старі URL і зовнішні
# посилання не ламаються, а вся вага консолідується на одній сторінці.
REDIRECT_PAGE = """<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link rel="canonical" href="{target_abs}">
  <meta http-equiv="refresh" content="0; url={target_rel}">
  <script>location.replace("{target_rel}");</script>
  <style>body{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;max-width:32rem;margin:20vh auto;padding:0 1.25rem;text-align:center;color:#1a1a1a;line-height:1.6}a{color:#0a58ca}</style>
</head>
<body>
  <p>Цю статтю об'єднано з актуальною версією.</p>
  <p><a href="{target_rel}">Перейти до статті «{target_title}»</a></p>
</body>
</html>
"""


def render_redirect(a, target_title):
    slug = a["redirect_to"]
    repl = {
        "{title}": esc(a.get("title", target_title)),
        "{target_abs}": ART_BASE_URL + slug + ".html",
        "{target_rel}": slug + ".html",
        "{target_title}": esc(target_title),
    }
    page = REDIRECT_PAGE
    for k, v in repl.items():
        page = page.replace(k, v)
    return page


# ---------- КАТАЛОГ articles/index.html ----------
def render_catalog(arts):
    n = len(arts)
    groups_html = []
    for cat in ORDER:
        items = [a for a in arts if a["cat"] == cat]
        if not items:
            continue
        cards = []
        for a in items:
            _date = a.get("date_published") or a.get("date_modified") or ""
            cards.append(f'''      <a class="mini-card reveal" href="{a['slug']}.html" data-cat="{cat}" data-date="{_date}" data-pop="{a.get('_pop', 0)}" data-title="{esc(a['title'].lower())}">
        <span class="cat cat-{cat}">{esc(SHORT_CAT[cat])}</span>
        <h3>{esc(a['title'])}</h3>
        <p>{esc(a['desc'])}</p>
        <span class="more">Читати →</span>
      </a>''')
        groups_html.append(f'''    <div class="cat-group" data-cat="{cat}">
      <div class="cat-group-head">
        <span class="cat cat-{cat}">{esc(SHORT_CAT[cat])}</span>
        <h2><a href="{cat}.html">{esc(CATS[cat])}</a></h2>
        <span class="count">{len(items)} {plural_uk(len(items), ("стаття","статті","статей"))}</span>
      </div>
      <div class="cat-grid">
{chr(10).join(cards)}
      </div>
    </div>''')

    filter_btns = ['      <button class="active" data-f="all">Усі</button>']
    for cat in ORDER:
        if any(a["cat"] == cat for a in arts):
            filter_btns.append(f'      <button data-f="{cat}">{esc(SHORT_CAT[cat])}</button>')

    materials = plural_uk(n, ("матеріал", "матеріали", "матеріалів"))
    return f'''<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script defer src="../assets/ga.js?v=12"></script>
  <title>Статті – Олександр Осадько, адвокат</title>
  <meta name="description" content="Статті адвоката Олександра Осадька: борги й договори, сімейне право, трудові спори, кримінальні справи, ДТП, нерухомість, бізнес, судовий процес.">
  <link rel="canonical" href="{ART_BASE_URL}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="Статті – адвокат Олександр Осадько">
  <meta property="og:url" content="{ART_BASE_URL}">
  <meta property="og:site_name" content="Адвокат Олександр Осадько">
  <meta property="og:image" content="{BASE_URL}assets/og-image.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{BASE_URL}assets/og-image.jpg">
  <link rel="icon" type="image/png" href="../assets/logo-mark.png">
  <link rel="stylesheet" href="../css/fonts.css?v=5">
  <link rel="stylesheet" href="../css/style.css?v=148">
  <script>(function(){{try{{var t=localStorage.getItem('theme')||'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
  <script defer src="../assets/header-scroll.js?v=16"></script>
  <script defer src="../assets/callback-popup.js?v=23"></script>
  <script type="application/ld+json">{{"@context":"https://schema.org","@type":"CollectionPage","name":"Статті адвоката Олександра Осадька","description":"Юридичні статті простою мовою: борги, сімейне, трудове, кримінальне право, ДТП, нерухомість, бізнес.","url":"{ART_BASE_URL}","inLanguage":"uk","isPartOf":{{"@type":"WebSite","name":"Адвокат Олександр Осадько","url":"{BASE_URL}"}}}}</script>
</head>
<body>
<a class="skip-link" href="#main">Перейти до вмісту</a>

<header class="site-header">
  <div class="container header-inner">
    <a href="../" class="brand">
      <span class="brand-mark"><img src="../assets/logo-mark.png" alt="Логотип адвоката Осадька" width="36" height="36"></span>
      Адвокат Осадько Олександр
    </a>
    <nav class="site-nav" id="nav">
      <a href="../pro-advokata/">Про мене</a>
      <a href="../poslugy/">Послуги</a>
      <a href="./">Статті</a>
      <a href="../kontakty/">Контакти</a>
      <a href="../#contacts" class="nav-cta">Консультація</a>
    </nav>
    <button class="theme-toggle" id="themeToggle" type="button" aria-label="Змінити тему (день/ніч)">
      <svg class="i-moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>
    </button>
    <button class="nav-toggle" id="navToggle" type="button" aria-label="Відкрити меню" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>

<main id="main">
  <section class="catalog-hero">
    <div class="container">
      <a href="../" class="back-link">← На головну</a>
      <h1>Статті</h1>
      <p>Пояснюю правові питання простою мовою – {n} {materials} про борги, сім'ю, роботу, кримінальні справи, ДТП, нерухомість і бізнес. Оберіть тему нижче.</p>
      <input type="search" id="q" class="catalog-search" placeholder="🔍 Пошук статті за темою або ключовим словом…" autocomplete="off" aria-label="Пошук статей">
      <div class="cat-filter" id="filter">
{chr(10).join(filter_btns)}
      </div>
      <div class="sort-bar">
        <span class="sort-label">Сортувати:</span>
        <div class="cat-filter sort-filter" id="sort" role="group" aria-label="Сортування статей">
          <button class="active" data-s="topic">За темами</button>
          <button data-s="new">Спершу нові</button>
          <button data-s="old">Спершу давні</button>
          <button data-s="pop">Популярні</button>
          <button data-s="az">А–Я</button>
        </div>
      </div>
    </div>
  </section>

  <section class="catalog">
    <div class="container" id="groups">
{chr(10).join(groups_html)}
      <div class="cat-grid flat-grid" id="flatGrid" hidden></div>
      <p class="no-results" id="noResults" hidden>За вашим запитом нічого не знайдено. Спробуйте інші слова або оберіть тему вище.</p>
    </div>
  </section>
</main>

{FAB_HTML}

<footer class="site-footer">
  <div class="container footer-inner">
    <span class="brand">
      <span class="brand-mark" style="width:28px;height:28px"><img src="../assets/logo-mark.png" alt="" width="28" height="28" loading="lazy" decoding="async"></span>
      Адвокат Осадько Олександр
    </span>
    <span>© <span id="year"></span> Адвокат Олександр Осадько · <a href="../privacy/">Політика конфіденційності</a></span>
  </div>
</footer>

<script>
  document.getElementById('year').textContent = new Date().getFullYear();
  // Фільтр за категоріями + живий пошук + сортування
  const q = document.getElementById('q');
  const btns = document.querySelectorAll('#filter button');
  const sortBtns = document.querySelectorAll('#sort button');
  const groups = document.querySelectorAll('#groups .cat-group');
  const flat = document.getElementById('flatGrid');
  const noRes = document.getElementById('noResults');
  const cards = Array.prototype.slice.call(document.querySelectorAll('.mini-card'));
  cards.forEach(c => {{ c._home = c.parentElement; }});
  let activeCat = 'all';
  let sortMode = 'topic';
  const uk = (a, b) => a.localeCompare(b, 'uk');
  const cmp = {{
    new: (a, b) => (b.dataset.date).localeCompare(a.dataset.date) || uk(a.dataset.title, b.dataset.title),
    old: (a, b) => (a.dataset.date).localeCompare(b.dataset.date) || uk(a.dataset.title, b.dataset.title),
    pop: (a, b) => (+b.dataset.pop) - (+a.dataset.pop) || uk(a.dataset.title, b.dataset.title),
    az:  (a, b) => uk(a.dataset.title, b.dataset.title),
  }};
  function layout() {{
    if (sortMode === 'topic') {{
      cards.forEach(c => {{ if (c.parentElement !== c._home) c._home.appendChild(c); }});
      flat.hidden = true;
    }} else {{
      cards.slice().sort(cmp[sortMode]).forEach(c => flat.appendChild(c));
      flat.hidden = false;
      groups.forEach(g => {{ g.style.display = 'none'; }});
    }}
    apply();
  }}
  function apply() {{
    const term = (q.value || '').trim().toLowerCase();
    let total = 0;
    cards.forEach(card => {{
      const catOk = (activeCat === 'all' || card.dataset.cat === activeCat);
      const vis = catOk && (term === '' || card.textContent.toLowerCase().includes(term));
      card.style.display = vis ? '' : 'none';
      if (vis) {{ card.classList.add('in'); total++; }}
    }});
    if (sortMode === 'topic') {{
      groups.forEach(g => {{
        const shown = Array.prototype.some.call(g.querySelectorAll('.mini-card'), c => c.style.display !== 'none');
        g.style.display = shown ? '' : 'none';
      }});
    }}
    noRes.hidden = total !== 0;
  }}
  btns.forEach(b => b.addEventListener('click', () => {{
    btns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    activeCat = b.dataset.f;
    apply();
  }}));
  sortBtns.forEach(b => b.addEventListener('click', () => {{
    sortBtns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    sortMode = b.dataset.s;
    layout();
  }}));
  q.addEventListener('input', apply);
  // Поява при скролі
  const io = new IntersectionObserver((e) => {{
    e.forEach(x => {{ if (x.isIntersecting) {{ x.target.classList.add('in'); io.unobserve(x.target); }} }});
  }}, {{ threshold: 0.08 }});
  document.querySelectorAll('.reveal').forEach(el => io.observe(el));
</script>
</body>
</html>
'''



# Вступи тематичних сторінок: що варто знати одразу + з яких статей почати.
# Унікальний текст робить хаб корисною сторінкою, а не голим переліком посилань.
# «facts» – лише норми, що рідко змінюються; «start» – slug-и ключових статей теми.
CAT_INTRO = {
    "civil": {
        "lead": "Більшість цивільних спорів – це гроші: борг за розпискою, неповернута передоплата, зіпсована річ, "
                "неякісна послуга. Результат зазвичай залежить не від того, хто правий, а від того, що можна довести документами.",
        "facts": ["Загальна позовна давність – три роки. Пропуск строку суд застосовує лише за заявою відповідача.",
                  "За прострочення грошового боргу можна стягнути ще й 3% річних та інфляційні втрати (ст. 625 ЦК).",
                  "Якщо борг безспірний і підтверджений документами, швидший шлях – судовий наказ, а не позов."],
        "start": ["rozpyska-pro-pozyku", "sudovyi-nakaz", "pretenziya", "pozovna-davnist", "vidshkoduvannya-shkody", "zahyst-spozhyvachiv"]},
    "family": {
        "lead": "У сімейних справах рішення суду визначає життя на роки вперед: з ким житиме дитина, хто й скільки платить, "
                "кому залишиться квартира. Тому тут важливо не поспішати з підписами й одразу розуміти, на що ви маєте право.",
        "facts": ["Шлюб розривають через РАЦС, якщо в подружжя немає дітей і обоє згодні; якщо діти є – через суд.",
                  "Аліменти на одну дитину – зазвичай чверть доходу, на двох – третина, на трьох і більше – половина.",
                  "Майно, набуте у шлюбі, за загальним правилом ділиться порівну – незалежно від того, на кого воно оформлене."],
        "start": ["rozirvannya-shlyubu", "alimenty-na-dytynu", "podil-maina-podruzhzhya", "mistse-prozhyvannya-dytyny",
                  "stiahnennia-zaborhovanosti-alimenty", "pozbavlennya-batkivskyh-prav"]},
    "labor": {
        "lead": "У трудових спорах головний ворог працівника – час. Строки на звернення до суду тут найкоротші, "
                "а роботодавець зазвичай має юриста й готові документи.",
        "facts": ["Оскаржити звільнення можна протягом місяця з дня вручення копії наказу.",
                  "Для більшості інших трудових спорів строк – три місяці, але для вимог про стягнення зарплати "
                  "Конституційний Суд у грудні 2025 року визнав це обмеження неконституційним.",
                  "У справах про поновлення на роботі та стягнення зарплати працівник не платить судовий збір."],
        "start": ["nezakonne-zvilnennya", "nevyplata-zarplaty", "zvilnennya-vlasne-bazhannya", "kompensatsiia-vidpustka",
                  "neoformleni-trudovi-vidnosyny", "mobinh-na-roboti"]},
    "criminal": {
        "lead": "У кримінальному провадженні найважливіші перші години й перші слова. Те, що сказано без адвоката "
                "на першому допиті, потім складно виправити, тому спершу – захисник, потім – пояснення.",
        "facts": ["Право на захисника виникає з моменту затримання; до його прибуття можна нічого не пояснювати.",
                  "Ніхто не зобовʼязаний свідчити проти себе та близьких родичів (ст. 63 Конституції).",
                  "Без ухвали суду затриманого можуть тримати не довше 72 годин."],
        "start": ["zatrymannya", "pershyi-dopyt", "obshuk", "zapobizhnyi-zahid", "zayava-pro-zlochyn", "poterpilyi-prava"]},
    "military": {
        "lead": "Питання мобілізації й служби регулюються десятками актів, які часто змінюються. Рішення ТЦК, ВЛК "
                "чи командира можна оскаржити, але діяти треба швидко й письмово.",
        "facts": ["Усі звернення до ТЦК і частини подавайте письмово, з відміткою про отримання або поштою з описом.",
                  "Рішення, дії та бездіяльність ТЦК оскаржують до адміністративного суду.",
                  "Відстрочку не надають автоматично: її оформлюють за заявою з підтвердними документами."],
        "start": ["vidstrochka-mobilizatsiya", "oskarzhennia-tck", "vlk-oskarzhennia", "bronjuvannia-vid-mobilizatsii",
                  "szch-vidpovidalnist", "vyplaty-viyskovym-ubd"]},
    "auto": {
        "lead": "У справах про ДТП і порушення на дорозі результат найчастіше залежить від процедури: як склали протокол, "
                "що є на відео, чи дотримано порядок огляду. Помилки поліції – підстава закрити справу.",
        "facts": ["Постанову поліції про штраф можна оскаржити протягом 10 днів з дня її вручення.",
                  "За ст. 130 КУпАП стягнення можна накласти лише протягом року з дня порушення.",
                  "Після ДТП зафіксуйте місце події на фото й відео до того, як прибирати автомобілі."],
        "start": ["st-130-kupap", "ogljad-na-spjaninnja", "dtp-algorytm", "oskarzhennia-shtrafu", "strahove-vidshkoduvannya", "pozbavlennya-prav"]},
    "realty": {
        "lead": "Помилки з нерухомістю і спадщиною найдорожчі: угоду чи заповіт можуть оскаржити через роки. "
                "Більшість проблем видно ще до підписання, якщо перевірити документи.",
        "facts": ["На прийняття спадщини є шість місяців від дня смерті спадкодавця.",
                  "Право власності на нерухомість виникає з моменту державної реєстрації, а не підписання договору.",
                  "Перед купівлею перевіряйте обтяження, арешти й судові спори щодо обʼєкта та продавця."],
        "start": ["spadschyna-pryynyaty", "zapovit", "spory-pro-spadschynu", "kupivlya-kvartyry", "daruvannya-neruhomosti", "zemelni-spory"]},
    "business": {
        "lead": "Для бізнесу юридична робота – це гроші: вчасно стягнутий борг, договір без прогалин, перевірка без штрафу. "
                "Дешевше передбачити ризик у договорі, ніж потім судитися.",
        "facts": ["Спори між компаніями й підприємцями розглядають господарські суди.",
                  "До суми боргу додаються пеня (якщо вона є в договорі), 3% річних та інфляційні втрати.",
                  "Витрати на адвоката у разі виграшу суд стягує з іншої сторони."],
        "start": ["stiahnennia-borhu-kontragent", "yak-uklasty-dohovir", "dohovir-postachannya", "podatkova-perevirka",
                  "reyestratsiya-fop", "likvidatsiya-pidpryyemstva"]},
    "admin": {
        "lead": "Судитися з державою можна й треба: відмови, штрафи та бездіяльність органів влади оскаржують "
                "в адміністративному суді. Тут довести правомірність рішення має сам орган, а не ви.",
        "facts": ["Загальний строк звернення до адміністративного суду – шість місяців.",
                  "Постанову у справі про адміністративне правопорушення оскаржують протягом 10 днів.",
                  "Обовʼязок довести законність свого рішення лежить на органі влади (ст. 77 КАСУ)."],
        "start": ["administratyvnyi-pozov", "bezdiyalnist-organu", "vidmova-administratyvna-posluha", "administratyvnyi-aresht",
                  "shkoda-vid-derzhorganu", "dostup-do-publichnoi-informatsii"]},
    "social": {
        "lead": "Пенсійний фонд і соцзахист часто відмовляють через формальності: не той запис у трудовій, немає довідки, "
                "не зарахували період. Такі відмови оскаржують у суді, і стаж можна підтвердити іншими доказами.",
        "facts": ["Відмову оформлюють письмово – вимагайте рішення з причиною, без нього суду нічого оскаржувати.",
                  "Строк звернення до суду – шість місяців від дня, коли ви дізналися про порушення.",
                  "Стаж без запису в трудовій підтверджують довідками, архівними даними й показаннями свідків."],
        "start": ["pererahunok-pensii", "vidmova-u-pensii", "pidtverdzhennia-stazhu", "vyplaty-vpo", "invalidnist-msek", "subsydiya"]},
    "process": {
        "lead": "Суд – це процедура зі строками. Правильна позиція програє, якщо пропущено строк, не сплачено збір "
                "або доказ подано запізно. Тут зібрано все про те, як проходить справа від позову до виконання рішення.",
        "facts": ["На апеляційну скаргу є 30 днів на рішення і 15 днів на ухвалу.",
                  "Докази подають разом із позовом або відзивом; пізніше суд може їх не прийняти.",
                  "Рішення суду саме не виконується: потрібен виконавчий лист і заява виконавцю."],
        "start": ["yak-podaty-pozov", "sudovi-vytraty", "apelyatsiya", "vykonavche-provadzhennya", "zabezpechennya-pozovu", "zaochne-rishennia"]},
}
# Послуга, на яку веде вступ теми (доповнює LANDING_FOR_CAT там, де його немає).
HUB_LANDING = {"auto": ("st-130-kupap", "Послуга: захист водіїв за ст. 130 КУпАП")}
HUB_LAND_NAME = {"tsyvilne-pravo": "цивільні спори та стягнення боргів", "rozluchennia": "розлучення та аліменти",
                 "kryminalnyi-zahyst": "кримінальний захист", "tck": "спори з ТЦК",
                 "pensiine-sotsialne": "пенсійні та соціальні спори"}

# ---------- ТЕМАТИЧНА СТОРІНКА-ХАБ articles/<cat>.html ----------
def render_hub(cat, arts):
    items = [a for a in arts if a["cat"] == cat]
    n = len(items)
    # Вступ теми: коротко про головне, ключові норми і статті, з яких почати.
    intro_html = ""
    ci = CAT_INTRO.get(cat)
    if ci:
        by_slug = {x["slug"]: x for x in items}
        starts = [by_slug[sl] for sl in ci["start"] if sl in by_slug]
        land = HUB_LANDING.get(cat)
        if not land and LANDING_FOR_CAT.get(cat):
            land = (LANDING_FOR_CAT[cat][0], "Послуга: " + HUB_LAND_NAME.get(LANDING_FOR_CAT[cat][0], "допомога адвоката"))
        intro_html = (
            '  <section class="hub-intro">\n    <div class="container hub-intro-grid">\n'
            '      <div>\n'
            f'        <p class="hub-lead">{esc(ci["lead"])}</p>\n'
            '        <h2 class="hub-h">Що варто знати одразу</h2>\n'
            '        <ul class="hub-facts">\n'
            + "".join(f'          <li>{esc(f)}</li>\n' for f in ci["facts"])
            + '        </ul>\n'
            + (f'        <p class="hub-land"><a href="../poslugy/{land[0]}.html">{esc(land[1])} →</a></p>\n' if land else "")
            + '      </div>\n'
            '      <div>\n'
            '        <h2 class="hub-h">З чого почати</h2>\n'
            '        <ol class="hub-start">\n'
            + "".join(f'          <li><a href="{x["slug"]}.html">{esc(x["h1"])}</a></li>\n' for x in starts)
            + '        </ol>\n'
            '      </div>\n'
            '    </div>\n  </section>\n'
        )
    cards = []
    for a in items:
        cards.append(f'''      <a class="mini-card reveal" href="{a['slug']}.html">
        <span class="cat cat-{cat}">{esc(SHORT_CAT[cat])}</span>
        <h3>{esc(a['title'])}</h3>
        <p>{esc(a['desc'])}</p>
        <span class="more">Читати →</span>
      </a>''')
    others = "\n".join(
        f'        <a class="cat cat-{c}" href="{c}.html">{esc(SHORT_CAT[c])}</a>'
        for c in ORDER if c != cat and any(x["cat"] == c for x in arts)
    )
    url = ART_BASE_URL + cat + ".html"
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": CATS[cat], "description": CAT_DESC[cat],
         "inLanguage": "uk", "url": url},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": "Статті", "item": ART_BASE_URL},
            {"@type": "ListItem", "position": 3, "name": CATS[cat], "item": url},
        ]},
    ]}, ensure_ascii=False)
    return f'''<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script defer src="../assets/ga.js?v=12"></script>
  <title>{esc(CATS[cat])} – адвокат Осадько</title>
  <meta name="description" content="{esc(CAT_DESC[cat])}">
  <meta name="keywords" content="{esc(KW_BASE[cat])}, адвокат, юрист, Україна">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="index, follow">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(CATS[cat])} – статті адвоката">
  <meta property="og:description" content="{esc(CAT_DESC[cat])}">
  <meta property="og:url" content="{url}">
  <meta property="og:site_name" content="Адвокат Олександр Осадько">
  <meta property="og:locale" content="uk_UA">
  <meta property="og:image" content="{BASE_URL}assets/og-image.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{BASE_URL}assets/og-image.jpg">
  <link rel="icon" type="image/png" href="../assets/logo-mark.png">
  <link rel="stylesheet" href="../css/fonts.css?v=5">
  <link rel="stylesheet" href="../css/style.css?v=148">
  <script>(function(){{try{{var t=localStorage.getItem('theme')||'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
  <script defer src="../assets/header-scroll.js?v=16"></script>
  <script defer src="../assets/callback-popup.js?v=23"></script>
  <script type="application/ld+json">{jsonld}</script>
</head>
<body>
<a class="skip-link" href="#main">Перейти до вмісту</a>

<header class="site-header">
  <div class="container header-inner">
    <a href="../" class="brand">
      <span class="brand-mark"><img src="../assets/logo-mark.png" alt="Логотип адвоката Осадька" width="36" height="36"></span>
      Адвокат Осадько Олександр
    </a>
    <nav class="site-nav" id="nav">
      <a href="../pro-advokata/">Про мене</a>
      <a href="../poslugy/">Послуги</a>
      <a href="./">Статті</a>
      <a href="../kontakty/">Контакти</a>
      <a href="../#contacts" class="nav-cta">Консультація</a>
    </nav>
    <button class="theme-toggle" id="themeToggle" type="button" aria-label="Змінити тему (день/ніч)">
      <svg class="i-moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>
    </button>
    <button class="nav-toggle" id="navToggle" type="button" aria-label="Відкрити меню" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>

<main id="main">
  <section class="catalog-hero">
    <div class="container">
      <nav class="crumbs" aria-label="Хлібні крихти">
        <a href="../">Головна</a><span>/</span>
        <a href="./">Статті</a><span>/</span>
        <span class="cur">{esc(CATS[cat])}</span>
      </nav>
      <span class="cat cat-{cat}">{esc(SHORT_CAT[cat])}</span>
      <h1>{esc(CATS[cat])}</h1>
      <p>{esc(CAT_DESC[cat])} Усього {n} {plural_uk(n, ("стаття", "статті", "статей"))}.</p>
    </div>
  </section>

{intro_html}
  <section class="catalog">
    <div class="container">
      <h2 class="hub-h hub-all">Усі статті теми</h2>
      <div class="cat-grid">
{chr(10).join(cards)}
      </div>
      <div class="hub-others">
        <span class="hub-others-label">Інші теми:</span>
{others}
      </div>
    </div>
  </section>
</main>

{FAB_HTML}

<footer class="site-footer">
  <div class="container footer-inner">
    <span class="brand">
      <span class="brand-mark" style="width:28px;height:28px"><img src="../assets/logo-mark.png" alt="" width="28" height="28" loading="lazy" decoding="async"></span>
      Адвокат Осадько Олександр
    </span>
    <span>© <span id="year"></span> Адвокат Олександр Осадько · <a href="../privacy/">Політика конфіденційності</a></span>
  </div>
</footer>

<script>
  document.getElementById('year').textContent = new Date().getFullYear();
  const io = new IntersectionObserver((e) => {{
    e.forEach(x => {{ if (x.isIntersecting) {{ x.target.classList.add('in'); io.unobserve(x.target); }} }});
  }}, {{ threshold: 0.08 }});
  document.querySelectorAll('.reveal').forEach(el => io.observe(el));
</script>
</body>
</html>
'''


# ---------- ОНОВЛЕННЯ ЛІЧИЛЬНИКА НА ГОЛОВНІЙ ----------
def update_homepage_count(n):
    """Оновлює лише кількість статей на index.html (обрані картки лишаються без змін)."""
    idx_path = os.path.join(ROOT, "index.html")
    with open(idx_path, encoding="utf-8") as f:
        idx = f.read()
    materials = plural_uk(n, ("матеріал", "матеріали", "матеріалів"))
    articles_word = plural_uk(n, ("статтю", "статті", "статей"))
    idx, c1 = re.subn(r'Усього <span class="stat-count"[^>]*>\d+</span> матеріал\w* за темами\.',
                      f'Усього <span class="stat-count" data-to="{n}">{n}</span> {materials} за темами.', idx)
    idx, c2 = re.subn(r'Переглянути всі <span class="stat-count"[^>]*>\d+</span> стат\w+ →',
                      f'Переглянути всі <span class="stat-count" data-to="{n}">{n}</span> {articles_word} →', idx)
    with open(idx_path, "w", encoding="utf-8") as f:
        f.write(idx)
    return c1, c2


# ---------- SITEMAP + ROBOTS ----------
def write_sitemap(arts, landings=None):
    import datetime
    landings = landings or []
    today = datetime.date.today().isoformat()
    cats_present = [c for c in ORDER if any(a["cat"] == c for a in arts)]
    # (loc, lastmod, changefreq, priority)
    # Каталожні сторінки – у вигляді директорій (з кінцевою «/»), а не index.html:
    # GitHub Pages перенаправляє /dir/index.html → /dir/, тож index.html-URL у мапі
    # створювали б у Search Console «Сторінку з переадресацією».
    entries = [
        (BASE_URL, today, "weekly", "1.0"),
        (ART_BASE_URL, today, "weekly", "0.8"),
        (BASE_URL + "kontakty/", today, "monthly", "0.6"),
        (BASE_URL + "pro-advokata/", today, "monthly", "0.6"),
        (BASE_URL + "kalkulyator-sudovoho-zboru/", today, "monthly", "0.7"),
        (BASE_URL + "vartist/", today, "monthly", "0.7"),
        (BASE_URL + "privacy/", "2026-07-01", "yearly", "0.3"),
    ]
    if landings:
        entries.append((POSLUGY_BASE_URL, today, "monthly", "0.7"))
    # Посадкові лендінги послуг – вищий пріоритет (конверсійні сторінки).
    entries += [(POSLUGY_BASE_URL + l["slug"] + ".html",
                 l.get("date_modified") or today, "monthly", "0.8") for l in landings]
    entries += [(ART_BASE_URL + c + ".html", today, "weekly", "0.7") for c in cats_present]
    # Для кожної статті – її РЕАЛЬНА дата зміни (точний сигнал свіжості для Google,
    # а не однакова дата збірки на всіх сторінках).
    for a in arts:
        lm = a.get("date_modified") or a.get("date_published") or today
        entries.append((ART_BASE_URL + a["slug"] + ".html", lm, "monthly", "0.7"))
    body = "\n".join(
        f"  <url><loc>{loc}</loc><lastmod>{lm}</lastmod>"
        f"<changefreq>{cf}</changefreq><priority>{pr}</priority></url>"
        for (loc, lm, cf, pr) in entries
    )
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + body + "\n</urlset>\n")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_feed(arts, limit=30):
    """RSS-стрічка останніх статей (articles/feed.xml) – для підписок і
    автопостингу в Telegram. Береться limit найсвіжіших за датою публікації."""
    import datetime, email.utils
    def rfc822(dstr):
        try:
            dt = datetime.datetime.strptime((dstr or "").strip(), "%Y-%m-%d")
        except Exception:
            dt = datetime.datetime.utcnow()
        dt = dt.replace(hour=10, minute=0, tzinfo=datetime.timezone(datetime.timedelta(hours=3)))
        return email.utils.format_datetime(dt)
    def esc(t):
        return html.escape(t or "", quote=False)
    items = sorted(arts, key=lambda a: a.get("date_published") or "", reverse=True)[:limit]
    body = []
    for a in items:
        link = ART_BASE_URL + a["slug"] + ".html"
        body.append(
            "    <item>\n"
            f"      <title>{esc(a.get('title',''))}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <guid isPermaLink=\"true\">{link}</guid>\n"
            f"      <description>{esc(a.get('desc',''))}</description>\n"
            f"      <pubDate>{rfc822(a.get('date_published'))}</pubDate>\n"
            "    </item>"
        )
    now = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<rss version="2.0"><channel>\n'
           '  <title>Адвокат Осадько – Статті</title>\n'
           f'  <link>{ART_BASE_URL}</link>\n'
           '  <description>Нові статті та роз’яснення адвоката Олександра Осадька</description>\n'
           '  <language>uk</language>\n'
           f'  <lastBuildDate>{now}</lastBuildDate>\n'
           + "\n".join(body) + "\n"
           '</channel></rss>\n')
    with open(os.path.join(ROOT, "articles", "feed.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_llms(arts, landings):
    """llms.txt (llmstxt.org): короткий опис сайту для ШІ-пошуковиків –
    хто автор, послуги, контакти й розділи статей. Генерується з тих самих даних,
    що й сайт, тож не застаріває."""
    L = ["# Адвокат Олександр Осадько", "",
         "> Сайт адвоката Олександра Осадька (Київ, консультації по всій Україні): "
         "представництво в судах, кримінальний захист, сімейні та цивільні спори, "
         "справи за ст. 130 КУпАП, спори з ТЦК і мобілізація, адміністративні спори. "
         "Статті пояснюють право простою мовою; вони мають інформаційний характер "
         "і не є юридичною консультацією у конкретній справі.", "",
         "## Про адвоката", "",
         f"- {AUTHOR['name']} – {AUTHOR['job'].lower()}, {AUTHOR['degree']}, {AUTHOR['city']}. {AUTHOR['bio']}"]
    if AUTHOR["license_no"]:
        lic = f"- Свідоцтво про право на заняття адвокатською діяльністю {AUTHOR['license_no']}"
        if AUTHOR["license_date"]:
            lic += f" від {AUTHOR['license_date']}"
        if AUTHOR["license_by"]:
            lic += f" ({AUTHOR['license_by']})"
        L.append(lic + (f" ({AUTHOR['erau_url']})" if AUTHOR["erau_url"] else ""))
    L += [f"- [Про адвоката]({BASE_URL}pro-advokata/)", "",
          "## Контакти", "",
          "- Телефон: +38 (093) 466 44 43 (також Telegram, WhatsApp, Viber)",
          "- Telegram: https://t.me/adv_osadko",
          "- Email: adv.osadko@gmail.com",
          "- Офіс: Київ, просп. Повітряних Сил, 20/1, оф. 2; Пн–Пт 9:00–18:00",
          f"- [Вартість послуг]({BASE_URL}vartist/)",
          f"- [Контакти та запис на консультацію]({BASE_URL}kontakty/)", ""]
    if landings:
        L += ["## Послуги", ""]
        for l in landings:
            name = l.get("service") or l.get("h1") or l["slug"]
            desc = (l.get("card_desc") or "").strip()
            L.append(f"- [{name}]({POSLUGY_BASE_URL}{l['slug']}.html)" + (f": {desc}" if desc else ""))
        L.append("")
    L += ["## Статті за темами", ""]
    for c in ORDER:
        n = sum(1 for a in arts if a["cat"] == c)
        if n:
            L.append(f"- [{CATS[c]}]({ART_BASE_URL}{c}.html): {n} {plural_uk(n, ('стаття', 'статті', 'статей'))}")
    L += ["", "## Додатково", "",
          f"- [Усі статті]({ART_BASE_URL})",
          f"- [Карта сайту]({BASE_URL}sitemap.xml)"]
    with open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(L).replace("\u00a0", " ") + "\n")


def write_chat_kb(landings):
    """Довідка для автовідповідей у чаті на сайті (worker/chat бере її звідси).
    Лише публічна інформація з сайту: ціни, послуги, порядок роботи, контакти."""
    L = ["Адвокат Олександр Осадько, Київ. Працює в Києві та онлайн по всій Україні.",
         "Справу веде особисто, без помічників. Перша консультація безкоштовна (до 30 хв: телефоном, у месенджері чи відеозвʼязком).",
         "Контакти: телефон 093 466 44 43 (Пн–Пт, 9:00–18:00), Telegram @adv_osadko, Viber/WhatsApp – той самий номер, e-mail adv.osadko@gmail.com.",
         "Офіс: м. Київ, просп. Повітряних Сил, 20/1, оф. 2.",
         "Договір можна підписати дистанційно через КЕП (кваліфікований електронний підпис).",
         "", "ЯК ФОРМУЄТЬСЯ ВАРТІСТЬ",
         "- Фіксована ціна: суму за справу чи етап узгоджуємо до початку роботи й записуємо в договір.",
         "- Оплата частинами: зазвичай половина – на старті, решта – перед судом.",
         "- На ціну впливають складність справи, обсяг документів, кількість засідань, потреба в експертизах.",
         "- Окремо сплачуються судовий збір, експертизи та інші платежі держави, якщо вони потрібні.",
         "- Ціни нижче – мінімальні («від»); точна сума – після консультації, у договорі.",
         "", "ЦІНИ (грн)"]
    for title, _link, rows in PRICES:
        L.append(f"{title}:")
        for r in rows:
            L.append(f"- {r[0]} ({r[1]}) – {r[2]}")
    L += ["", "ПОСЛУГИ НА САЙТІ"]
    for l in landings:
        L.append(f"- {l['service']}: {l.get('card_desc') or l['subtitle']} – {POSLUGY_BASE_URL}{l['slug']}.html")
    L += ["", "ЯК ІДЕ СПРАВА",
          "1. Звернення: телефонуєте або пишете – адвокат передзвонює того ж робочого дня.",
          "2. Оцінка: безкоштовно вивчає ситуацію й чесно каже про шанси.",
          "3. Договір: фіксуємо ціну й план, підпис можливий через КЕП.",
          "4. Захист: документи й представництво в суді.",
          "", f"Сторінка з цінами: {BASE_URL}vartist/"]
    with open(os.path.join(ROOT, "assets", "chat-kb.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(L).replace("\u00a0", " ") + "\n")


def write_chat_faq(landings):
    """Кнопки-підказки в чаті на сайті (assets/chat.js): готові відповіді без ШІ.
    Ціни – з таблиці «Вартість» (PRICES), тож оновлюються разом із сайтом."""
    def first_price(title_part):
        for title, _l, rows in PRICES:
            if title_part in title:
                return rows[0][2]
        return ""
    prices = [("Ст. 130 КУпАП", first_price("130")), ("Розлучення", first_price("Сімейні")),
              ("Кримінальний захист", first_price("Кримінальний")), ("Борги, цивільні спори", first_price("Цивільні")),
              ("Складання документа", first_price("Консультації") and "від 4 000 грн")]
    price_text = "; ".join(f"{n} – " + v.replace(" ", "\u00a0") for n, v in prices if v)
    chips = [
        {"q": "Скільки коштує?",
         "a": f"Основні ціни: {price_text}. Це мінімальні суми – точну вартість адвокат назве після безкоштовної консультації й зафіксує в договорі.",
         "link": ["Усі ціни", "/vartist/"]},
        {"q": "Перша консультація",
         "a": "Перша консультація безкоштовна: до 30 хвилин телефоном, у месенджері чи відеозвʼязком. Адвокат оцінить ситуацію й чесно скаже про перспективи."},
        {"q": "Як проходить робота?",
         "a": "1) Ви описуєте ситуацію – адвокат передзвонює того ж робочого дня. 2) Безкоштовна оцінка перспектив. 3) Договір із фіксованою ціною (можна підписати дистанційно, КЕП). 4) Підготовка документів і захист у суді."},
        {"q": "Залишити телефон", "a": "Напишіть номер телефону в поле нижче – адвокат передзвонить того ж робочого дня (Пн–Пт, 9:00–18:00).",
         "focus": True},
    ]
    # Шаблонні відповіді за ключовими словами в повідомленні (основи слів, нижній регістр)
    def group(title_part):
        for title, _l, rows in PRICES:
            if title_part in title:
                return "; ".join(f"{r[0]} – " + r[2].replace(" ", "\u00a0") for r in rows)
        return ""
    tail = " Точну вартість адвокат назве після безкоштовної консультації."
    rules = [
        {"id": "130", "k": ["130", "пʼян", "п'ян", "пян", "алкогол", "драгер", "алкотест", "позбав", "огляд на стан", "нетверез"],
         "a": f"Щодо ст. 130 КУпАП: {group('130')}." + tail, "link": ["Захист за ст. 130", "/poslugy/st-130-kupap.html"]},
        {"id": "family", "k": ["розлуч", "розірван", "шлюб", "алімент", "дитин"],
         "a": f"Сімейні справи: {group('Сімейні')}." + tail, "link": ["Розлучення та аліменти", "/poslugy/rozluchennia.html"]},
        {"id": "crim", "k": ["обшук", "допит", "підозр", "кримінал", "затрим", "слідч"],
         "a": f"Кримінальний захист: {group('Кримінальний')}. Якщо обшук чи затримання відбуваються зараз – телефонуйте: 093\u00a0466\u00a044\u00a043." + tail,
         "link": ["Кримінальний захист", "/poslugy/kryminalnyi-zahyst.html"]},
        {"id": "civil", "k": ["борг", "розписк", "позик", "не поверта", "претенз", "спадщ", "спадк"],
         "a": f"Цивільні спори: {group('Цивільні')}." + tail, "link": ["Борги й цивільні спори", "/poslugy/tsyvilne-pravo.html"]},
        {"id": "price", "k": ["ціна", "ціни", "цін", "скільки", "вартіст", "коштує", "коштуват", "гонорар", "оплат"],
         "a": chips[0]["a"], "link": chips[0]["link"]},
        {"id": "free", "k": ["консультац", "безкоштов"], "a": chips[1]["a"]},
    ]
    with open(os.path.join(ROOT, "assets", "chat-faq.json"), "w", encoding="utf-8") as f:
        json.dump({"chips": chips, "rules": rules}, f, ensure_ascii=False)


def write_robots():
    txt = ("User-agent: *\n"
           "Allow: /\n"
           "\n"
           f"Sitemap: {BASE_URL}sitemap.xml\n")
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(txt)


# ---------- ПОСАДКОВІ ЛЕНДІНГИ ПОСЛУГ ----------

# Конверсійні сторінки під конкретні послуги (для реклами/переходів). Контент –
# у content/landings/*.json; білдер рендерить їх у poslugy/<slug>.html у фірмовому
# стилі, з CTA (дзвінок + месенджери) і розміткою LegalService/FAQPage.
LANDING_CTA = """  <div class="lp-cta lp-cta2">
    <a class="lp-btn lp-btn-call" href="tel:+380934664443"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg><span>Подзвонити <span class="lp-num">093&nbsp;466&nbsp;44&nbsp;43</span></span></a>
    <button type="button" class="lp-btn lp-btn-msg js-pick" aria-haspopup="true" aria-expanded="false" aria-controls="hmMenuHead"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg><span>Написати</span></button>
  </div>"""


def h1_split(h1):
    """«Тема: уточнення» → тема окремим рядком, уточнення – підзаголовком (текст для пошуку той самий)."""
    if ":" not in h1:
        return esc(h1)
    head, tail = h1.split(":", 1)
    tail = tail.strip()
    return (f'{esc(head.strip())}<span class="h1-sub"><span class="sr-only">: </span>'
            f'{esc(tail[:1].upper() + tail[1:])}</span>')


def build_landing_jsonld(l):
    url = POSLUGY_BASE_URL + l["slug"] + ".html"
    service = {
        "@type": "LegalService", "name": l["h1"], "description": l["desc"],
        "url": url, "inLanguage": "uk",
        "areaServed": "UA",
        "provider": {
            "@type": "Attorney", "name": "Адвокат Олександр Осадько", "url": BASE_URL,
            "telephone": "+380934664443",
        },
    }
    if l.get("local"):
        service["areaServed"] = [{"@type": "AdministrativeArea", "name": l["local"]}, {"@type": "City", "name": "Київ"}]
        service["address"] = {"@type": "PostalAddress", "streetAddress": "просп. Повітряних Сил, 20/1, оф. 2",
                              "addressLocality": "Київ", "postalCode": "03049", "addressCountry": "UA"}
        service["telephone"] = "+380934664443"
    crumbs = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": l["service"], "item": url},
        ],
    }
    graph = {"@context": "https://schema.org", "@graph": [service, crumbs]}
    if l.get("faq"):
        graph["@graph"].append({
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": it["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": it["a"]}}
                for it in l["faq"]
            ],
        })
    return json.dumps(graph, ensure_ascii=False)


LANDING_PAGE = """<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script>document.documentElement.classList.add('js')</script>
  <script defer src="../assets/ga.js?v=12"></script>
  <title>{titletag}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="index, follow">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta property="og:site_name" content="Адвокат Олександр Осадько">
  <meta property="og:locale" content="uk_UA">
  <meta property="og:image" content="{ogimg}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{ogimg}">
  <link rel="icon" type="image/png" href="../assets/logo-mark.png">
  <link rel="stylesheet" href="../css/fonts.css?v=5">
  <link rel="stylesheet" href="../css/style.css?v=148">
  <script>(function(){{try{{var t=localStorage.getItem('theme')||'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
  <script defer src="../assets/header-scroll.js?v=16"></script>
  <script defer src="../assets/callback-popup.js?v=23"></script>
  <script type="application/ld+json">{jsonld}</script>
</head>
<body>
<a class="skip-link" href="#main">Перейти до вмісту</a>

<header class="site-header">
  <div class="container header-inner">
    <a href="../" class="brand">
      <span class="brand-mark"><img src="../assets/logo-mark.png" alt="Логотип адвоката Осадька" width="36" height="36"></span>
      Адвокат Осадько Олександр
    </a>
    <nav class="site-nav" id="nav">
      <a href="../pro-advokata/">Про мене</a>
      <a href="../poslugy/">Послуги</a>
      <a href="../articles/">Статті</a>
      <a href="../kontakty/">Контакти</a>
      <a href="../#contacts" class="nav-cta">Консультація</a>
    </nav>
    <button class="theme-toggle" id="themeToggle" type="button" aria-label="Змінити тему (день/ніч)">
      <svg class="i-moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>
    </button>
    <button class="nav-toggle" id="navToggle" type="button" aria-label="Відкрити меню" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>

<main id="main" class="lp">
  <section class="lp-hero">
    <div class="container">
      <h1>{h1html}</h1>
      <p class="lp-sub">{subtitle}</p>
{cta}
      <p class="lp-cta-note"><b>Перша консультація безкоштовна</b> · відповідаю особисто, конфіденційно</p>
      <p class="lp-intro">{intro}</p>
    </div>
  </section>

  <section class="lp-section container">
    <h2>Коли варто звернутися</h2>
    <ul class="lp-situations">
{situations}
    </ul>
  </section>

{facts}  <section class="lp-section container">
    <h2>Що ви отримаєте</h2>
    <div class="lp-benefits">
{benefits}
    </div>
  </section>

  <section class="lp-section container">
    <h2>Як я працюю</h2>
    <ol class="lp-steps">
{steps}
    </ol>
  </section>

  <section class="lp-section container">
    <h2>Часті запитання</h2>
    <div class="faq">
{faq}
    </div>
  </section>

  <section class="lp-final">
    <div class="container">
      <h2>{final_title}</h2>
      <p>{final_text}</p>
{cta}
      <p class="lp-more">{more}</p>
    </div>
  </section>

{leadcta}
</main>

{fab}

<footer class="site-footer">
  <div class="container footer-inner">
    <span class="brand">
      <span class="brand-mark" style="width:28px;height:28px"><img src="../assets/logo-mark.png" alt="" width="28" height="28" loading="lazy" decoding="async"></span>
      Адвокат Осадько Олександр
    </span>
    <span>© <span id="year"></span> Адвокат Олександр Осадько · <a href="../privacy/">Політика конфіденційності</a></span>
  </div>
</footer>

<script>
  document.getElementById('year').textContent = new Date().getFullYear();
  const io = new IntersectionObserver((es) => {
    es.forEach(x => { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll('.body-reveal, .reveal').forEach(el => io.observe(el));
</script>

</body>
</html>
"""


def load_landings():
    items = []
    if not os.path.isdir(CONTENT_LANDINGS):
        return items
    for path in glob.glob(os.path.join(CONTENT_LANDINGS, "*.json")):
        with open(path, encoding="utf-8") as f:
            items.append(json.load(f))
    items.sort(key=lambda l: (l.get("order", 10_000), l["slug"]))
    return items


def render_landing(l):
    situations = "\n".join(f'      <li class="reveal">{esc(s)}</li>' for s in l["situations"])
    benefits = "\n".join(
        f'      <div class="lp-benefit reveal"><h3>{esc(b["t"])}</h3><p>{esc(b["d"])}</p></div>'
        for b in l["benefits"])
    steps = "\n".join(
        f'      <li class="reveal"><span class="lp-step-t">{esc(s["t"])}</span>'
        f'<span class="lp-step-d">{esc(s["d"])}</span></li>'
        for s in l["steps"])
    faq = "\n".join(
        f'      <details><summary>{esc(it["q"])}</summary><p>{esc(it["a"])}</p></details>'
        for it in l.get("faq", []))
    # «Строки і вартість»: конкретні цифри одним блоком (необов’язкове поле facts у JSON сторінки послуги)
    facts = ""
    if l.get("facts"):
        rows = "\n".join(f'      <li><b>{esc(x["t"])}</b><span>{esc(x["d"])}</span></li>' for x in l["facts"])
        facts = ('  <section class="lp-section container">\n    <h2>Строки і вартість</h2>\n'
                 f'    <ul class="lp-facts">\n{rows}\n    </ul>\n  </section>\n\n')
    rel = l.get("related")
    more = (f'Хочете розібратися детальніше? Читайте статтю: '
            f'<a href="../articles/{rel["slug"]}.html">{esc(rel["title"])}</a>.') if rel else \
           'Ця сторінка має загальний інформаційний характер і не є юридичною консультацією.'
    if l.get("links"):
        more = ('Детальніше про послуги: ' + ' · '.join(
            f'<a href="{x[1]}">{esc(x[0])}</a>' for x in l["links"]) + '.')
    if l.get("articles"):
        more += (' Корисні статті: ' + ' · '.join(
            f'<a href="{x[1]}">{esc(x[0])}</a>' for x in l["articles"]) + '.')
    repl = {
        "{titletag}": seo_title(l["title"]),
        "{title}": esc(l["title"]), "{desc}": esc(l["desc"]),
        "{url}": POSLUGY_BASE_URL + l["slug"] + ".html",
        "{ogimg}": BASE_URL + "assets/og-image.jpg",
        "{jsonld}": build_landing_jsonld(l),
        "{h1}": esc(l["h1"]), "{h1html}": h1_split(l["h1"]), "{subtitle}": esc(l["subtitle"]), "{intro}": esc(l["intro"]),
        "{situations}": situations, "{facts}": facts, "{benefits}": benefits, "{steps}": steps, "{faq}": faq,
        "{final_title}": esc(l.get("final_title", "Готові допомогти")),
        "{final_text}": esc(l["final_text"]), "{more}": more,
        "{cta}": LANDING_CTA, "{fab}": FAB_HTML,
        "{leadcta}": lead_cta_block(l["title"], l["h1"], kind="Послуга", sub=l.get("lead_sub")),
    }
    page = LANDING_PAGE
    for k, v in repl.items():
        page = page.replace(k, v)
    return page


# ---------- ОКРЕМІ СТОРІНКИ: ПОСЛУГИ ТА КОНТАКТИ ----------

# Спільний каркас сторінки (глибина 1 рівень, шляхи `../`), із тією ж шапкою,
# темою, підвалом і FAB, що й решта сайту. Використовується для poslugy/index.html
# (перелік послуг) та kontakty/index.html (контакти).
PAGE_SHELL = """<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script>document.documentElement.classList.add('js')</script>
  <script defer src="../assets/ga.js?v=12"></script>
  <title>{titletag}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="index, follow">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta property="og:site_name" content="Адвокат Олександр Осадько">
  <meta property="og:locale" content="uk_UA">
  <meta property="og:image" content="{ogimg}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{ogimg}">
  <link rel="icon" type="image/png" href="../assets/logo-mark.png">
  <link rel="stylesheet" href="../css/fonts.css?v=5">
  <link rel="stylesheet" href="../css/style.css?v=148">
  <script>(function(){{try{{var t=localStorage.getItem('theme')||'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
  <script defer src="../assets/header-scroll.js?v=16"></script>
  <script defer src="../assets/callback-popup.js?v=23"></script>
  {jsonld}
</head>
<body>
<a class="skip-link" href="#main">Перейти до вмісту</a>

<header class="site-header">
  <div class="container header-inner">
    <a href="../" class="brand">
      <span class="brand-mark"><img src="../assets/logo-mark.png" alt="Логотип адвоката Осадька" width="36" height="36"></span>
      Адвокат Осадько Олександр
    </a>
    <nav class="site-nav" id="nav">
      <a href="../pro-advokata/">Про мене</a>
      <a href="../poslugy/">Послуги</a>
      <a href="../articles/">Статті</a>
      <a href="../kontakty/">Контакти</a>
      <a href="../#contacts" class="nav-cta">Консультація</a>
    </nav>
    <button class="theme-toggle" id="themeToggle" type="button" aria-label="Змінити тему (день/ніч)">
      <svg class="i-moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>
    </button>
    <button class="nav-toggle" id="navToggle" type="button" aria-label="Відкрити меню" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>

{main}

{fab}

<footer class="site-footer">
  <div class="container footer-inner">
    <span class="brand">
      <span class="brand-mark" style="width:28px;height:28px"><img src="../assets/logo-mark.png" alt="" width="28" height="28" loading="lazy" decoding="async"></span>
      Адвокат Осадько Олександр
    </span>
    <span>© <span id="year"></span> Адвокат Олександр Осадько · <a href="../privacy/">Політика конфіденційності</a></span>
  </div>
</footer>

<script>
  document.getElementById('year').textContent = new Date().getFullYear();
  const io = new IntersectionObserver((es) => {
    es.forEach(x => { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll('.body-reveal, .reveal').forEach(el => io.observe(el));
</script>
{extra}
</body>
</html>
"""

# Обробник форми заявки + Cloudflare Turnstile – той самий механізм, що на
# головній (релей у Telegram із поштовим fallback). Вставляється лише на
# сторінку «Контакти», де є форма.
CONTACT_SCRIPTS = """<script>
  // NOTIFY_ENDPOINT – релей (Cloudflare Worker), що надсилає заявку в Telegram.
  const NOTIFY_ENDPOINT = "https://osadko-relay.espir3.workers.dev";
  const formStart = Date.now();
  function submitLead(form, okId, source) {
    if (form.elements['company'] && form.elements['company'].value) return; // honeypot
    if (Date.now() - formStart < 2000) return;                              // часова пастка
    const name = form.elements['name'] ? form.elements['name'].value.trim() : '';
    const phone = form.elements['phone'] ? form.elements['phone'].value.trim() : '';
    const message = form.elements['message'] ? form.elements['message'].value.trim() : '';
    const tf = form.querySelector('[name="cf-turnstile-response"]');
    const token = tf ? tf.value : '';
    const ok = document.getElementById(okId);
    const showOk = () => { form.reset(); if (ok) ok.style.display = 'block'; if (window.turnstile) turnstile.reset(); if (window.osadkoConversion) window.osadkoConversion(); };
    const mailFallback = () => {
      const body = 'Джерело: ' + source + '\\nІмʼя: ' + name + '\\nТелефон: ' + phone +
        (message ? '\\nПитання: ' + message : '');
      window.location.href = 'mailto:adv.osadko@gmail.com?subject=' +
        encodeURIComponent(source) + '&body=' + encodeURIComponent(body);
    };
    if (NOTIFY_ENDPOINT) {
      fetch(NOTIFY_ENDPOINT, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, phone, message, source, page: location.href, token, attr: window.osadkoAttr ? window.osadkoAttr() : null })
      }).then(r => { if (!r.ok) throw new Error('bad'); return r; }).then(showOk).catch(mailFallback);
    } else { mailFallback(); }
  }
  const leadForm = document.getElementById('leadForm');
  if (leadForm) leadForm.addEventListener('submit', (e) => {
    e.preventDefault(); submitLead(leadForm, 'formOk', 'Заявка на консультацію (Контакти)');
  });
</script>
<script>
  /* Ліниве завантаження Cloudflare Turnstile (~68 КБ): не вантажимо на старті –
     лише коли користувач починає взаємодіяти або наближається до форми контактів.
     Так звільняємо смугу для LCP-зображення, не ламаючи капчу у формах. */
  (function () {
    var loaded = false;
    function loadTurnstile() {
      if (loaded) return; loaded = true;
      var s = document.createElement('script');
      s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js';
      s.async = true; s.defer = true;
      document.head.appendChild(s);
    }
    window.loadTurnstile = loadTurnstile;
    // Вантажимо капчу на першій же взаємодії користувача – це завжди після
    // першого рендера (LCP), але задовго до того, як він дійде до форми.
    ['pointerdown', 'touchstart', 'keydown', 'scroll', 'focusin'].forEach(function (ev) {
      window.addEventListener(ev, loadTurnstile, { once: true, passive: true });
    });
  })();
</script>"""

SERVICE_ICON = {
    "rozluchennia": "💍", "st-130-kupap": "🚗", "kryminalnyi-zahyst": "🛡️",
    "pensiine-sotsialne": "🧾", "tsyvilne-pravo": "📄", "tck": "🪖",
}

# Контактний блок – ті самі реальні дані, що на головній (адреса, телефон,
# e-mail, графік, мапа). Єдине джерело – щоб не розходилося.
CONTACT_LINES = """      <div class="contact-item">
        <span class="ci-ico"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 6-9 12-9 12s-9-6-9-12a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/></svg></span>
        <div><span class="label">Адреса офісу</span>
          <a class="value" href="https://www.google.com/maps?cid=13536866130493159845&hl=uk" target="_blank" rel="noopener">03049, м. Київ, просп. Повітряних Сил, 20/1, оф. 2</a></div>
      </div>
      <div class="contact-item">
        <span class="ci-ico"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 01-2.18 2 19.79 19.79 0 01-8.63-3.07 19.5 19.5 0 01-6-6 19.79 19.79 0 01-3.07-8.67A2 2 0 014.11 2h3a2 2 0 012 1.72c.13.96.36 1.9.7 2.81a2 2 0 01-.45 2.11L8.09 9.91a16 16 0 006 6l1.27-1.27a2 2 0 012.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0122 16.92z"/></svg></span>
        <div><span class="label">Телефон</span>
          <a class="value" href="tel:+380934664443">+38 (093) 466-44-43</a></div>
      </div>
      <div class="contact-item">
        <span class="ci-ico"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg></span>
        <div><span class="label">E-mail</span>
          <a class="value" href="mailto:adv.osadko@gmail.com">adv.osadko@gmail.com</a></div>
      </div>
      <div class="contact-item">
        <span class="ci-ico"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></span>
        <div><span class="label">Графік роботи</span>
          <span class="value">Пн–Пт, 9:00–18:00</span></div>
      </div>
      <div class="contact-map">
        <iframe title="Мапа: офіс на просп. Повітряних Сил, 20/1, Київ" loading="lazy" src="https://maps.google.com/maps?q=%D0%90%D0%B4%D0%B2%D0%BE%D0%BA%D0%B0%D1%82%20%D0%9E%D0%BB%D0%B5%D0%BA%D1%81%D0%B0%D0%BD%D0%B4%D1%80%20%D0%9E%D1%81%D0%B0%D0%B4%D1%8C%D0%BA%D0%BE&cid=13536866130493159845&hl=uk&z=17&output=embed"></iframe>
      </div>"""


# Порядок і ціни на сторінці «Послуги»: основні напрями – першими, решта – «Інші напрями».
SERVICES_MAIN = ["st-130-kupap", "kryminalnyi-zahyst", "stiahnennia-borhiv", "rozluchennia"]
SERVICE_PRICE = {"st-130-kupap": "від 20 000 грн", "rozluchennia": "від 6 000 грн",
                 "kryminalnyi-zahyst": "від 25 000 грн", "stiahnennia-borhiv": "від 3 000 грн"}


def render_services_index(landings):
    def row(l):
        price = SERVICE_PRICE.get(l["slug"], "")
        return (f'        <a href="{l["slug"]}.html"><div><b>{esc(l["service"])}</b>'
                f'<small>{esc(l.get("card_desc") or l["subtitle"])}</small></div>'
                f'<em>{esc(price).replace(" ", "&nbsp;")}</em><i aria-hidden="true">→</i></a>')
    landings = [l for l in landings if not l.get("local")]
    by = {l["slug"]: l for l in landings}
    main_l = [by[s] for s in SERVICES_MAIN if s in by]
    other_l = [l for l in landings if l["slug"] not in SERVICES_MAIN]
    cards = (['      <div class="e-sit">'] + [row(l) for l in main_l] + ['      </div>']
             + (['      <h2 class="e-disp e-sit-h">Інші напрями</h2>', '      <div class="e-sit">']
                + [row(l) for l in other_l] + ['      </div>'] if other_l else []))
    url = POSLUGY_BASE_URL
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Послуги адвоката Олександра Осадька", "url": url, "inLanguage": "uk",
    }, ensure_ascii=False)
    main = (
        '<main id="main" class="lp">\n'
        '  <section class="lp-hero"><div class="container">\n'
        '    <h1>Послуги адвоката</h1>\n'
        '    <p class="lp-sub">Оберіть послугу – на сторінці розписано, коли варто звернутися, '
        'що ви отримаєте і як я працюю. Ціни мінімальні, остаточна сума – у договорі. '
        '<a href="../vartist/">Усі ціни</a></p>\n'
        '  </div></section>\n'
        '  <section class="lp-section container container-wide">\n'
        '    <h2 class="sr-only">Напрями роботи</h2>\n' + "\n".join(cards) + '\n'
        '    <p class="section-sub" style="margin-top:28px">Не знайшли свою ситуацію? '
        'Дивіться <a href="../articles/">статті за темами</a> або '
        '<a href="../kontakty/">напишіть мені</a> – розберемо ваш випадок.</p>\n'
        '    <h2 class="e-disp e-sit-h">Як я працюю</h2>\n'
        '    <p class="section-sub">Веду справи особисто – без передачі помічникам чи іншим юристам. '
        'Перша консультація безкоштовна: до 30 хвилин телефоном, у месенджері чи відеозвʼязком. '
        'Скажу, чи є перспектива, які документи потрібні та скільки коштуватиме робота.</p>\n'
        '    <p class="section-sub">Ціну фіксую в договорі до початку роботи – за справу або за етап. '
        'Договір можна укласти дистанційно, через електронний підпис, тож їхати в офіс не обовʼязково.</p>\n'
        '    <p class="section-sub">Працюю по всій Україні: консультації та документи – онлайн, у засіданнях беру участь '
        'особисто або відеозвʼязком. Офіс – у Києві, просп.&nbsp;Повітряних Сил, 20/1.</p>\n'
        '  </section>\n'
        + LEAD_CTA.replace("{heading}", "Розкажіть, що сталося")
                  .replace("{sub}", "Опишіть коротко ситуацію – передзвоню того ж робочого дня і скажу, з чого почати.")
                  .replace("{source}", "Сторінка «Послуги»") + '\n'
        '</main>')
    return (PAGE_SHELL
            .replace("{titletag}", esc("Послуги адвоката у Києві – Олександр Осадько"))
            .replace("{title}", "Послуги адвоката").replace("{desc}",
             "Послуги адвоката Олександра Осадька: розлучення, ДТП, кримінальний захист, "
             "трудові спори, спадщина. Детально по кожному напряму.")
            .replace("{url}", url).replace("{ogimg}", BASE_URL + "assets/og-image.jpg")
            .replace("{jsonld}", f'<script type="application/ld+json">{jsonld}</script>')
            .replace("{main}", main).replace("{fab}", FAB_HTML).replace("{extra}", ""))


def render_contacts():
    url = BASE_URL + "kontakty/"
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "Attorney",
        "name": "Адвокат Олександр Осадько", "url": BASE_URL,
        "telephone": "+380934664443", "email": "adv.osadko@gmail.com",
        "address": {"@type": "PostalAddress", "streetAddress": "просп. Повітряних Сил, 20/1, оф. 2",
                    "addressLocality": "Київ", "postalCode": "03049", "addressCountry": "UA"},
        "openingHours": "Mo-Fr 09:00-18:00", "areaServed": [{"@type": "AdministrativeArea", "name": "Соломʼянський район, Київ"}, {"@type": "City", "name": "Київ"}, {"@type": "Country", "name": "Україна"}],
        "hasMap": "https://www.google.com/maps?cid=13536866130493159845",
        "sameAs": ["https://www.google.com/maps?cid=13536866130493159845"] + ([AUTHOR["erau_url"]] if AUTHOR["erau_url"] else []),
    }, ensure_ascii=False)
    map_src = re.search(r'<iframe[^>]*src="([^"]+)"', CONTACT_LINES).group(1)
    main = (
        '<main id="main">\n'
        '  <section class="hm-contact kp-top" id="contacts">\n'
        '    <div class="hm-c">\n'
        '      <div>\n'
        '        <h1 class="hm-h2">Контакти</h1>\n'
        '        <p class="hm-lead2">Опишіть ситуацію телефоном, у&nbsp;месенджері або у&nbsp;формі – я&nbsp;передзвоню того ж робочого дня. '
        'Перша розмова безкоштовна: скажу, чи є перспектива, з&nbsp;чого почати і&nbsp;скільки це коштуватиме.</p>\n'
        '        <ul class="hm-chk">\n'
        '          <li>Відповідаю особисто, а не секретар чи автовідповідач</li>\n'
        '          <li>Конфіденційно – усе захищено адвокатською таємницею</li>\n'
        '          <li>Вартість узгоджуємо до початку роботи</li>\n'
        '        </ul>\n'
        '        <a class="hm-bigtel" href="tel:+380934664443"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg></i><span><b>+38 (093) 466 44 43</b><em>Пн–Пт, 9:00–18:00 – натисніть, щоб подзвонити</em></span></a>\n'
        '        <button type="button" class="e-btn e-msg e-msg-inv js-pick" aria-haspopup="true" aria-expanded="false" aria-controls="hmMenuHead"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg><span>Написати в месенджер або чат</span></button>\n'
        '      </div>\n'
        '      <div class="hm-form">\n'
        '        <h2 class="kp-fh">Залиште заявку&nbsp;– передзвоню</h2>\n'
        '        <form class="lead-form js-lead-form" data-source="Сторінка «Контакти»">\n'
        '          <label>Ваше імʼя<input name="name" type="text" required placeholder="Імʼя" autocomplete="name"></label>\n'
        '          <label>Телефон<input name="phone" type="tel" required placeholder="+38 (0__) ___-__-__" inputmode="tel" autocomplete="tel"></label>\n'
        '          <label>Коротко про ситуацію<textarea name="message" placeholder="Опишіть ваше питання"></textarea></label>\n'
        '          <input type="text" name="company" class="hp-field" tabindex="-1" autocomplete="off" aria-hidden="true">\n'
        '          <button class="hm-pill hm-blue" type="submit">Отримати безкоштовну консультацію</button>\n'
        '          <p class="form-note">Передзвоню того ж робочого дня. Номер – лише для звʼязку.</p>\n'
        '          <div class="form-ok">Дякую! Заявку надіслано – передзвоню того ж робочого дня.</div>\n'
        '        </form>\n'
        '      </div>\n'
        '    </div>\n'
        '  </section>\n'
        '  <section class="kp-info"><div class="hm-c">\n'
        '    <div class="kp-lines">\n'
        '      <div><b>Адреса офісу</b><a href="https://www.google.com/maps?cid=13536866130493159845&hl=uk" target="_blank" rel="noopener">03049, м. Київ, Соломʼянський район, просп.&nbsp;Повітряних Сил, 20/1, оф.&nbsp;2</a></div>\n'
        '      <div><b>Графік роботи</b><span>Пн–Пт, 9:00–18:00</span></div>\n'
        '      <div><b>E-mail</b><a href="mailto:adv.osadko@gmail.com">adv.osadko@gmail.com</a></div>\n'
        '    </div>\n'
        f'    <div class="kp-map"><iframe title="Мапа: офіс на просп. Повітряних Сил, 20/1, Київ" loading="lazy" src="{map_src}" referrerpolicy="no-referrer-when-downgrade"></iframe></div>\n'
        '    <h2 class="kp-h2">Як я працюю</h2>\n'
        '    <ol class="kp-steps">\n'
        '      <li>Ви описуєте ситуацію – телефоном, у месенджері чи у формі</li>\n'
        '      <li>Безкоштовна консультація: чесно оцінюю перспективи</li>\n'
        '      <li>Складаємо план дій і фіксуємо вартість у договорі</li>\n'
        '      <li>Веду справу особисто – до результату</li>\n'
        '    </ol>\n'
        '  </div></section>\n'
        '  <script defer src="../assets/lead-form.js?v=3"></script>\n'
        '</main>')
    return (PAGE_SHELL
            .replace("{titletag}", esc("Контакти – адвокат Олександр Осадько у Києві"))
            .replace("{title}", "Контакти").replace("{desc}",
             "Контакти адвоката Олександра Осадька у Києві: телефон, Telegram, WhatsApp, "
             "Viber, e-mail, адреса офісу та графік роботи. Записатися на консультацію.")
            .replace("{url}", url).replace("{ogimg}", BASE_URL + "assets/og-image.jpg")
            .replace("{jsonld}", f'<script type="application/ld+json">{jsonld}</script>')
            .replace("{main}", main).replace("{fab}", FAB_HTML).replace("{extra}", ""))


# ---------- КАЛЬКУЛЯТОР СУДОВОГО ЗБОРУ ----------
# Прожитковий мінімум для працездатних осіб на 1 січня (закон про держбюджет).
# Щороку в січні оновити ці два числа – калькулятор і таблиця перерахуються самі.
ZBIR_YEAR = 2026
ZBIR_PM = 3328


def render_zbir():
    url = BASE_URL + "kalkulyator-sudovoho-zboru/"
    pm = ZBIR_PM
    pm_txt = f"{pm:,}".replace(",", "\u00a0")
    grn = lambda k: f"{pm * k:,.2f}".replace(",", " ").replace(".", ",") + " грн"
    rows = [("Позов майнового характеру, фізична особа", f"1% ціни позову, від {grn(0.4)} до {grn(5)}"),
            ("Позов майнового характеру, юридична особа", f"1,5% ціни позову, від {grn(1)} до {grn(350)}"),
            ("Позов немайнового характеру, фізична особа", grn(0.4)),
            ("Позов немайнового характеру, юридична особа або ФОП", grn(1)),
            ("Розірвання шлюбу", grn(0.4)),
            ("Заява про видачу судового наказу", grn(0.1)),
            ("Апеляційна скарга на рішення", "150% ставки за подання позову"),
            ("Касаційна скарга на рішення", "200% ставки за подання позову")]
    trs = "\n".join(f"        <tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in rows)
    faq = [("Що таке ціна позову?",
            "Це сума, яку ви просите стягнути, або вартість майна, про яке йде спір. Від неї рахується збір у майнових справах."),
           ("Чи можна заплатити менше?",
            "Так. Якщо подати документи через «Електронний суд», збір множиться на 0,8. Також суд може зменшити, відстрочити "
            "або розстрочити збір з огляду на майновий стан."),
           ("Хто не платить судовий збір?",
            "Зокрема позивачі у справах про стягнення аліментів і заробітної плати, про відшкодування шкоди здоровʼю, "
            "споживачі у справах про захист своїх прав, особи з інвалідністю I та II груп. Повний перелік – у ст. 5 Закону «Про судовий збір»."),
           ("Чи повернуть збір, якщо я виграю?",
            "Так. Якщо позов задоволено, суд стягує сплачений збір із відповідача – повністю або пропорційно задоволеним вимогам.")]
    faq_html = "\n".join(f'      <details class="zb-q"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq)
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebApplication", "name": f"Калькулятор судового збору {ZBIR_YEAR}", "url": url, "inLanguage": "uk",
         "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "UAH"}},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": "Калькулятор судового збору", "item": url}]},
    ]}, ensure_ascii=False)
    main = (
        '<main id="main" class="zb">\n'
        '  <section class="zb-top"><div class="hm-c">\n'
        f'    <h1 class="hm-h2">Калькулятор судового збору {ZBIR_YEAR}</h1>\n'
        '    <p class="zb-lead">Порахуйте, скільки заплатити за позов, апеляцію чи касацію в цивільній, господарській '
        f'або адміністративній справі. Ставки {ZBIR_YEAR} року: прожитковий мінімум – {pm_txt} грн.</p>\n'
        '    <div class="zb-grid">\n'
        f'      <form class="zb-form" id="zbirForm" data-pm="{pm}" novalidate>\n'
        '        <label class="zb-f">Суд<select id="zbCourt">'
        '<option value="civil">Цивільний (місцевий загальний суд)</option>'
        '<option value="gosp">Господарський</option>'
        '<option value="adm">Адміністративний</option></select></label>\n'
        '        <label class="zb-f">Хто подає<select id="zbWho">'
        '<option value="fiz">Фізична особа</option>'
        '<option value="fop">ФОП</option>'
        '<option value="yur">Юридична особа</option></select></label>\n'
        '        <label class="zb-f">Що подаєте<select id="zbKind"></select></label>\n'
        '        <label class="zb-f" id="zbPriceRow">Ціна позову, грн'
        '<input id="zbPrice" type="text" inputmode="decimal" autocomplete="off" placeholder="наприклад, 150 000"></label>\n'
        '        <label class="zb-f">Інстанція<select id="zbStage">'
        '<option value="first">Перша інстанція (подання позову чи заяви)</option>'
        '<option value="apel">Апеляційна скарга на рішення</option>'
        '<option value="kas">Касаційна скарга на рішення</option>'
        '<option value="ukhvala">Скарга на ухвалу суду</option></select></label>\n'
        '        <label class="zb-check"><input id="zbEsud" type="checkbox"> Подаю через «Електронний суд»</label>\n'
        '      </form>\n'
        '      <div class="zb-res" aria-live="polite"><p class="zb-res-t">Судовий збір</p><div id="zbOut"></div>'
        '<noscript><p class="zb-hint">Калькулятор працює лише з увімкненим JavaScript. Ставки – у таблиці нижче.</p></noscript></div>\n'
        '    </div>\n'
        '    <p class="zb-warn">Розрахунок орієнтовний і охоплює найпоширеніші випадки. Перед оплатою звірте суму '
        'з реквізитами конкретного суду: якщо збору заплатити менше, суд залишить документ без руху.</p>\n'
        '  </div></section>\n'
        '  <section class="zb-sec"><div class="hm-c">\n'
        f'    <h2 class="zb-h">Основні ставки судового збору у {ZBIR_YEAR} році</h2>\n'
        '    <div class="zb-tablewrap"><table class="zb-table">\n'
        '        <tr><th>Що подається</th><th>Ставка</th></tr>\n' + trs + '\n    </table></div>\n'
        '  </div></section>\n'
        '  <section class="zb-sec zb-alt"><div class="hm-c">\n'
        '    <h2 class="zb-h">Часті питання</h2>\n' + faq_html + '\n'
        '    <p class="zb-cta">Не впевнені, який у вас позов і скільки платити? '
        '<a href="../kontakty/">Напишіть мені</a> – перша консультація безкоштовна.</p>\n'
        '  </div></section>\n'
        '  <script defer src="../assets/calc-zbir.js?v=2"></script>\n'
        '</main>')
    return (PAGE_SHELL
            .replace("{titletag}", esc(f"Калькулятор судового збору {ZBIR_YEAR}: позов, апеляція, касація"))
            .replace("{title}", f"Калькулятор судового збору {ZBIR_YEAR}").replace("{desc}", esc(
             f"Калькулятор судового збору {ZBIR_YEAR}: цивільні, господарські, адміністративні справи, апеляція й касація, знижка за «Електронний суд»."))
            .replace("{url}", url).replace("{ogimg}", BASE_URL + "assets/og-image.jpg")
            .replace("{jsonld}", f'<script type="application/ld+json">{jsonld}</script>')
            .replace("{main}", main).replace("{fab}", FAB_HTML).replace("{extra}", ""))


# ---------- СТОРІНКА «ПРО АДВОКАТА» ----------
# Хто веде справи (E-E-A-T для Google). Свідоцтво й ЄРАУ – лише в розмітці Person,
# на сторінці їх не показуємо.
def render_about(n_articles=0):
    url = BASE_URL + "pro-advokata/"
    person = author_person_ld()
    person["url"] = url
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "ProfilePage", "url": url, "inLanguage": "uk", "name": "Про адвоката Олександра Осадька",
         "mainEntity": {"@id": person["@id"]}},
        person,
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": "Про адвоката", "item": url}]},
    ]}, ensure_ascii=False)
    areas = [("st-130-kupap.html", "Ст. 130 КУпАП", "Протокол за керування напідпитку: перевіряю процедуру й відео, захищаю в суді."),
             ("kryminalnyi-zahyst.html", "Кримінальний захист", "Допит, обшук, затримання, запобіжний захід, суд."),
             ("rozluchennia.html", "Розлучення та аліменти", "Розірвання шлюбу, аліменти, поділ майна, діти."),
             ("tsyvilne-pravo.html", "Борги та цивільні спори", "Стягнення боргу, договори, шкода, спадщина."),
             ("tck.html", "Спори з ТЦК", "Відстрочка, оскарження рішень ТЦК і ВЛК."),
             ("pensiine-sotsialne.html", "Пенсійні спори", "Відмова в пенсії, перерахунок, соціальні виплати.")]
    cards = "\n".join(f'    <a class="ab2-card" href="../poslugy/{h}"><b>{esc(t)}</b><span>{esc(d)}</span></a>' for h, t, d in areas)
    arts = f"понад {n_articles // 50 * 50}" if n_articles >= 50 else str(n_articles)
    main = (
        '<main id="main" class="article-page ab2">\n'
        '  <nav class="crumbs" aria-label="Хлібні крихти"><a href="../">Головна</a><span>/</span><span class="cur">Про адвоката</span></nav>\n'
        '  <style>.ab2 h1 .ab2-role{display:block;font-size:.36em;line-height:1.2;letter-spacing:.08em;color:var(--e-muted);margin-bottom:.35em}.ab2-cv .ab2-cvp{display:block}.ab2-cv .ab2-cvp+.ab2-cvp{margin-top:.55em}.ab2-cv strong{color:var(--e-ink)}.ab2-cv a{text-decoration:underline;text-underline-offset:3px}</style>\n'
        '  <h1><span class="ab2-role">Адвокат </span>Олександр Осадько</h1>\n'
        '  <div class="ab2-intro">\n'
        '    <img src="../assets/photo.jpg" alt="Адвокат Олександр Осадько" width="168" height="168" decoding="async">\n'
        '    <div>\n'
        '      <p>Веду кожну справу особисто – від першої розмови до&nbsp;рішення суду. Пояснюю складне простими словами.</p>\n'
        '      <ul class="ab2-facts">\n'
        f'        <li><b>Статус</b><span>адвокат, {esc(AUTHOR["degree"])}</span></li>\n'
        '        <li><b>Де працюю</b><span>Київ, просп.&nbsp;Повітряних Сил, 20/1, оф.&nbsp;2<br>Онлайн – уся Україна</span></li>\n'
        '        <li><b>Графік</b><span>Пн–Пт, 9:00–18:00</span></li>\n'
        '      </ul>\n'
        '    </div>\n'
        '  </div>\n'
        '  <h2>Освіта і досвід</h2>\n'
        '  <ul class="ab2-princ ab2-cv">\n'
        '    <li><b>Практика</b><span><span class="ab2-cvp"><strong>Адвокат з&nbsp;2019&nbsp;року.</strong> Цивільні, господарські, адміністративні справи.</span><span class="ab2-cvp"><strong>З&nbsp;2020&nbsp;року</strong> – захист у&nbsp;кримінальних провадженнях у&nbsp;системі безоплатної правової допомоги, м.&nbsp;Київ.</span></span></li>\n'
        '    <li><b>Наука</b><span><span class="ab2-cvp"><strong>Кандидат юридичних наук</strong> (2017). Дисертація «Ділова репутація, честь та гідність працівника як обʼєкти захисту в&nbsp;трудовому праві», спеціальність 12.00.05 – трудове право; право соціального забезпечення.</span><span class="ab2-cvp"><strong>З&nbsp;2024&nbsp;року</strong> – старший науковий співробітник відділу дослідження проблем кримінально-виконавчого права НДІ вивчення проблем злочинності імені академіка В.&nbsp;В.&nbsp;Сташиса НАПрН України. Дослідження у&nbsp;галузі кримінально-виконавчого права, наукові висновки до&nbsp;проєктів законів.</span><span class="ab2-cvp"><strong>2013–2017</strong> – НДІ правового забезпечення інноваційного розвитку НАПрН України: наукова експертиза проєктів нормативних актів, статті, участь у&nbsp;підручниках.</span><span class="ab2-cvp"><strong>Наукові профілі:</strong> <a href="https://scholar.google.com.ua/citations?user=kdFq9ugAAAAJ&amp;hl=uk" target="_blank" rel="noopener">Google Академія</a>, <a href="https://orcid.org/0009-0004-2537-9798" target="_blank" rel="noopener">ORCID</a>.</span></span></li>\n'
        '    <li><b>Освіта</b><span><span class="ab2-cvp"><strong>2008–2013</strong> – Національний юридичний університет імені Ярослава Мудрого.</span><span class="ab2-cvp"><strong>2013–2015</strong> – аспірантура Науково-дослідного інституту правового забезпечення інноваційного розвитку НАПрН України, м.&nbsp;Харків. Наукова спеціальність 12.00.05 – трудове право; право соціального забезпечення. За&nbsp;підсумками навчання підготував дисертацію, яку захистив у&nbsp;2017&nbsp;році.</span></span></li>\n'
        '  </ul>\n'
        '  <h2>З чим працюю</h2>\n'
        '  <div class="ab2-cards">\n' + cards + '\n  </div>\n'
        '  <h2>Як працюю</h2>\n'
        '  <ul class="ab2-princ">\n'
        '    <li><b>Перша консультація безкоштовна</b><span>Чесно кажу, чи є перспектива і&nbsp;з&nbsp;чого почати.</span></li>\n'
        '    <li><b>Ціна відома наперед</b><span>Фіксована сума за справу чи етап – у&nbsp;договорі до&nbsp;початку роботи. <a href="../vartist/">Орієнтовні ціни</a></span></li>\n'
        '    <li><b>Без візиту в&nbsp;офіс</b><span>Договір можна укласти дистанційно, через електронний підпис.</span></li>\n'
        '    <li><b>Ви знаєте про кожен крок</b><span>Про засідання, документи й&nbsp;рішення повідомляю одразу.</span></li>\n'
        '    <li><b>Адвокатська таємниця</b><span>Усе, що ви розповідаєте, захищено законом.</span></li>\n'
        '  </ul>\n'
        '  <h2>Пишу про право простою мовою</h2>\n'
        f'  <p>На сайті – {arts} моїх статей. Кожну норму звіряю з&nbsp;чинним законом і&nbsp;оновлюю текст, коли закон змінюється. <a href="../articles/">Усі статті</a></p>\n'
        '  <div class="ab2-cta"><a class="e-btn e-call" href="tel:+380934664443"><span>Подзвонити 093&nbsp;466&nbsp;44&nbsp;43</span></a>'
        '<a class="e-btn e-msg" href="../kontakty/"><span>Записатися на консультацію</span></a></div>\n'
        '</main>')
    return (PAGE_SHELL
            .replace("{titletag}", esc("Адвокат Олександр Осадько, Київ – про мене"))
            .replace("{title}", "Про адвоката Олександра Осадька").replace("{desc}", esc(
             "Олександр Осадько – адвокат у Києві, кандидат юридичних наук. Веду справи особисто: ст. 130 КУпАП, "
             "кримінальний захист, розлучення, борги, спадщина, ДТП."))
            .replace("{url}", url).replace("{ogimg}", BASE_URL + "assets/og-image.jpg")
            .replace("{jsonld}", f'<script type="application/ld+json">{jsonld}</script>')
            .replace("{main}", main).replace("{fab}", FAB_HTML).replace("{extra}", ""))


# ---------- СТОРІНКА «ВАРТІСТЬ» ----------
# Орієнтовні ціни «від» (остаточна вартість – у договорі). Змінюються тут.
PRICES = [
    ("Консультації", "", [
        ("Перша консультація", "Оцінка ситуації й перспектив, до 30 хв – телефоном, у месенджері чи відеозвʼязком", "безкоштовно", 0),
        ("Консультація з вивченням документів", "Аналіз ваших документів і письмові рекомендації. Зараховується в гонорар, якщо укладаємо договір", "1 500 грн", 1500),
        ("Складання документа", "Позов, заява, скарга, клопотання, відзив", "від 4 000 грн", 4000),
        ("Участь в окремому судовому засіданні", "Якщо справу ведете ви, а потрібен адвокат на конкретне засідання", "3 000 грн", 3000),
    ]),
    ("Ст. 130 КУпАП (керування в стані сп'яніння)", "poslugy/st-130-kupap.html", [
        ("Захист у суді першої інстанції", "Аналіз протоколу й відео, клопотання, участь у засіданнях", "від 20 000 грн", 20000),
        ("«Під ключ»: перша інстанція й апеляція", "Повний супровід до остаточного рішення", "від 30 000 грн", 30000),
        ("Апеляція", "Якщо постанову вже винесено без мене", "від 18 000 грн", 18000),
    ]),
    ("Сімейні справи", "poslugy/rozluchennia.html", [
        ("Розлучення без вашої присутності", "Дистанційно, за згодою сторін або без спору", "від 6 000 грн", 6000),
        ("Розлучення через суд", "Позов і представництво в суді", "від 8 000 грн", 8000),
        ("Стягнення аліментів", "Позов, суд, виконавчий лист", "від 8 000 грн", 8000),
        ("Розлучення й аліменти разом", "Комплексний супровід однієї справи", "від 14 000 грн", 14000),
    ]),
    ("Цивільні спори", "poslugy/tsyvilne-pravo.html", [
        ("Досудова претензія", "Вимога до боржника чи контрагента, переговори", "від 3 000 грн", 3000),
        ("Стягнення боргу", "Розписка, позика, договір: позов, суд, виконавчий лист", "від 10 000 грн", 10000),
        ("Спір за договором, захист прав споживача", "Позов і представництво в суді першої інстанції", "від 10 000 грн", 10000),
        ("Майнові й спадкові спори", "Поділ майна, право власності, спадщина", "від 15 000 грн", 15000),
        ("Супровід виконавчого провадження", "Відкриття, контроль виконавця, скарги", "від 5 000 грн", 5000),
    ]),
    ("Кримінальний захист", "poslugy/kryminalnyi-zahyst.html", [
        ("Захист на досудовому розслідуванні або в суді", "Фіксована сума за етап, залежно від складності", "від 25 000 грн", 25000),
        ("Участь у слідчій дії, термінове прибуття", "Допит, обшук, затримання", "від 4 000 грн", 4000),
    ]),
]


def render_prices():
    url = BASE_URL + "vartist/"
    offers = [{"@type": "Offer", "name": n, "description": d,
               "priceSpecification": {"@type": "PriceSpecification", "minPrice": v, "priceCurrency": "UAH"}}
              for _, _, rows in PRICES for n, d, _, v in rows]
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "LegalService",
        "name": "Адвокат Олександр Осадько", "url": BASE_URL, "telephone": "+380934664443",
        "areaServed": "UA", "priceRange": "₴₴",
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Вартість послуг адвоката", "itemListElement": offers},
    }, ensure_ascii=False)
    groups = []
    for title, link, rows in PRICES:
        items = "\n".join(
            f'        <div class="pr-row"><div class="pr-name"><b>{esc(n)}</b><span>{esc(d)}</span></div>'
            f'<div class="pr-val{" pr-free" if v == 0 else ""}">{esc(pr)}</div></div>' for n, d, pr, v in rows)
        more = f' <a class="pr-more" href="../{link}">Детальніше про послугу →</a>' if link else ""
        groups.append(f'      <section class="pr-group">\n        <h2>{esc(title)}{more}</h2>\n{items}\n      </section>')
    main = (
        '<main id="main" class="lp">\n'
        '  <section class="lp-hero"><div class="container">\n'
        '    <h1>Вартість послуг адвоката</h1>\n'
        '    <p class="lp-sub">Орієнтовні ціни на основні послуги. Працюю за фіксованою ціною за справу '
        'або етап – без погодинної оплати й несподіваних доплат. Перша консультація безкоштовна.</p>\n'
        '  </div></section>\n'
        '  <section class="lp-section container container-wide pr-wrap">\n' + "\n".join(groups) + '\n'
        '    <div class="pr-terms">\n'
        '      <h2>Як формується вартість</h2>\n'
        '      <ul>\n'
        '        <li><b>Фіксована ціна.</b> Суму за справу чи етап узгоджуємо до початку роботи й записуємо в договір.</li>\n'
        '        <li><b>Оплата частинами.</b> Зазвичай половина – на старті, решта – перед судом.</li>\n'
        '        <li><b>Що впливає на ціну:</b> складність справи, обсяг документів, кількість засідань, потреба в експертизах.</li>\n'
        '        <li><b>Окремо сплачуються</b> судовий збір, експертизи та інші платежі держави, якщо вони потрібні.</li>\n'
        '      </ul>\n'
        '      <p class="pr-note">Ціни орієнтовні, вказано мінімальну вартість. Остаточна вартість фіксується '
        'в договорі після оцінки вашої справи.</p>\n'
        '      <div class="pr-cta"><a class="btn btn-primary" href="../#contacts">Безкоштовна консультація</a>'
        '<a class="btn btn-ghost" href="tel:+380934664443">+38 (093) 466 44 43</a></div>\n'
        '    </div>\n'
        '  </section>\n'
        '</main>')
    return (PAGE_SHELL
            .replace("{titletag}", esc("Вартість послуг адвоката у Києві – ціни | Олександр Осадько"))
            .replace("{title}", "Вартість послуг адвоката").replace("{desc}",
             "Ціни на послуги адвоката у Києві: ст. 130 КУпАП, розлучення й аліменти, кримінальний захист, документи. Фіксована ціна, перша консультація безкоштовна.")
            .replace("{url}", url).replace("{ogimg}", BASE_URL + "assets/og-image.jpg")
            .replace("{jsonld}", f'<script type="application/ld+json">{jsonld}</script>')
            .replace("{main}", main).replace("{fab}", FAB_HTML).replace("{extra}", ""))


# ---------- ГОЛОВНИЙ ПРОХІД ----------
# ---------- СТИЛЬ «E»: спільна шапка й підвал для внутрішніх сторінок ----------
# Головна (index.html) має власну розмітку; решта сторінок отримують ту саму
# шапку (з кнопкою телефону та вибором способу звʼязку) і підвал. Прохід
# restyle_all() виконується наприкінці білду й ідемпотентний: замінює стару
# шапку/підвал (site-header/site-footer) або вже нові (hm-head/hm-ft), прибирає
# бічні кнопки FAB і нижню панель, підключає css/site.css і assets/site.js.
SITE_CSS_V = "27"
E_CSS_V = "39"
SITE_JS_V = "16"
HM_HEADER = '<header class="hm-head solid hm-static" id="top">\n  <div class="hm-c">\n    <a href="{p}" class="hm-brand"><img src="{p}assets/logo-mark.png" alt="Логотип адвоката Осадька" width="34" height="34"><span>Олександр Осадько<small>Адвокат</small></span></a>\n    <nav class="site-nav" id="nav">\n      <a href="{p}pro-advokata/">Про мене</a>\n      <a href="{p}poslugy/">Послуги</a>\n      <a href="{p}vartist/">Вартість</a>\n      <a href="{p}articles/">Статті</a>\n      <a href="{p}kontakty/">Контакти</a>\n      <a class="nav-cta nav-call" href="tel:+380934664443">Подзвонити 093&nbsp;466&nbsp;44&nbsp;43</a>\n      <a class="nav-cta nav-msg js-chat" href="#">Написати в чат</a>\n    </nav>\n    <button type="button" class="hm-tel js-pick" aria-haspopup="true" aria-expanded="false" aria-controls="hmMenuHead"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg></i>+38 (093) 466 44 43</button>\n    <button type="button" class="hm-tel-m js-pick" aria-label="Звʼязатися з адвокатом" aria-haspopup="true" aria-expanded="false" aria-controls="hmMenuHead"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg></button>\n    <button class="theme-toggle" id="themeToggle" type="button" aria-label="Змінити тему (день/ніч)">\n      <svg class="i-moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>\n      <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>\n    </button>\n    <button class="nav-toggle" id="navToggle" aria-label="Відкрити меню" aria-expanded="false">\n      <span></span><span></span><span></span>\n    </button>\n  </div>\n  <div class="hm-cw hm-cw-head">\n      <div class="hm-menu" id="hmMenuHead" role="menu">\n        <a class="hm-opt hm-o-call" role="menuitem" href="tel:+380934664443"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg></i><span><b>Подзвонити</b><em>+38 (093) 466 44 43</em></span></a>\n        <a class="hm-opt hm-o-tg" role="menuitem" href="https://t.me/adv_osadko" target="_blank" rel="noopener"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21.5 4.3 2.9 11.5c-1.3.5-1.3 1.2-.2 1.5l4.8 1.5 1.8 5.6c.2.6.4.8.9.8.4 0 .6-.2.8-.4l2.3-2.2 4.8 3.5c.9.5 1.5.2 1.7-.8l3.1-14.6c.3-1.3-.5-1.8-1.4-1.4zM9.6 14.6l-.4 4 .1-.1 1.3-3.6 8.4-7.6c.4-.3-.1-.5-.6-.2z"/></svg></i><span><b>Telegram</b><em>@adv_osadko</em></span></a>\n        <a class="hm-opt hm-o-vb" role="menuitem" href="viber://chat?number=%2B380934664443"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11.4 1C8.6 1 3.4 1.6 2.6 7.6c-.6 4.4.2 7.7 2.6 9.6v3.6c0 .4.5.6.8.3l2.6-2.6c.9.1 1.9.2 2.9.2 2.8 0 8-.6 8.8-6.6.9-6.6-2.2-11.1-8.9-11.1zm4.8 13.8c-.4.6-1.2 1.2-2 1.1-2.7-.4-5.6-2.7-6.8-5.5-.3-.8.2-1.8.9-2.2.4-.2.8-.1 1.1.2l1 1.4c.2.3.2.8-.1 1.1l-.4.4c.5 1.2 1.4 2.1 2.6 2.6l.4-.4c.3-.3.8-.3 1.1-.1l1.4 1c.3.2.4.7.1 1z"/></svg></i><span><b>Viber</b><em>написати</em></span></a>\n        <a class="hm-opt hm-o-wa" role="menuitem" href="https://wa.me/380934664443" target="_blank" rel="noopener"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.885-9.885 9.885M20.52 3.449C18.24 1.245 15.24 0 12.045 0 5.463 0 .104 5.359.101 11.945c0 2.096.548 4.142 1.588 5.945L0 24l6.335-1.652a11.882 11.882 0 005.71 1.446h.005c6.585 0 11.946-5.359 11.949-11.945a11.821 11.821 0 00-3.479-8.4"/></svg></i><span><b>WhatsApp</b><em>написати</em></span></a>\n      </div>\n  </div>\n</header>'

HM_FOOTER = '<footer class="hm-ft">\n  <div class="hm-c">\n    <div class="hm-cols">\n      <div>\n        <span class="hm-brand"><img src="{p}assets/logo-mark.png" alt="" width="34" height="34" loading="lazy" decoding="async"><span>Олександр Осадько<small>Адвокат</small></span></span>\n        <p class="hm-ft-about">Представництво в судах,<br>консультації та супровід.<br>Київ та вся Україна.</p>\n      </div>\n      <div><h4>Послуги</h4><ul>\n        <li><a href="{p}poslugy/st-130-kupap.html">Ст. 130 КУпАП</a></li>\n        <li><a href="{p}poslugy/rozluchennia.html">Розлучення та аліменти</a></li>\n        <li><a href="{p}poslugy/kryminalnyi-zahyst.html">Кримінальний захист</a></li>\n        <li><a href="{p}poslugy/stiahnennia-borhiv.html">Стягнення боргів</a></li>\n        <li><a href="{p}poslugy/spadshchyna.html">Спадкові справи</a></li>\n        <li><a href="{p}poslugy/dtp.html">ДТП</a></li>\n        <li><a href="{p}poslugy/">Усі послуги</a></li>\n      </ul></div>\n      <div><h4>Сайт</h4><ul>\n        <li><a href="{p}pro-advokata/">Про мене</a></li>\n        <li><a href="{p}vartist/">Вартість послуг</a></li>\n        <li><a href="{p}kalkulyator-sudovoho-zboru/">Калькулятор судового збору</a></li>\n        <li><a href="{p}articles/">Статті</a></li>\n        <li><a href="{p}kontakty/">Контакти</a></li>\n        <li><a href="{p}vidguk/">Залишити відгук</a></li>\n      </ul></div>\n      <div><h4>Контакти</h4><ul>\n        <li><a class="hm-ftel" href="tel:+380934664443">+38 (093) 466 44 43</a></li>\n        <li><a class="hm-fi hm-fmail" href="mailto:adv.osadko@gmail.com"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4.25-8 5-8-5V6l8 5 8-5v2.25z"/></svg>adv.osadko@gmail.com</a></li>\n        <li class="hm-fi hm-faddr"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z"/></svg><span>03049, м.&nbsp;Київ, просп.&nbsp;Повітряних Сил, 20/1, оф.&nbsp;2</span></li>\n        <li class="hm-fi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 10.4 3.2 1.9-.8 1.3L11 13V7h2z"/></svg>Пн–Пт, 9:00–18:00</li>\n      </ul></div>\n    </div>\n    <div class="hm-bottom"><span>© <span id="year"></span> Адвокат Олександр Осадько</span><a href="{p}privacy/">Політика конфіденційності</a></div>\n  </div>\n</footer>'


def restyle_page(html):
    """Повертає сторінку з новою шапкою/підвалом (або без змін, якщо шапки немає)."""
    m = re.search(r'<header class="(?:site-header|hm-head[^"]*)"[^>]*>.*?</header>', html, re.S)
    if not m:
        return html
    pm = re.search(r'<a href="([^"]*)" class="(?:hm-)?brand"', m.group(0))
    p = pm.group(1) if pm else "../"
    if p in ("#top", ""):
        p = "./"
    html = html[:m.start()] + HM_HEADER.replace("{p}", p) + html[m.end():]
    html = re.sub(r'<footer class="(?:site-footer|hm-ft)">.*?</footer>',
                  lambda _: HM_FOOTER.replace("{p}", p), html, count=1, flags=re.S)
    html = re.sub(r'\n?<div class="fab"[^>]*>.*?class="fab-btn fab-top".*?</button>\s*</div>\n?', "\n", html, flags=re.S)
    html = re.sub(r'\n?<div class="mcta"[^>]*>.*?</div>\n?', "\n", html, flags=re.S)
    # Сторінка вже на спільному файлі css/all.css (див. bundle_css) – лінки не чіпаємо.
    if "css/all.css" not in html:
        html = re.sub(r'\s*<link rel="stylesheet" href="[^"]*css/site\.css\?v=\d+">', "", html)
        html = re.sub(r'\s*<link rel="stylesheet" href="[^"]*css/e\.css\?v=\d+">', "", html)
        html = re.sub(r'\s*<script defer src="[^"]*assets/site\.js\?v=\d+"></script>', "", html)
        html = re.sub(r'(<link rel="stylesheet" href="([^"]*)css/style\.css\?v=\d+">)',
                      lambda mm: (mm.group(1) + f'\n  <link rel="stylesheet" href="{mm.group(2)}css/site.css?v={SITE_CSS_V}">'
                                  f'\n  <link rel="stylesheet" href="{mm.group(2)}css/e.css?v={E_CSS_V}">'
                                  f'\n  <script defer src="{mm.group(2)}assets/site.js?v={SITE_JS_V}"></script>'),
                      html, count=1)
    if re.search(r'<body(?:\s[^>]*)?>', html) and not re.search(r'<body[^>]*class="[^"]*\bhm\b', html):
        if re.search(r'<body class="', html):
            html = re.sub(r'<body class="', '<body class="hm ', html, count=1)
        else:
            html = html.replace("<body>", '<body class="hm">', 1)
    return html


def restyle_all():
    """Застосовує стиль «E» до всіх сторінок, окрім головної та службових інструментів."""
    files = (glob.glob(os.path.join(ART, "*.html")) + glob.glob(os.path.join(POSLUGY, "*.html"))
             + [os.path.join(ROOT, d, "index.html") for d in ("kontakty", "pro-advokata", "kalkulyator-sudovoho-zboru", "vartist", "privacy")]
             + [os.path.join(ROOT, "404.html")])
    n = 0
    for path in files:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            html = f.read()
        new = restyle_page(html)
        if new != html:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            n += 1
    return n


# ---------- ОДИН ФАЙЛ СТИЛІВ ----------
# css/fonts.css + style.css + site.css + e.css → css/all.css: один запит замість
# чотирьох, без коментарів і без правил, селектори яких не трапляються ні в
# розмітці сторінок, ні в скриптах. Вихідні файли лишаються джерелом правок
# (і їх далі підключають службові сторінки: /dogovir/, /vidguk/, /p/, /webapp/).
CSS_PARTS = ("fonts.css", "style.css", "site.css", "e.css")


def _css_split(css):
    """Ділить CSS на блоки верхнього рівня: (прелюдія, тіло | None)."""
    out, i, n = [], 0, len(css)
    while i < n:
        j = i
        while j < n and css[j] not in "{;":
            j += 1
        if j >= n:
            break
        if css[j] == ";":
            out.append((css[i:j].strip(), None))
            i = j + 1
            continue
        depth, k = 1, j + 1
        while k < n and depth:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
            k += 1
        out.append((css[i:j].strip(), css[j + 1:k - 1]))
        i = k
    return out


def _css_purge(css, corpus):
    def used(sel):
        names = re.findall(r'[.#](-?[A-Za-z_][\w-]*)', re.sub(r'\[[^\]]*\]', '', sel))
        return all(nm in corpus for nm in names)

    def walk(src):
        res = []
        for pre, body in _css_split(src):
            if body is None:
                if pre:
                    res.append(pre + ";")
            elif pre.startswith(("@media", "@supports", "@layer", "@container")):
                inner = walk(body)
                if inner:
                    res.append(pre + "{" + inner + "}")
            elif pre.startswith("@"):
                res.append(pre + "{" + body.strip() + "}")
            else:
                keep = [x.strip() for x in re.split(r',(?![^()]*\))', pre) if used(x)]
                if keep and body.strip():
                    res.append(",".join(keep) + "{" + body.strip() + "}")
        return "".join(res)
    return walk(css)


def bundle_css():
    css = ""
    for name in CSS_PARTS:
        with open(os.path.join(ROOT, "css", name), encoding="utf-8") as f:
            css += f.read() + "\n"
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    pages = (glob.glob(os.path.join(ART, "*.html")) + glob.glob(os.path.join(POSLUGY, "*.html"))
             + [os.path.join(ROOT, d, "index.html") for d in ("kontakty", "pro-advokata", "kalkulyator-sudovoho-zboru", "vartist", "privacy")]
             + [os.path.join(ROOT, "404.html"), os.path.join(ROOT, "index.html")])
    pages = [x for x in pages if os.path.exists(x)]
    corpus = ""
    for path in pages + glob.glob(os.path.join(ROOT, "assets", "*.js")) + [os.path.abspath(__file__)]:
        with open(path, encoding="utf-8") as f:
            corpus += f.read()
    css = _css_purge(css, corpus)
    css = re.sub(r'\s+', ' ', css)
    css = re.sub(r'\s*([{};,>])\s*', r'\1', css).replace(";}", "}")
    with open(os.path.join(ROOT, "css", "all.css"), "w", encoding="utf-8") as f:
        f.write(css)
    ver = hashlib.md5(css.encode("utf-8")).hexdigest()[:8]
    link_re = re.compile(r'<link rel="stylesheet" href="([^"]*?)css/(?:fonts|style|site|e|all)\.css\?v=\w+">\s*')
    n = 0
    for path in pages:
        with open(path, encoding="utf-8") as f:
            html = f.read()
        if "css/site.css" not in html and "css/all.css" not in html:
            continue
        first = link_re.search(html)
        if not first:
            continue
        prefix = "/" if path.endswith("404.html") else first.group(1)
        indent = html[html.rfind("\n", 0, first.start()) + 1:first.start()]
        done = []

        def sub(m):
            if done:
                return ""
            done.append(1)
            return f'<link rel="stylesheet" href="{prefix}css/all.css?v={ver}">\n{indent}'
        new = link_re.sub(sub, html)
        if new != html:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            n += 1
    return n, len(css)


def main():
    os.makedirs(ART, exist_ok=True)
    all_arts = load_articles()
    # Дублі-транслітерації позначені полем "redirect_to" – вони не входять до
    # переліків, sitemap, лічильника та внутрішніх посилань; на їхньому місці
    # рендериться сторінка-редирект на канонічну статтю (див. render_redirect).
    redirects = [a for a in all_arts if a.get("redirect_to")]
    arts = [a for a in all_arts if not a.get("redirect_to")]
    live_slugs = {a["slug"]: a for a in arts}
    for r in redirects:
        tgt = r.get("redirect_to")
        if tgt not in live_slugs:
            raise ValueError(f"{r['slug']}: redirect_to='{tgt}' не вказує на наявну канонічну статтю")
    n = len(arts)
    auto_anchors = build_auto_anchors(arts)
    seealso_map = build_all_seealso(arts)

    # Популярність як build-time сигнал: кількість вхідних внутрішніх посилань
    # (наскільки центральною є тема). Використовується для сортування в каталозі.
    _inbound = {}
    for _blk in seealso_map.values():
        for _it in _blk["items"]:
            _inbound[_it["slug"]] = _inbound.get(_it["slug"], 0) + 1
    for a in arts:
        a["_pop"] = _inbound.get(a["slug"], 0)

    for a in arts:
        page = render_article(a, arts, seealso_map)
        with open(os.path.join(ART, a["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(page)

    # Сторінки-редиректи для дублів (301-еквівалент на статиці).
    for r in redirects:
        page = render_redirect(r, live_slugs[r["redirect_to"]]["title"])
        with open(os.path.join(ART, r["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(page)

    with open(os.path.join(ART, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_catalog(arts))

    hubs = [c for c in ORDER if any(a["cat"] == c for a in arts)]
    for c in hubs:
        with open(os.path.join(ART, c + ".html"), "w", encoding="utf-8") as f:
            f.write(render_hub(c, arts))

    landings = load_landings()
    if landings:
        os.makedirs(POSLUGY, exist_ok=True)
        for l in landings:
            with open(os.path.join(POSLUGY, l["slug"] + ".html"), "w", encoding="utf-8") as f:
                f.write(render_landing(l))
        # Окрема сторінка «Послуги» (перелік → лендінги).
        with open(os.path.join(POSLUGY, "index.html"), "w", encoding="utf-8") as f:
            f.write(render_services_index(landings))
    # Окрема сторінка «Контакти».
    kontakty_dir = os.path.join(ROOT, "kontakty")
    os.makedirs(kontakty_dir, exist_ok=True)
    with open(os.path.join(kontakty_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_contacts())
    # Калькулятор судового збору.
    os.makedirs(os.path.join(ROOT, "kalkulyator-sudovoho-zboru"), exist_ok=True)
    with open(os.path.join(ROOT, "kalkulyator-sudovoho-zboru", "index.html"), "w", encoding="utf-8") as f:
        f.write(render_zbir())
    # Окрема сторінка «Про адвоката».
    os.makedirs(os.path.join(ROOT, "pro-advokata"), exist_ok=True)
    with open(os.path.join(ROOT, "pro-advokata", "index.html"), "w", encoding="utf-8") as f:
        f.write(render_about(len(arts)))
    # Окрема сторінка «Вартість».
    os.makedirs(os.path.join(ROOT, "vartist"), exist_ok=True)
    with open(os.path.join(ROOT, "vartist", "index.html"), "w", encoding="utf-8") as f:
        f.write(render_prices())

    restyled = restyle_all()
    c1, c2 = update_homepage_count(n)
    bundled, css_size = bundle_css()
    # Статті з "noindex" не потрапляють у карту сайту й RSS (але лишаються в рубриках).
    indexable = [a for a in arts if not a.get("noindex")]
    write_sitemap(indexable, landings)
    write_feed(indexable)
    write_robots()
    write_llms(arts, landings)
    write_chat_kb(landings)
    write_chat_faq(landings)

    missing_slug = [s for s in FEATURED if s not in {a["slug"] for a in arts}]
    print(f"Побудовано статей: {n}; тематичних хабів: {len(hubs)}; лендінгів послуг: {len(landings)}; редиректів-дублів: {len(redirects)}")
    print(f"Авто-анкорів згенеровано: {auto_anchors}; усього анкорів: {len(LINK_TERMS)}")
    print(f"Оновлено лічильник на головній: секція={c1}, кнопка={c2}")
    print(f"Стиль «E» застосовано до сторінок: {restyled}")
    print(f"Стилі зібрано в css/all.css: {css_size} байт, сторінок: {bundled}")
    if missing_slug:
        print(f"⚠ Обрані статті відсутні в даних: {missing_slug}")
    print("Готово: articles/, poslugy/, articles/index.html, index.html, sitemap.xml, robots.txt")


if __name__ == "__main__":
    main()
