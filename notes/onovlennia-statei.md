# Оновлення статей: черга й журнал

Мета: посилити статті, які Google прочитав, але не взяв в індекс (експорти Search Console від 28.11.2026),
і виправити статті із застарілими нормами. Темп — дві партії по шість статей на тиждень (вівторок і п’ятниця).

## Правила роботи

- Сайт Ради з грудня 2026 віддає перевірку браузера: звичайний curl отримує 405, текст відкривається через Playwright (сторінка `/laws/show/<id>/print`, зачекати ~9 с).
- Оформлення за скілом seo-geo (з 05.12.2026): лише коротке тире «–», опис до 155 знаків, заголовок вкладки до 60.
- Кожну норму звіряти з чинною редакцією на zakon.rada.gov.ua (адреса `/laws/show/<id>/print/page2` віддає повний текст; КУпАП — id `8073-10`).
- Практику Верховного Суду звіряти з Базою правових позицій (lpd-api-prod.court.gov.ua); непідтверджених постанов не цитувати.
- Перший абзац відповідає на запит; далі конкретика: строки, суми, порядок дій; наприкінці «Коротко» і 6–7 питань-відповідей.
- Публікувати лише перевірене. Про кожну партію коротко звітувати власникові сайту.
- Після публікації відмічати статтю в журналі нижче.

## Що з’ясовано про зміни в законах (враховувати в усіх статтях)

- Господарський кодекс втратив чинність; поставку й розрахунки регулює ЦК.
- Абз. 2 ч. 3 ст. 549 ЦК: пеня за прострочення грошового зобов’язання — подвійна облікова ставка НБУ за законом (з серпня 2025).
- Новий Закон про ОСЦПВ № 3720-IX (з 01.01.2025): ліміт за майно 250 000 грн на потерпілого; рішення страховика 60/90 днів; заява про виплату — 1 рік (майно), 3 роки (здоров’я); пряме врегулювання (ст. 19).
- Ч. 1 ст. 233 КЗпП: тримісячний строк для вимог про зарплату визнано неконституційним (Рішення КСУ № 1-р/2025 від 11.12.2025).
- Судовий збір 2026: прожитковий мінімум 3 328 грн.
- Позовна давність: п. 19 Прикінцевих положень ЦК (зупинення на час війни) виключено Законом № 4434-IX; з 04.09.2025 давність знову спливає.
- За договором позики (кредиту) у воєнний стан і 30 днів після нього 3 % річних, інфляційні й неустойку не нараховують (п. 18 Прикінцевих положень ЦК; ВС 13.03.2024 № 350/711/22).
- Судовий наказ за договором (п. 7 ч. 1 ст. 161 ЦПК) — лише проти юридичної особи чи ФОП; до фізичної особи — позов.
- Законна пеня (ст. 549 ЦК) — тільки для грошових зобовʼязань; за зрив строків робіт неустойка лише за договором або ст. 10 Закону про захист прав споживачів (3 % за день).
- Для ДТП у стані спʼяніння (ст. 286-1 КК) заборонені звільнення з випробуванням (ст. 75 КК) і звільнення за каяттям чи примиренням (ст. 45, 46 КК).
- На вимогу страхувальника до страховика про страхову виплату (КАСКО) позовна давність не поширюється (п. 5 ч. 1 ст. 268 ЦК); новий Закон «Про страхування» № 1909-IX: підстави відмови — ст. 104.
- Строк прийняття спадщини воєнний стан не зупиняє: ЦК такого не передбачає, постанова КМУ № 164 інших правил встановити не може (ВС 21.06.2023 № 175/1404/19).
- Скарга у сфері державної реєстрації (ст. 34 Закону № 755-IV): 30 днів, не пізніше 6 місяців, строк не поновлюють.
- МТСБУ не платить за авто без полісу, якщо й пошкоджене авто не застраховане (п. 1 ч. 1 ст. 43 Закону про ОСЦПВ).
- Спадкоємець іпотекодавця – майнового поручителя не відповідає за основне зобовʼязання, лише в межах вартості предмета іпотеки (ч. 3 ст. 23 Закону «Про іпотеку»); кредитор має 6 місяців з дня одержання свідоцтва про право на спадщину (ст. 1281 ЦК).
- Воєнний стан: звільнення з ініціативи роботодавця під час лікарняного чи відпустки допускається, ст. 43 КЗпП не застосовується (ст. 5 Закону № 2136-IX).
- Фінмоніторинг (Закон № 361-IX): зупинення операції банком – 2 робочі дні, Держфінмоніторингом – до 7 робочих днів (ст. 23); звільнення від відповідальності – ч. 3 ст. 35.

## Зроблено

- [x] yavka-z-povynnoyu (28.11.2026)
- [x] domashniy-aresht (28.11.2026)
- [x] zakryttia-kryminalnoho-provadzhennia (28.11.2026)
- [x] total-avto (28.11.2026)
- [x] porushennia-strokiv-postavky (28.11.2026)
- [x] szch-vidpovidalnist (28.11.2026)
- [x] vidmova-strakhovoi-osago (28.11.2026)
- [x] strahove-vidshkoduvannya (28.11.2026)
- [x] elektronnyi-polis-osago (28.11.2026)
- [x] stiahnennia-borhu-kontragent (28.11.2026)
- [x] neustojka-penja (28.11.2026)
- [x] vidpovidalnist-za-porushennia-dogovoru-postavky (28.11.2026)
- [x] vidpovidalnist-za-nesvoyechasne-vykonannya-robit (29.11.2026)
- [x] vidpovidalnist-za-porushennia-dogovoru-poziky (29.11.2026)
- [x] yak-povernuty-borh (29.11.2026)
- [x] dostrokove-rozirvannya-orendy (29.11.2026)
- [x] vidshkoduvannia-za-poshkodzhennya-avto (29.11.2026)
- [x] dtp-algorytm (29.11.2026)
- [x] dtp-z-pishohodom (01.12.2026)
- [x] spory-kasko-strahova (01.12.2026)
- [x] vidpovidalnist-za-dtp-u-netverezomu-stani (01.12.2026)
- [x] vidshkoduvannya-moralnoi-shkody-pry-dtp (01.12.2026)
- [x] dtp-bez-strakhovky (01.12.2026)
- [x] emansypatsiya (01.12.2026)
- [x] inklyuzyvna-osvita-prava (03.12.2026)
- [x] reyestraciya-narodzhennia-dytyny (03.12.2026)
- [x] amnistiya (03.12.2026)
- [x] dogovir-renty (03.12.2026)
- [x] vidmova-vid-dogovoru-poslug (03.12.2026)
- [x] povernennia-avto-avtosalonu (03.12.2026)
- [x] pensiya-po-invalidnosti (05.12.2026)
- [x] vidpovidalnist-za-porushennia-dogovoru-darunku (05.12.2026)
- [x] yama-na-dorozi-vidshkoduvannia (05.12.2026)
- [x] usynovlennia-vidchymom (05.12.2026)
- [x] zastava-mayna (05.12.2026)
- [x] evakuatsiya-avto (05.12.2026)
- [x] reyestraciya-shlyubu-onlain (08.12.2026)
- [x] vidstrochka-studenty (08.12.2026)
- [x] avtofiksatsiya-shtrafy (08.12.2026)
- [x] bronjuvannia-vid-mobilizatsii (08.12.2026)
- [x] obstavyny-pom-yakshennia (08.12.2026)
- [x] podil-borgiv-podruzhzhya (08.12.2026)
- [x] pozbavlennya-batkivskyh-prav (08.12.2026)
- [x] pravo-na-vidmovu-vid-svidchennia (08.12.2026)
- [x] pravovyj-rezhym-mayna-podruzhzhya (08.12.2026)
- [x] rozirvannya-dohovoru (08.12.2026)
- [x] spozhyvchyi-kredyt-zmenshyty-borh (08.12.2026)
- [x] vidmova-u-pensii (08.12.2026)
- [x] oskarzhennia-rishennya-dms (11.12.2026)
- [x] vyplaty-viyskovym-ubd (11.12.2026)
- [x] zahyst-vid-kolektoriv (11.12.2026)
- [x] zavdatok-avans (11.12.2026)
- [x] spadschyna-pryynyaty (11.12.2026)
- [x] vidmova-u-reyestratsii-fop (11.12.2026)
- [x] vidnovlennia-vtrachenoho-provadzhennia (15.12.2026)
- [x] spadkuvannia-ipoteky (15.12.2026)
- [x] nezakonne-zvilnennya (15.12.2026)
- [x] vidvid-suddi (15.12.2026)
- [x] vidpovidalnist-za-nezakonne-vykorystannya-torhovoi-marky (15.12.2026)
- [x] blokuvannia-rahunku-finmonitoryng (15.12.2026)

## Черга 1: статті із застарілими нормами (спершу вони)


## Черга 2: не в індексі, але мали покази (за пріоритетом)

- [ ] dohovir-zberihannia (business, показів 7)
- [ ] okrema-uhvala-sudu (process, показів 7)
- [ ] oskarzhennia-publichnyh-zakupivel (admin, показів 7)
- [ ] stvorennia-osbb (realty, показів 7)
- [ ] vidmova-dozvil-zbroya (admin, показів 5)
- [ ] vidmova-u-vydachi-zahranpasporta (admin, показів 5)
- [ ] daruvannya-neruhomosti (realty, показів 4)
- [ ] ponovlennya-protsesualnogo-stroku (process, показів 4)
- [ ] zustrichnyi-pozov (process, показів 4)
- [ ] vstanovlennya-faktu-rodynnyh-vidnosyn (process, показів 3)
- [ ] zaborona-vyizdu-borzhnyku (process, показів 3)
- [ ] zakryttia-fop (business, показів 3)
- [ ] blokuvannia-podatkovyh-nakladnyh (business, показів 2)
- [ ] dystanciyna-robota-oformlennia (labor, показів 2)
- [ ] kasatsiine-oskarzhennia (process, показів 2)
- [ ] likvidaciya-tovarystva-poryadok (business, показів 2)
- [ ] neoformleni-trudovi-vidnosyny (labor, показів 2)
- [ ] oskarzhennia-vidmovy-litsenziya (admin, показів 2)
- [ ] skasuvannia-daruvannia (realty, показів 2)
- [ ] skasuvannia-sudovoho-nakazu (process, показів 2)
- [ ] zabezpechennia-dokaziv (process, показів 2)
- [ ] zapovit (realty, показів 2)
- [ ] dozvil-na-pratsevlashtuvannia-inozemtsiv (labor, показів 1)
- [ ] ierobota-hrant-vlasna-sprava (business, показів 1)
- [ ] kompensatsiia-vidpustka (labor, показів 1)
- [ ] spadkovi-borhy (realty, показів 1)
- [ ] spadkuvannia-za-zakonom (realty, показів 1)
- [ ] spory-z-zabudovnykom (realty, показів 1)
- [ ] vidmova-u-pryyomi-na-robotu (labor, показів 1)
- [ ] vykonannia-rishennia-proty-derzhorganu (admin, показів 1)
- [ ] vyrobnycha-travma (labor, показів 1)
- [ ] vyznannya-prava-vlasnosti (realty, показів 1)
- [ ] yak-uklasty-dohovir (business, показів 1)

## Черга 3: відкриті для індексації, але Google їх не взяв (звіт GSC 11.12.2026)

- [ ] administratyvnyi-aresht ()
- [ ] apelyatsiia-na-vyrok ()
- [ ] batkivski-prava-vidnovlennia ()
- [ ] bezdiyalnist-organu ()
- [ ] dostup-do-publichnoi-informatsii ()
- [ ] dosudove-vrehulyuvannya ()
- [ ] hrafik-spilkuvannya-z-dytynoyu ()
- [ ] kupivlya-kvartyry ()
- [ ] materialna-vidpovidalnist-pratsivnyka ()
- [ ] nevyplata-zarplaty ()
- [ ] neyakisna-posluha ()
- [ ] obshuk ()
- [ ] ogljad-na-spjaninnja ()
- [ ] orenda-zemelnoi-dilyanky ()
- [ ] oskarzhennia-podatkovyh-povidomlen-rishen ()
- [ ] osporyuvannya-batkivstva ()
- [ ] pensiya-chornobyltsiam ()
- [ ] podil-biznesu-podruzhzhya ()
- [ ] poterpilyi-prava ()
- [ ] pozbavlennya-prav ()
- [ ] pryvatyzatsiia-zemli ()
- [ ] rozpyska-pro-pozyku ()
- [ ] shkoda-vid-derzhorganu ()
- [ ] shkoda-vid-dytyny ()
- [ ] stiahnennia-zaborhovanosti-alimenty ()
- [ ] trudovyi-vs-tsph ()
- [ ] uhoda-pro-vyznannya-vynuvatosti ()
- [ ] upushchena-vyhoda ()
- [ ] vidpovidalnist-za-porushennia-pravyl-parkuvannya ()
- [ ] vidstoronennia-vid-roboty ()
- [ ] vykonavche-provadzhennya ()
- [ ] vyplaty-vpo ()
- [ ] vyselennia-z-zhytla ()
- [ ] yak-podaty-pozov ()
- [ ] zabezpechennya-pozovu ()
- [ ] zahyst-personalnyh-danyh ()
- [ ] zahyst-reputatsiyi ()
- [ ] zahyst-shahraystvo ()
- [ ] zapobizhnyi-zahid ()
- [ ] zatoplennia-kvartyry ()
- [ ] zayava-pro-zlochyn ()
- [ ] znyklyi-bezvisty ()

## Черга 4 – старі статті, які вже мають покази в Google (звіт GSC 15.12.2026)

Пріоритетні: робити перед «Чергою 3». У дужках – покази за 3 місяці і середня позиція.

- [ ] `samopredstavnytstvo-v-sudi` (75 / 89.19)
- [ ] `vidpovidalnist-za-porushennia-pravyl-tehniky-bezpeky` (41 / 8.07)
- [ ] `rozirvannya-shlyubu` (38 / 67.92)
- [ ] `vidpustka-viyskovosluzhbovtsya` (36 / 10.44)
- [ ] `vidshkoduvannia-za-neyakisnyj-remont` (35 / 7.83)
- [ ] `zminy-do-kolektyvnoho-dogovoru` (32 / 6.66)
- [ ] `komisiya-trudovi-spory` (27 / 6.89)
- [ ] `ieoselia-pilhova-ipoteka` (26 / 44.23)
- [ ] `pershyi-dopyt` (22 / 89.82)
- [ ] `vidstuplennia-prava-vymohy` (21 / 64.81)
- [ ] `emfitevzys-superfitsii` (21 / 8)
- [ ] `zahyst-avtorskyh-prav` (20 / 79.9)
- [ ] `onlain-pokupka-povernennia` (19 / 11.47)
- [ ] `vidnovlennya-na-viyskovii-sluzhbi` (16 / 9.19)
- [ ] `harantiynyi-remont-tovaru` (15 / 7.93)
- [ ] `dohovir-faktorynhu` (12 / 56.33)
- [ ] `korporatyvnyi-dohovir` (11 / 71.64)
- [ ] `zmina-sposobu-vykonannia-rishennya` (10 / 18.4)
- [ ] `pravovyj-rezhym-dachi` (10 / 6.7)
- [ ] `dopyt-svidka-prava` (9 / 12.67)
- [ ] `dohovir-doruchennia` (9 / 6.11)
- [ ] `vidpovidalnist-za-porushennia-pravyl-pozhezhnoi-bezpeky` (8 / 11)
- [ ] `trudovyi-dohovir-strokovyi` (7 / 14.57)
- [ ] `zastava-zapobizhnyi-zahid` (6 / 17.83)
- [ ] `rozmytnennia-avto` (6 / 8.33)
- [ ] `nadurochna-robota-oplata` (6 / 7.83)
- [ ] `zminy-do-korporatyvnoho-dogovoru` (5 / 2.6)

## Примітка про КУпАП (15.12.2026)

На zakon.rada.gov.ua ідентифікатор `80731-10` – архівна редакція до 07.05.2017. Чинний текст – `8073-10`. Через це у статті про торговельні марки 15.12 був застарілий штраф за ст. 51-2 (виправлено: 50–300 НМДГ). Ст. 130 чинна: 1 000 / 2 000 / 3 000 НМДГ; ч. 2 – або арешт 10 діб; ч. 3 – конфіскація ТЗ або арешт 15 діб; строк – ч. 6 ст. 38 (1 рік).
