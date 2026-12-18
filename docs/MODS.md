# Состав сборки

## Совместимость

Таблица [исходного состава](../pack/base-mods.tsv) содержит 198 записей клиентского манифеста с точными ID файлов, SHA-256, ссылками и доступными зависимостями JAR. `present_on_server=yes` означает активный файл в оригинальном серверном архиве. Ссылка, среда, версия, объявленные зависимости, лицензия и результат проверки новых файлов приведены в [файле закреплённых версий](../pack/files.lock.json). Список клиентских файлов создаёт [сборщик](../tools/release/build.py).

| Группа | Активные версии и зависимости | Состояние |
|---|---|---|
| Инфекция | [Spore 2.2.0j](https://www.curseforge.com/minecraft/mc-mods/fungal-infection-spore/files/8342816), Infestation Expansion `1.0.6`, Spore & Underground Bunker Spawner Compat `2` из базы | Загрузка на сервере подтверждена. Исправлен ID в таблице добычи заражённого серого цемента. Длительное развитие инфекции пока не измерялось. |
| Переработка биомассы | The Biomass Must Grow `1.0`, Spore от `2.1.3` и Create | Публикация Minigato668 для Forge с лицензией MIT. JAR загружается из `mods/` на клиенте и на сервере. |
| Добыча | Simple Hammers `0.0.3`, Sifting `1.8.6-6.0.6`, Mechanical Extruder `1.6.11-6.0.6`, Ore Excavation `1.6.5` | Загружаются с Create `6.0.8`. Quarry `1.1.0` требует Forge `47.4.28`, Create `6.0.8` и GeckoLib `4.x`. Карьер включён в 0.2.0-alpha. |
| Промышленность | Immersive Engineering `10.2.0-183`, Diesel Generators `1.3.9` из базы, Metallurgy `1.0.1`, Create Connected `1.2.3`, New Age `1.2.0`, Crafts & Additions `1.3.3`, Immersive Petroleum `4.3.1-36b` | New Age встраивает ESL `1.1.3`. Petroleum требует Forge от `47.4.6`. Энергетические цепочки, производительность и совместная работа требуют игровых замеров. |
| Высокие технологии | Mekanism, Generators и Tools `10.4.16.80`, AE2 `15.4.12` с GuideME `20.1.14`, MEGA Cells `2.4.6`, PneumaticCraft `6.0.20` | Общий профиль. Sophisticated Storage `1.4.25` отложен после ошибок рецептов Quark и достижений Chipped. Исходные Sophisticated Backpacks и Core остаются. |
| Командная игра | FTB Quests `2001.4.18`, Library `2001.2.12`, Teams `2001.3.2`, FTB Chunks `2001.3.8`, Lootr `0.7.35.94`, Chunky `1.3.146`, Spark | Chunky установлен на сервере. Эффект привата на заражение ещё нужно подтвердить. |
| Карта отряда | JourneyMap `6.0.8`, JourneyMap Shared Maps `1.8`, JourneyMap Teams `1.3.1` | Разведка и дальний радар ограничены участниками одного отряда FTB Teams. |
| Порох | Just Gunpowder `1.2.3` | Рецепт переплавки серной пыли проверен через Prism на выделенном сервере. |
| Конфигурация и руководства | Paxi `4.0`, Patchouli `84.1`, KubeJS `2001.6.5-build.26`, Rhino `2001.2.3-build.10`, LootJS `2.13.1` | Новые квесты используют библиотеку FTB, командную систему и локализации `ru_ru` и `en_us`. |

Тег `tbmg:raw_meat` в CFA содержит сырое мясо из Minecraft и Farmer’s Delight. Это позволяет рецепту переработки мяса и желчи работать в текущем составе модов.

### Транспорт

| Компонент | Версия | Механики и проверка |
|---|---|---|
| Valkyrien Skies | `2.4.11` | Движущиеся физические конструкции. Kotlin for Forge `4.12.0` уже в базе. |
| Clockwork | `0.5.6` | Роторы, пропеллеры и воздушные конструкции. Kelvin `0.5.0` встроен. |
| Trackwork | `1.2.3` | Гусеницы, колёса и подвеска. |
| Eureka! Ships! | `1.6.3` | Суда и простые подвижные конструкции. Версия выбрана по архиву Sixth Valkyrien `1.5.0`. |
| Tournament Reforged | `1.0.3` | Дополнительные компоненты для физических конструкций. Зависимость Valkyrien Skies `2.4.9+`. |
| Create Big Cannons | `5.11.4` | Игровые орудия. Ritchie’s Projectile Library `2.1.1` и Create `6.0.7+`. |

На выделенном сервере испытаны движение, встречные столкновения и начальное пересечение корпусов. Полёт, посадка, ручное управление, перенос предметов и сохранение машин требуют проверки в игре. Подробности приведены в [результатах испытаний](TESTING.md). В ориентире есть Interactive и CC: Tweaked. Они исключены из состава текущего профиля. [Sixth Valkyrien](https://modrinth.com/modpack/sixth-valkyrien) · [Документация Clockwork](https://valkyrienskies.org/wiki/Clockwork) · [Tournament Reforged](https://modrinth.com/mod/vs-tournament-reforged/version/9UaEkxMW)

[VSSW Performance Fix 1.1.6](https://www.curseforge.com/minecraft/mc-mods/vssw-performance-fix/files/7801794) оптимизирует снаряды, щиты и турели [Valkyrien Space War 0.6.18](https://www.curseforge.com/minecraft/mc-mods/valkyrien-space-war/files/7181059). В 0.4.0-alpha Space War устанавливается на обе стороны, фикс только на сервер. При загрузке VsswCommands мод CFA перенаправляет ссылки на RelativeVector3 и RelativeVector3Argument в пакет command.arguments VS 2.4.11. Исходные JAR остаются без изменений.

CFA адаптирует камеру, сборщик, загрузку схем, соединения приводов и обработчики усилий Space War 0.6.18 к VS 2.4.11. Сервер перемещает корабельный снаряд до проверенной точки после расчёта щитов и столкновений. Сопротивление и гравитация применяются один раз для следующего шага. Неразрушаемые блоки останавливают снаряд. При смене версии VS или Space War повторите [проверку обстрела](TESTING.md) и убедитесь, что исходный обработчик физических тиков не начал работать одновременно с исправлением.

В клиентском `config/xenon++.toml` исключение `valkyrien_space_war:*` в `xenonextras.performance.distanceCulling.tileEntities.whitelist` сохраняет видимость палубных турелей. При ручном обновлении существующего профиля добавьте его к текущему списку, сохранив `waterframes:*`.

В `config/vssw_perf_fix.properties` отключены ограничение количества снарядов и пропуск тиков вдали от игрока. Сохранены настройки фильтрации пакетов, кэша щитов и повторной загрузки чанков. В исходном профиле при `cap.maxProjectiles=200` сервер всё равно принял 256 снарядов за залп. Результаты замеров относятся к связке модов целиком.


### TaCZ и тактика

| Компонент | Версия / расположение | Состояние |
|---|---|---|
| TaCZ | `1.1.8-hotfix2`, `mods/` | Заменяет `1.1.7-hotfix2` из 2.1.0. Базовые интеграции TaCZ Create, Suppressing, Ammo Query, Presence и X Guns Lights остаются в манифесте. |
| LRTactical | `0.4.3`, `mods/` | Точный вариант, с которым автор тестировал BgyAg. |
| Fracture Point | `3.0.0-PT2`, `mods/` | Требует GeckoLib от `4.8`. Нужен `4.8.4`, оригинальный GeckoLib Oculus Compat снят после ошибки запуска. В базе уже есть провайдер `curios` от Curios Compat Layer for Accessories. |
| BgyAg | `1.0.0`, `tacz/` | Пак найден TaCZ при запуске. Рецепты LRTactical меняются внутри локальной копии полного ZIP. |
| Alm’s Ammo Crafting Additions | `1.0.0`, `config/paxi/datapacks/` | Датапак из базы. Его загружает Paxi. |
| Suffuse GunSmoke, COD Equipment | `1.0.8-hotfix`, `1.2.0` | Отдельные кандидаты. В профиле alpha отсутствуют. |

Исходные встроенные ресурсы TaCZ берутся из его модов. Paxi загружает таблицы добычи бункеров CFA и рецепты Alm’s. [Пара TaCZ и LRTactical для BgyAg](https://www.curseforge.com/minecraft/customization/tacz-lrtactical-bgyags-consumables) · [Fracture Point](https://www.curseforge.com/minecraft/mc-mods/fracture-point/files/8673148)

### JEI и графика

| Мод | Версия | Роль |
|---|---|---|
| JEI | `15.20.0.129` из базы | Рецепты и применения предметов. |
| JER | `1.4.0.247` из базы | Добыча, контейнеры, данные о рудах. |
| JER Integration | `5.5.0` из базы | Расширения совместимости JER. |
| JEP | `3.0.1` из базы | Профессии и рабочие блоки жителей. |
| JEI++ | `1.0.9` | Деревья рецептов и группировка на клиенте. |
| JEED | `2.2.5` | Список эффектов. Описания специфичных эффектов нужно проверить в игре. |

Начальный графический профиль наследует Xenon, Oculus, Entity Culling, ImmediatelyFast и BadOptimizations из оригинала. Embeddium с Oculus использовался в референсной сборке. Его следует проверять в отдельной копии с заменой Xenon. Одновременная установка двух рендереров в профиль не заложена. Результаты замеров FPS, MSPT и связки с шейдерами пока отсутствуют. [JEI++ 1.0.9](https://www.curseforge.com/minecraft/mc-mods/jei-plus-plus/files/9491311)

Phayriosis, Create Deco, Create: Interiors, Suffuse GunSmoke и COD Equipment оставлены экспериментальными. Дополнительные генераторы мира и инфекции сверх основной ветки не подключены. В исходном манифесте проверены TreeChop, Sophisticated Backpacks и JER. Поезда входят в исходный Create.

## Проверка модов

Для готового экземпляра выполните из корня репозитория `python -m tests.validation.validate_mods --instance ПУТЬ --side client` или укажите `--side server`. На сервере также доступна `bash manage.sh validate`. Импортированный клиент проверяют после загрузки модов лаунчером.

Сборщик формирует `config/cfa/required-mods.json` из исходной инвентаризации, метаданных модов, закреплённых дополнений и двух служебных JAR. Для каждой стороны важны точный SHA-256 и количество экземпляров. Неверный файл, дубликат, исключённый либо отсутствующий JAR завершают проверку с ошибкой. Переименование файла с тем же содержимым допускается. Клиент также принимает закреплённый файл TBMG из `config/cfa/downloads/` после первой загрузки.

В Forge ту же проверку выполняет `cfa_validator` до входа в игру. Результат записывается в `logs/cfa-mod-validation.log`. Служебный `cfa_profile` объявляет обязательную зависимость от валидатора. При ошибке загрузчика до инициализации мода смотрите `logs/latest.log` и `crash-reports`. Состав меняют в исходниках проекта и пересобирают обе стороны.

## Сверка состава alpha с ТЗ

Этот раздел описывает исходную 0.1.0-alpha. Для 0.2.0-alpha Quarry и Flashlights включены, Simple Voice Chat, BHMenu и Fancy Hotbar исключены.

Сверены `message.txt`, исходный профиль The Fungal Infection `2.1.0` и `Create: Fungal Apocalypse 0.1.0-alpha`. Фактический состав определяется исходным манифестом и закреплёнными файлами. Разделы в таблицах относятся к ТЗ. [Исходные файлы](../pack/base-mods.tsv) · [Закреплённые версии](../pack/files.lock.json) · [Проверки запусков](TESTING.md#проверка-сборки)

### Что заменили и убрали из оригинала

| Исходный файл | Что в alpha | Причина |
|---|---|---|
| GeckoLib `4.7.4` | GeckoLib `4.8.4` | Fracture Point `3.0.0-PT2` требует GeckoLib `4.8` или новее. |
| GeckoLib Oculus Compat `1.0.1` | Мост удалён. Oculus `1.8.0` сохранён на клиенте | При первом объединении старый мост помешал запуску с GeckoLib `4.8.4`. После удаления выделенный сервер загрузил мир. Совместную работу анимаций и шейдеров ещё нужно проверить в игре. |
| Mindful Darkness `8.0.3` | Vulcan’s Darkness `1.1.0_2.0` | В § 15 указан Vulcan’s Darkness как единственный мод глобального затемнения. Серверное правило темноты применилось в тесте. |
| TaCZ `1.1.7-hotfix2` | TaCZ `1.1.8-hotfix2` | Выбрана связка с LRTactical `0.4.3`, которую автор BgyAg использовал для пака расходников `1.0.0`. Исходные интеграции TaCZ сохранены. Связка TaCZ `1.2.0` и LRTactical `0.4.4` в alpha не проверялась. |

Forge обновлён с `47.4.16` до `47.4.28`. Эта версия проверена на выделенном сервере и совпадает с минимальной версией Forge для выбранного файла Quarry. Сохранены Minecraft `1.20.1` и Create `6.0.8`. На обеих сторонах Spore обновлён до `2.2.0j`. Пак `cfa_compatibility` исправляет формат результата двух рецептов галогенной лампы. [Совместимость по группам](#совместимость)

### Что не вошло при подборе дополнений

| Мод или вариант | Решение и причина |
|---|---|
| **Create: Quarry `1.1.0`** (§ 6 и 7) | Обязательный мод остался выключен. reCAPTCHA помешала получить отчёт VirusTotal для закреплённого JAR, поэтому итог сканирования неизвестен. Sifting, Mechanical Extruder и Ore Excavation включены. Карьер для выемки прямоугольной области по ТЗ остаётся без замены. |
| **Vulcan’s Flashlights `3.1.1`** (§ 15) | Обязательный мод остался выключен по той же причине. В исходном составе сохранились Toni’s Immersive Lanterns и TaCZ X Guns Lights. Фонари и каски с батареями, зарядка и UV-режим из ТЗ без Vulcan’s Flashlights недоступны. Конфигурация для будущего подключения подготовлена. |
| **Sophisticated Storage `1.4.25.1488`** (§ 17) | Приоритетное дополнение отключено после ошибок конвертации сундуков Quark и достижений Chipped. Исходные Sophisticated Backpacks и Sophisticated Core сохранены. Сетевое хранение даёт AE2, ветка складов Sophisticated Storage отсутствует. |
| Farmer’s Delight `1.3.4` (§ 12 и 19) | Закреплена `1.2.11`. В тесте `1.3.4` расходилась с Every Compat по путям рецептов разделочной доски. Версия `1.2.11` использует ожидаемые пути. |
| Оригинальный Valkyrien Skies Tournament (§ 3 и 8) | По ТЗ выбран Tournament Reforged `1.0.3` для Valkyrien Skies `2.4.x`. С VS `2.4.11` и Clockwork `0.5.6` выделенный сервер загрузился. В этой связке Trackwork `1.2.3` и Eureka `1.6.3`. В ТЗ версии `1.2.4` и `1.6.4` предложены для проверки. Причины считать их несовместимыми по результатам сборки нет. |
| Embeddium (§ 15 и 23) | Сохранена исходная клиентская связка Xenon и Oculus. Embeddium оставлен вариантом для отдельной проверки при замене Xenon. Сравнительных замеров FPS и теста шейдеров пока нет. |
| Botarium `2.3.4` | Отдельная библиотека не потребовалась выбранной версии Create: New Age `1.2.0`. В её JAR встроена ESL `1.1.3`. |
| Отдельный Curios API (§ 11) | В исходном составе Curios Compat Layer for Accessories `7.4.0-beta.18` уже предоставляет `curios`. Fracture Point загружается с ним. Использование слотов и два предупреждения о ссылках на ID рюкзаков требуют проверки в игре. |
| Дополнительный файл JEP (§ 18) | JEP `3.0.1` уже в исходном клиенте. Запись об установке второго файла выключена. JEI, JER и JER Integration также сохранены из базы. JEI++ `1.0.9` и JEED `2.2.5` добавлены. |

Для Quarry и Flashlights в таблице VirusTotal указаны результаты проверки закреплённых SHA-256 от 2 декабря. JEI++ и Vulcan’s Darkness вошли в alpha после получения отчётов. [Сводка и ссылки VirusTotal](#virustotal) · [Освещение](GAMEPLAY.md#темнота-и-переносной-свет)

### Что исключено по ТЗ

| Моды | Причина по ТЗ |
|---|---|
| Sculk Horde, From Another World, The Flesh That Hates | Самостоятельные инфекции дублируют основную угрозу и добавляют нагрузку. В alpha используется Spore с Infestation Expansion. |
| Create: Steam ’n’ Rails | Дополнительная железнодорожная ветка не требуется. Стандартные поезда Create сохранены. |
| Create: Bells & Whistles, Computing Ages, Numismatics | Дополнительные декорации, вычислительные машины и денежная система вне выбранного объёма. |
| Create: Interactive, оригинальный Create Aeronautics | ТЗ исключает их из выбранного профиля транспорта Forge `1.20.1`. Для подвижных конструкций выбраны Valkyrien Skies, Clockwork, Trackwork и Eureka. |
| FTB Ultimine | Слишком сильно ускоряет раннюю добычу. В alpha добавлен Simple Hammers в рамках предусмотренной ТЗ прогрессии. |
| Mystical Agriculture, Productive Bees, ProjectE | Не подходят к выбранной прогрессии. Mystical Agriculture снижает ценность исследования и добычи, Productive Bees не вписывается в концепцию, EMC в ProjectE упрощает получение ресурсов. |
| SecurityCraft, Modular Force Field System | Первый ориентирован на защиту от игроков, второй обесценивает обычную оборону от заражения. |
| CC: Tweaked, Advanced Peripherals, Ad Astra | Отдельные ветки программирования и космоса не нужны. Advanced Peripherals зависит от CC: Tweaked. |
| Daffa’s Arsenal | Исключён по решению игроков в ТЗ. В оригинальных архивах и в alpha его нет. Другой пак на его место не добавлялся. |
| Hardcore True Darkness, Truly Dark, Pitch Dark Hardcore, Fullbright, OptiFine | Выбран один мод глобальной темноты. Hardcore True Darkness оставлен в ТЗ как резерв, Fullbright убирает целевую темноту, OptiFine исключён требованиями графического профиля. |

### Что оставлено для отдельных проверок

| Кандидат | Почему отложен |
|---|---|
| Phayriosis | Требуются проверка поздней угрозы и ограничения спавна, заражения блоков и скорости распространения. |
| Create Deco | Декор отложен до оценки практического применения и нагрузки. |
| Create: Interiors | Нужен игровой прогон сидений и кабин на подвижных конструкциях. |
| Suffuse GunSmoke | Нужна проверка дублирования содержимого TaCZ и места пака в прогрессии. Для закреплённого файла сохранён результат VirusTotal `0/64`. |
| COD Equipment | Нужна отдельная проверка зависимостей, синхронизации и игрового баланса. Для закреплённого файла сохранён результат VirusTotal `0/57`. |
| Spore Infnexus, Spore & Stem, Spore: SRP! | Дополнительные расширения из § 5. В alpha проверена загрузка основного набора Spore и Infestation Expansion. Отдельных результатов по этим кандидатам нет. |
| Create: Power Grid, Enchantment Industry, Slice & Dice, Central Kitchen, Dreams & Desires, Extended Cogwheels, The Factory Must Grow, Stuff & Additions, Estrogen | Дополнительные кандидаты из § 6 оставлены вне alpha. Отдельных результатов проверки с Create `6.0.8` и выбранным транспортом нет. Create: Copycats+ уже есть в исходном составе. |
| Mekanism Additions, ExtendedAE, AdvancedAE, Industrial Foregoing, Thermal Series | Дополнительные кандидаты из § 17. Для проверенного профиля выбраны Mekanism с Generators и Tools, AE2 с MEGA Cells и PneumaticCraft. Отдельных результатов по этим кандидатам нет. |
| Just Enough Breeding, JEI Integration, JEI Enchantment Info, Just Enough Archaeology, Just Enough Beacons | Дополнительные расширения из § 18. В alpha включён основной набор JEI и перечисленных выше обязательных расширений. |
| The Lost Cities, Terralith, AmbientSounds, Cold Sweat, First Aid, AppleSkin | Кандидаты из § 19 остались вне alpha. Использованы исходные Regions Unexplored, структуры YUNG, Sound Physics Remastered, EnhancedVisuals, Corpse, Supplementaries и Quark. Добавлены Lootr и Farmer’s Delight. |
| FTB Essentials, Xaero’s Minimap, Xaero’s World Map, отдельный мод резервного копирования | Дополнительные инструменты из § 22 не добавлены. Для резервного копирования есть серверный скрипт. В 0.2.0-alpha менеджер запускает почасовой планировщик в tmux. |
| Alternate Current, FastSuite, AI Improvements, Dynamic FPS | Дополнительные кандидаты из § 23 остались вне alpha. Сравнение производительности с ними не проводилось. |

Пяти одновременных подключений на Arch Linux удалось достичь. При одновременном рассредоточении игроков TPS временно снизился до `9,2` и восстановился до `19,8`. Для приёмки по ТЗ ещё нужны проверка на 10 игроках, игровые тесты транспорта, снаряжения и света, длительное наблюдение заражения и проверка его взаимодействия с приватом. [Методика и результаты](TESTING.md#проверка-сборки)

## VirusTotal

Проверка 1 декабря 2026 г. по SHA-256 официальных JAR и ZIP. Порог отбора — менее 10 000 скачиваний на проекте или на закреплённом файле по доступному счётчику. Разные площадки считают скачивания отдельно. Результат с нулём срабатываний относится только к указанному хешу и дате анализа.

| Файл | Результат | Дата анализа |
|---|---|---|
| Spore: Infestation Expansion `1.0.6` | [0/66](https://www.virustotal.com/gui/file/2112556de2edec0f2e2af8284c38bdd91484177eb040a1d8ceea83907138e47d/detection) | 21.04.2026 |
| BgyAg’s Consumables `1.0.0` | [0/63](https://www.virustotal.com/gui/file/5924d11ad408a7b7fd72b8b005a23aa74a2014b7ca1ccf5b4463420ead27f5d8/detection) | 26.11.2026 |
| Tournament Reforged `1.0.3` | [0/51](https://www.virustotal.com/gui/file/17360398b7a39c4a4b1cb708a7a5484cc46cb2b063d76353a2b397660a74ad69/detection) | 10.09.2026 |
| COD Equipment `1.2.0` | [0/57](https://www.virustotal.com/gui/file/b76f976cfeac7c2033a48c9209db05fd351a5bbbd2d0989ec3783b8d547b9471/detection) | 23.11.2026 |
| Suffuse GunSmoke `1.0.8-hotfix` | [0/64](https://www.virustotal.com/gui/file/16d5ac1f5feaa1ee266463c3834e3b2cb598c3a674250b77c9e41e9d42a317c3/detection) | 16.09.2026 |
| Vulcan’s Darkness `1.1.0_2.0` | [0/64](https://www.virustotal.com/gui/file/a31dff954dfbc4f3bd8e3fc2191e756af60a1b1223f0ea3876c557df0b9c4a1a/detection) | Новый анализ 01.12.2026 |
| JEI++ `1.0.9` | [Срабатываний нет](https://www.virustotal.com/gui/file/edb35c7ac69aec2bb10ea89706e51f5bfde58ed1b98c7ca4b6a26a330298c830/detection) | Новый анализ 01.12.2026 |
| WrapperLib `1.1.5` из базы | [0/61](https://www.virustotal.com/gui/file/81a03161e13942b255bf54e06b12b0f6f8d06f411f366aa8a8277171e9abbce8/detection) | 05.04.2024 |
| Cupboard `3.5` из базы | [0/62](https://www.virustotal.com/gui/file/68ac8d4df915d7610eca62edc7ad33e9fe6e938701766739a34f71abfc9bd20d/detection) | 12.04.2026 |
| Create: Quarry `1.1.0` | [0 из 64, 02.12.2026](https://www.virustotal.com/gui/file/1451ca8da4dcd993ee0b51991cfded62183fba467e08917c81cfab8b8414122f/detection) | Включён в 0.2.0-alpha |
| Vulcan’s Flashlights `3.1.1` | [0 из 64, 02.12.2026](https://www.virustotal.com/gui/file/94d7d778a2139b5ada6c22989e01fe66cb03c1c07596f6453c6acc8406fbdfd5/detection) | Включён в 0.2.0-alpha |
| Crawl on Demand `1.0.1` из базы | [Результат недоступен. reCAPTCHA](https://www.virustotal.com/gui/file/d5992a192fdcebf9000e4ab523f26558aebd90182a4267b788a5b20f70700ef3/detection) | Счётчик точного файла также недоступен |
| Create: Diesel Generators `1.3.9` из базы | [Результат недоступен. reCAPTCHA](https://www.virustotal.com/gui/file/7794afb4559ad958c0b159907ca14e5ff681edd88423d2489c7ba53e904c7783/detection) | Требуется повторная проверка |
| Alm’s Ammo Crafting Additions `1.0.0` из базы | [Результат недоступен. reCAPTCHA](https://www.virustotal.com/gui/file/31b4014d97df29626449b7e6ac6fd9c6d5e56e0cf83fe5382b61261b323e0a2f/detection) | Требуется повторная проверка |

Сохранённые отчёты и параметры загрузки отмечены в [файле закреплённых версий](../pack/files.lock.json). Сборщик проверяет SHA-256 даже для файлов, которые уже находятся в локальном кеше. Изменённый локально ZIP BgyAg получает свой SHA-256. Приведённый отчёт относится к скачанному оригиналу. [Документация VirusTotal](https://docs.virustotal.com/reference/file-info)
