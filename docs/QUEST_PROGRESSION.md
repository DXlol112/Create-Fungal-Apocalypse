# Книга заданий

В книге CFA 285 квестов в 22 главах. Восемь глав составляют основную кампанию, семь посвящены отдельным модам и направлениям, ещё семь входят в группу «Полевые операции». Командный прогресс ведёт FTB Quests. Предметные задания проверяют инвентарь, а заметки закрываются галочкой. В полевых операциях есть проверка посещения Края и отдельное задание на победу над заражённым человеком Spore.

## Основная кампания

| Глава | Условие открытия | Основные внутри главы | Доп. практические | Заметки | Итог | Всего |
|---|---|---:|---:|---:|---|---:|
| Начало заражения | С начала игры | 9 | 7 | 2 | Итог. Начало заражения | 19 |
| Механическая эпоха | Начало заражения | 13 | 7 | 2 | Итог. Механическая эпоха | 23 |
| Автоматическая добыча | Механическая эпоха | 9 | 7 | 2 | Итог. Автоматическая добыча | 19 |
| Промышленная революция | Автоматическая добыча | 11 | 6 | 2 | Итог. Промышленная революция | 20 |
| Высокие технологии | Промышленная революция | 10 | 7 | 2 | Итог. Высокие технологии | 20 |
| Атомная эпоха | Высокие технологии | 9 | 7 | 2 | Итог. Атомная эпоха | 19 |
| Война с инфекцией | Атомная эпоха | 9 | 6 | 2 | Итог. Война с инфекцией | 18 |
| Последняя надежда | Война с инфекцией | 7 | 6 | 2 | Итог. Последняя надежда | 16 |

## Побочные направления

| Глава | Условие открытия | Основные внутри главы | Доп. практические | Заметки | Итог | Всего |
|---|---|---:|---:|---:|---|---:|
| Военная промышленность | Промышленная революция | 5 | 7 | 2 | — | 14 |
| Исследование бункеров | Начало заражения | 10 | 6 | 2 | — | 18 |
| Медицина и снабжение | Начало заражения | 6 | 6 | 2 | — | 14 |
| Наземная техника | Механическая эпоха | 5 | 6 | 2 | — | 13 |
| Освоение воздуха и моря | Механическая эпоха | 5 | 6 | 2 | — | 13 |
| Свет во тьме | Начало заражения | 6 | 6 | 2 | — | 14 |
| Тактическое снаряжение | Промышленная революция | 5 | 6 | 2 | — | 13 |

## Полевые операции

Главы открываются после итогов указанных этапов кампании. Все 32 задания в группе добровольные и проходят без наград. Предметные цели проверяют готовность комплекта. Подсказки предлагают испытать его в мире.

| Глава | Условие открытия | Практика | Заданий |
|---|---|---|---:|
| Периметр и проходы | Начало заражения | Контролируемый проход, сигнализация и обход укреплений | 4 |
| Бункерный перевалочный пункт | Начало заражения | Маркировка обратного пути, приём находок и запас припасов | 4 |
| Учения по эвакуации | Начало заражения | Запасное укрытие, вода и путь по реке | 4 |
| Сигналы мастерской | Механическая эпоха | Передача сигнала, контроль запаса и остановка станка | 5 |
| Снабжение экспедиции в Край | Автоматическая добыча | Подготовка точки прибытия, перевозка припасов и выращивание хоруса | 5 |
| Энергия для форпостов | Промышленная революция | Генератор, низковольтный буфер и замеры под нагрузкой | 5 |
| Разведка заражённой зоны | Промышленная революция | Наблюдение, подготовка защитного комплекта и передача сведений о встрече | 5 |

## Правила редактирования и миграции

Практическое задание должно распознавать действующий предмет, вариант NBT, структуру или игровое событие. В каждой основной главе итог проверяет все её основные задачи. Следующая глава зависит от итога предыдущей. Боковые ветви и заметки можно пропускать. Квесты открывают этапы книги. Рецепты действуют по правилам модов и KubeJS. Награды за ранние этапы дают немного опыта. Материалы, которые обходят следующий технологический этап, в награды не включают.

FTB читает ID как знаковое 64-битное число. Для нового объекта используйте уникальные 16 шестнадцатеричных цифр с первой цифрой от 0 до 7. Сохраняйте ID при редактуре текста, если игровая цель, условия и награда сохраняются. Старые CFAD-номера сопоставлены с закреплёнными 4FAD-номерами. Инструмент переноса сверяет задачи одноимённых квестов CFA из исходного профиля и может сопоставлять фактические номера, которые выдал сам FTB. Для этого нужны мир и исходная папка `config/ftbquests`. [Таблица замены](../pack/quest-id-migration.json)

В полевых операциях получение бамбуковых шипов и вход в Край сохраняют прежние ID квестов и задач. Ещё шесть пар квестов и задач сопоставлены с уже существующими целями CFA.

| Цель | Старый ID квеста | ID квеста CFA |
|---|---|---|
| Посетить бункер | `0BE9E80C4CADD6B1` | `4FAD010000000066` |
| Получить компаунд | `55276A1A00D635A4` | `3C5794C9B50DC4B3` |
| Получить пластину компаунда | `70AABE03ABB9CE85` | `3C3FDAEE6CD5FB7D` |
| Получить операционный стол | `6E6D81EB52A341C7` | `3CA5042AABFB09D3` |
| Получить криогенный дозатор | `5361668EBADED471` | `3CE48D3D61E7B4A6` |
| Получить сканер | `6FBCCFE0B6BFE6B9` | `3CB510745ACB70BF` |

Используйте `python -m tools.instance.update_instance` с подготовленным профилем и отдельным выходным каталогом. При совпадении записей он берёт максимальный прогресс задачи, сохраняет отметки выполнения и получения награды. У CFA за посещение бункера есть 20 XP. Если игрок уже получил их в CFA, награда останется полученной. В удалённой главе это посещение было без награды, поэтому при переносе только оттуда опыт CFA можно забрать один раз. У остальных пяти сопоставленных заданий наград нет. Награды и отметки от удалённых целей без эквивалента остаются данными старых ID и не открывают новые задания. [Обновление клиента](BUILD.md#обновление-клиента) · [Обновление сервера](BUILD.md#обновление-сервера)

## Русский и английский языки

Квестовые тексты хранятся в `overrides/kubejs/assets/cfa/lang/{ru_ru,en_us}.json`. Поле задачи может брать отображаемое имя непосредственно у зарегистрированного предмета. Переводы интерфейсов FTB, оборудования Vulcan и карьера находятся в пространстве имён соответствующего мода. Страницы полевого руководства лежат в `cfa/patchouli_books/field_manual`.

Для проверки окончательного клиента из корня репозитория выполните `python -m tests.validation.check_localization --instance ПУТЬ`. Сборщик проверяет симметрию ключей CFA, непустой текст, подстановки, ссылки из квестов, структуру страниц и пары переводов в доступных JAR FTB, Quarry и Flashlights. В клиентском CurseForge ZIP часть JAR ещё отсутствует. Повторите проверку на полностью установленном клиенте. Визуальный перенос длинных строк зависит от масштаба GUI.

## Проверка квестов

В собранном экземпляре запустите `python -m tests.validation.validate_quests --instance .`. На сервере доступна `bash manage.sh validate-quests`. Проверяются SNBT итоговых глав, уникальность ID заданий, задач и наград, наличие предметов и целей убийства, ссылки, ацикличность, группы, порядок и обязательный маршрут до финала. Итоговый квест каждой основной главы должен требовать все её основные задачи. Валидатор пытается пройти граф при исключённых побочных и информационных заданиях.

Снимок Forge хранится в `pack/quest-registry.json.gz`. После полной загрузки тестового мира выполните операторскую команду `/cfa_registry`. Она записывает предметы, сущности и результаты действующих рецептов в `local/cfa-quest-registry.json`. Автоматического экспорта нет. Менеджер проверяет книгу по снимку из сборки, а QuestGuard сверяет её с запущенным миром. Сверьте успешную загрузку сервера и рецептов в журнале. Из корня репозитория запустите `python -m tools.validation.registry_snapshot --instance ТЕСТОВЫЙ_СЕРВЕР`. Сборка проверяет отпечаток серверных игровых JAR, скриптов, данных KubeJS, Paxi и пакетов TaCZ. В отпечаток не входят два служебных мода интерфейса и проверки.

В ZIP хранится отчёт `config/cfa/quest-validation.json`. Служебный мод сверяет загруженные FTB главы, ID квестов, предметные задачи и награды, зарегистрированные структуры, измерения, сущности и выходы рецептов. Результат записывается в `logs/cfa-quest-validation.log`. Для предметов, которые нельзя подтвердить по выходам рецептов, валидатор предлагает проверить добычу, лут или динамические рецепты. Подбор добычи, поведение машин, расход NBT-предметов и общие награды команды проверяют в игре.

## Связи внутри глав

Таблицы строятся из глав FTB Quests и русской локализации. Обновите их командой `python -m tools.validation.quest_docs`. Для проверки используйте `--check`.

### Начало заражения

Поставьте верстак, добудьте первые материалы и постройте собственное убежище. В JEI посмотрите, как изготовить факелы и бинты.

<!-- quest-table:cfa_start -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4FAD010000000001` | Начало заражения |  |
| `3CCE362410006875` | minecraft:stone_pickaxe | `4FAD010000000001` |
| `3C099721DA4C0DFE` | minecraft:furnace | `3CCE362410006875` |
| `3C49AAB9566AACE1` | minecraft:torch | `3C099721DA4C0DFE` |
| `3CEF8BCCFAF50972` | minecraft:white_bed | `3C49AAB9566AACE1` |
| `3C92D2EA20F40421` | minecraft:iron_ingot | `3CEF8BCCFAF50972` |
| `3C192106947F5536` | minecraft:shield | `3C92D2EA20F40421` |
| `3CF1C85FAEF03117` | minecraft:bucket | `3C192106947F5536` |
| `3CC25C27BFA136E4` | minecraft:bread | `3CF1C85FAEF03117` |
| `3CAE8575034C926A` | minecraft:charcoal | `4FAD010000000001` |
| `3C0AE563A7B11DBE` | minecraft:ladder | `4FAD010000000001` |
| `3C40914589DFD1A3` | minecraft:barrel | `4FAD010000000001` |
| `3C819EA2C04D6842` | minecraft:campfire | `4FAD010000000001` |
| `3C401ED8E0B54848` | minecraft:shears | `4FAD010000000001` |
| `3C34474E3BC6A5EC` | minecraft:smoker | `4FAD010000000001` |
| `3C069F4A169D6001` | minecraft:copper_ingot | `4FAD010000000001` |
| `3C2C57D4CE9A85BA` | План отряда |  |
| `3CBC6D9159838C39` | Итог. Начало заражения | `4FAD010000000001`, `3CCE362410006875`, `3C099721DA4C0DFE`, `3C49AAB9566AACE1`, `3CEF8BCCFAF50972`, `3C92D2EA20F40421`, `3C192106947F5536`, `3CF1C85FAEF03117`, `3CC25C27BFA136E4` |
| `3C5E976B2D3482D5` | Первая ночь |  |

### Механическая эпоха

Сделайте железный молот, затем соберите привод и подключите механический бур. Проверьте запас мощности линии.

<!-- quest-table:cfa_mechanical -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C5CDD3CDAE494F5` | create:andesite_alloy | `3CBC6D9159838C39` |
| `3C8F3A190AD6C9E5` | create:shaft | `3C5CDD3CDAE494F5` |
| `3C82AD8B83E52D6D` | create:water_wheel | `3C8F3A190AD6C9E5` |
| `3CB157866A285727` | create:cogwheel | `3C82AD8B83E52D6D` |
| `3C716CF91EBBECE6` | create:large_cogwheel | `3CB157866A285727` |
| `3C7C2111F5B16840` | create:andesite_casing | `3C716CF91EBBECE6` |
| `3CB6E7917E48C965` | create:mechanical_press | `3C7C2111F5B16840` |
| `3C29024DBF13CF36` | create:iron_sheet | `3CB6E7917E48C965` |
| `3C15E70FD70C2608` | create:mechanical_mixer | `3C29024DBF13CF36` |
| `3C0E5EC9B8DC88F6` | create:brass_ingot | `3C15E70FD70C2608` |
| `3CD26A65A085A4DB` | create:depot | `3C0E5EC9B8DC88F6` |
| `3C6C1E8EFA3EE216` | create:basin | `3CD26A65A085A4DB` |
| `4FAD010000000002` | Механическая эпоха | `3C6C1E8EFA3EE216` |
| `3CF29B9EF53A33A1` | create:wrench | `3C5CDD3CDAE494F5` |
| `3C2E820467F70FC2` | create:gearbox | `3C5CDD3CDAE494F5` |
| `3CB94469B5A2C6DF` | create:clutch | `3C5CDD3CDAE494F5` |
| `3C12B06D45F3C268` | create:speedometer | `3C5CDD3CDAE494F5` |
| `3CF152E3D8FCFAA4` | create:stressometer | `3C5CDD3CDAE494F5` |
| `3C4CEEB29855070A` | create:encased_fan | `3C5CDD3CDAE494F5` |
| `3CB2CF3E660C8BDE` | create:mechanical_pump | `3C5CDD3CDAE494F5` |
| `3C4136CF4A11815D` | План отряда | `3CBC6D9159838C39` |
| `3C2D738311953D13` | Итог. Механическая эпоха | `3C5CDD3CDAE494F5`, `3C8F3A190AD6C9E5`, `3C82AD8B83E52D6D`, `3CB157866A285727`, `3C716CF91EBBECE6`, `3C7C2111F5B16840`, `3CB6E7917E48C965`, `3C29024DBF13CF36`, `3C15E70FD70C2608`, `3C0E5EC9B8DC88F6`, `3CD26A65A085A4DB`, `3C6C1E8EFA3EE216`, `4FAD010000000002` |
| `3C530DE59C14C69D` | Почему остановился вал | `3CBC6D9159838C39` |

### Автоматическая добыча

Просеивайте гравий, производите строительные блоки экструдером и найдите жилу пробным буром. Карьер используйте для конкретной территории.

<!-- quest-table:cfa_mining -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3CDBB72E5C7F6637` | createsifter:string_mesh | `3C2D738311953D13` |
| `3C63BEAA3B0A3B2A` | createsifter:sifter | `3CDBB72E5C7F6637` |
| `3C8B1D637F04E8AD` | createsifter:brass_mesh | `3C63BEAA3B0A3B2A` |
| `3C99F53C8C36A709` | create_mechanical_extruder:mechanical_extruder | `3C8B1D637F04E8AD` |
| `3C6FC7F2F43CC2C2` | createoreexcavation:sample_drill | `3C99F53C8C36A709` |
| `3C0E3AD4F7522127` | createoreexcavation:drill | `3C6FC7F2F43CC2C2` |
| `3C0715BA343BEAE1` | create_quarry:quarry_stake | `3C0E3AD4F7522127` |
| `3CA5509BEF45507F` | create_quarry:quarry | `3C0715BA343BEAE1` |
| `4FAD010000000003` | Автоматическая добыча | `3CA5509BEF45507F` |
| `3C3424EB37D35081` | createsifter:advanced_brass_mesh | `3CDBB72E5C7F6637` |
| `3C2D7382A37E09CE` | create:chute | `3CDBB72E5C7F6637` |
| `3CF660BC23A3FE43` | create:brass_funnel | `3CDBB72E5C7F6637` |
| `3CF76E776879C2D6` | create:item_vault | `3CDBB72E5C7F6637` |
| `3CCA65E83B25E164` | createoreexcavation:diamond_drill | `3CDBB72E5C7F6637` |
| `3CC2968DB6F0BA93` | create:portable_storage_interface | `3CDBB72E5C7F6637` |
| `3CBDCB92ED2C5CDC` | create:mechanical_drill | `3CDBB72E5C7F6637` |
| `3C45DCF62AA3CEC1` | План отряда | `3C2D738311953D13` |
| `3C3DDACDAA0A77CD` | Итог. Автоматическая добыча | `3CDBB72E5C7F6637`, `3C63BEAA3B0A3B2A`, `3C8B1D637F04E8AD`, `3C99F53C8C36A709`, `3C6FC7F2F43CC2C2`, `3C0E3AD4F7522127`, `3C0715BA343BEAE1`, `3CA5509BEF45507F`, `4FAD010000000003` |
| `3C1FB5A8D290674E` | Как выбрать способ добычи | `3C2D738311953D13` |

### Промышленная революция

Освойте сталь, проводку и многоблочные машины. Сведите добычу, сортировку и переработку в общую линию.

<!-- quest-table:cfa_industry -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C35ED6E80311F5A` | immersiveengineering:hammer | `3C3DDACDAA0A77CD` |
| `3C5370A0579ACE17` | immersiveengineering:cokebrick | `3C35ED6E80311F5A` |
| `3CAD9D23465A6B48` | immersiveengineering:coal_coke | `3C5370A0579ACE17` |
| `3C8FF860D0440ACD` | immersiveengineering:blastbrick | `3CAD9D23465A6B48` |
| `3CABCD5F612F002B` | immersiveengineering:ingot_steel | `3C8FF860D0440ACD` |
| `3C7ADBCA66082A64` | immersiveengineering:wirecoil_copper | `3CABCD5F612F002B` |
| `3CDFEA062B0BF153` | immersiveengineering:capacitor_lv | `3C7ADBCA66082A64` |
| `3CA539E83B8714B3` | immersiveengineering:light_engineering | `3CDFEA062B0BF153` |
| `3CB7BE68FAE045A5` | immersiveengineering:connector_lv | `3CA539E83B8714B3` |
| `3CD669200D5A582A` | immersiveengineering:treated_wood_horizontal | `3CB7BE68FAE045A5` |
| `4FAD010000000004` | Промышленная революция | `3CD669200D5A582A` |
| `3CDCD41ACD304C35` | immersiveengineering:conveyor_basic | `3C35ED6E80311F5A` |
| `3CB478B4954B20BD` | immersiveengineering:wirecutter | `3C35ED6E80311F5A` |
| `3C40C0ED29DEB435` | immersiveengineering:component_electronic | `3C35ED6E80311F5A` |
| `3C600B8A105F6162` | immersiveengineering:radiator | `3C35ED6E80311F5A` |
| `3C309C88D5FE60D6` | immersiveengineering:capacitor_mv | `3C35ED6E80311F5A` |
| `3C9DE38C3703CA42` | immersiveengineering:wirecoil_electrum | `3C35ED6E80311F5A` |
| `3CC9B2BFCC6B9827` | План отряда | `3C3DDACDAA0A77CD` |
| `3CDEB5CBF2C9270C` | Итог. Промышленная революция | `3C35ED6E80311F5A`, `3C5370A0579ACE17`, `3CAD9D23465A6B48`, `3C8FF860D0440ACD`, `3CABCD5F612F002B`, `3C7ADBCA66082A64`, `3CDFEA062B0BF153`, `3CA539E83B8714B3`, `3CB7BE68FAE045A5`, `3CD669200D5A582A`, `4FAD010000000004` |
| `3CDC7CC7CEDC130E` | Остановка многоблока | `3C3DDACDAA0A77CD` |

### Высокие технологии

Подведите стабильное питание к Digital Miner, подключите фильтры и перенесите склад в сеть AE2.

<!-- quest-table:cfa_digital -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3CA82487B2CEEDCE` | ae2:certus_quartz_crystal | `3CDEB5CBF2C9270C` |
| `3CF5A8BA1E77156F` | ae2:fluix_crystal | `3CA82487B2CEEDCE` |
| `3C471C74352172EF` | ae2:inscriber | `3CF5A8BA1E77156F` |
| `3CEB3F1341818C12` | ae2:logic_processor | `3C471C74352172EF` |
| `3CE1F179E0D179C1` | ae2:energy_acceptor | `3CEB3F1341818C12` |
| `3CD6A302CBF73353` | ae2:drive | `3CE1F179E0D179C1` |
| `3C0C76F9B144E794` | ae2:terminal | `3CD6A302CBF73353` |
| `3CD6DC9A9773A30C` | ae2:engineering_processor | `3C0C76F9B144E794` |
| `3CD85BAB122EEA33` | ae2:storage_bus | `3CD6DC9A9773A30C` |
| `4FAD01000000000B` | Высокие технологии | `3CD85BAB122EEA33` |
| `3C4EB1D79FBD4D44` | ae2:crafting_terminal | `3CA82487B2CEEDCE` |
| `3C20F8EC985B6833` | ae2:energy_cell | `3CA82487B2CEEDCE` |
| `3C3A7D5DD411EF1E` | ae2:import_bus | `3CA82487B2CEEDCE` |
| `3CF67B856DD6E257` | ae2:export_bus | `3CA82487B2CEEDCE` |
| `3C3E61100371F8C9` | ae2:pattern_provider | `3CA82487B2CEEDCE` |
| `3C455A4C32DDE519` | ae2:level_emitter | `3CA82487B2CEEDCE` |
| `3C2AD43CE5660DBB` | ae2:calculation_processor | `3CA82487B2CEEDCE` |
| `3CD582DE2438C06C` | План отряда | `3CDEB5CBF2C9270C` |
| `3CF4ECBD19AC9F9E` | Итог. Высокие технологии | `3CA82487B2CEEDCE`, `3CF5A8BA1E77156F`, `3C471C74352172EF`, `3CEB3F1341818C12`, `3CE1F179E0D179C1`, `3CD6A302CBF73353`, `3C0C76F9B144E794`, `3CD6DC9A9773A30C`, `3CD85BAB122EEA33`, `4FAD01000000000B` |
| `3CB715E000D2A531` | В хранилище есть место, но предмет не входит | `3CDEB5CBF2C9270C` |

### Атомная эпоха

Организуйте снабжение реактора и резервный источник энергии. Проверьте безопасную остановку при обесточивании базы.

<!-- quest-table:cfa_atomic -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C9C1AC6197D0DFB` | mekanism:steel_casing | `3CF4ECBD19AC9F9E` |
| `3C1C34D552ED5472` | mekanism:electrolytic_separator | `3C9C1AC6197D0DFB` |
| `3C3A05E9CFE23980` | mekanism:basic_chemical_tank | `3C1C34D552ED5472` |
| `3C09209A7E9AC1C9` | mekanism:electric_pump | `3C3A05E9CFE23980` |
| `3CBA21F601527DCC` | mekanism:upgrade_filter | `3C09209A7E9AC1C9` |
| `3C69B317E09448E9` | mekanism:solar_neutron_activator | `3CBA21F601527DCC` |
| `3CAFCECDEE8F1007` | mekanismgenerators:fusion_reactor_frame | `3C69B317E09448E9` |
| `3CE7F150EE978BD6` | mekanismgenerators:fusion_reactor_port | `3CAFCECDEE8F1007` |
| `4FAD01000000000C` | Атомная эпоха | `3CE7F150EE978BD6` |
| `3C8749BE522B9DB0` | mekanismgenerators:reactor_glass | `3C9C1AC6197D0DFB` |
| `3CB8D2D8357D7255` | mekanismgenerators:hohlraum | `3C9C1AC6197D0DFB` |
| `3C7CF286244429B6` | mekanism:ultimate_energy_cube | `3C9C1AC6197D0DFB` |
| `3C9637C22605AC43` | mekanismgenerators:wind_generator | `3C9C1AC6197D0DFB` |
| `3C0E2874B84BC563` | mekanismgenerators:turbine_valve | `3C9C1AC6197D0DFB` |
| `3C65D0D2AF74051C` | mekanismgenerators:laser_focus_matrix | `3C9C1AC6197D0DFB` |
| `3CE69A251DBC94DD` | mekanismgenerators:solar_generator | `3C9C1AC6197D0DFB` |
| `3C3B8C246A3EA222` | План отряда | `3CF4ECBD19AC9F9E` |
| `3C77A62D30908730` | Итог. Атомная эпоха | `3C9C1AC6197D0DFB`, `3C1C34D552ED5472`, `3C3A05E9CFE23980`, `3C09209A7E9AC1C9`, `3CBA21F601527DCC`, `3C69B317E09448E9`, `3CAFCECDEE8F1007`, `3CE7F150EE978BD6`, `4FAD01000000000C` |
| `3C1B44B78DC2A039` | Питание после отключения сети | `3CF4ECBD19AC9F9E` |

### Война с инфекцией

Проведите командную экспедицию к очагу заражения. Отметьте маршрут, соберите наблюдения и вернитесь к базе.

<!-- quest-table:cfa_infection -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3CF5F8E942223A11` | minecraft:compass | `3C77A62D30908730` |
| `3C73ED7569DF0FA0` | minecraft:spyglass | `3CF5F8E942223A11` |
| `3CE2EFAC7E9FAFDC` | minecraft:glass_bottle | `3C73ED7569DF0FA0` |
| `3CDF10DD0FAED39C` | minecraft:amethyst_shard | `3CE2EFAC7E9FAFDC` |
| `3C5794C9B50DC4B3` | spore:compound | `3CDF10DD0FAED39C` |
| `3C3FDAEE6CD5FB7D` | spore:compound_plate | `3C5794C9B50DC4B3` |
| `3CB510745ACB70BF` | spore:scanner | `3C3FDAEE6CD5FB7D` |
| `3CE48D3D61E7B4A6` | spore:cdu | `3CB510745ACB70BF` |
| `4FAD01000000000D` | Война с инфекцией | `3CE48D3D61E7B4A6` |
| `3CABDD98B5960DC6` | minecraft:ice | `3CF5F8E942223A11` |
| `3C15A8EF39BE6520` | minecraft:ender_chest | `3CF5F8E942223A11` |
| `3CF3F6EF88AB47AA` | minecraft:dragon_breath | `3CF5F8E942223A11` |
| `3CA5042AABFB09D3` | spore:surgery_table | `3CF5F8E942223A11` |
| `3C6510B5FC1BAC58` | spore:biomass | `3CF5F8E942223A11` |
| `3C7860E997F6A762` | minecraft:snow_block | `3CF5F8E942223A11` |
| `3CD0C3F366B4CF23` | План отряда | `3C77A62D30908730` |
| `3C7AF4C7C8F15DB4` | Итог. Война с инфекцией | `3CF5F8E942223A11`, `3C73ED7569DF0FA0`, `3CE2EFAC7E9FAFDC`, `3CDF10DD0FAED39C`, `3C5794C9B50DC4B3`, `3C3FDAEE6CD5FB7D`, `3CB510745ACB70BF`, `3CE48D3D61E7B4A6`, `4FAD01000000000D` |
| `3CF32180935C05D7` | Полевой журнал | `3C77A62D30908730` |

### Последняя надежда

Подтвердите, что команда может обслуживать электросеть, произвести еду, медикаменты и запчасти, пополнить склад и восстановить резервную копию.

<!-- quest-table:cfa_final -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3CEB54816ED2AB6B` | create:precision_mechanism | `3C7AF4C7C8F15DB4` |
| `3C688CDF8CE65726` | ae2:controller | `3CEB54816ED2AB6B` |
| `3C67B7FEF02A3C38` | minecraft:golden_carrot | `3C688CDF8CE65726` |
| `3CABDAAFEC1B75B1` | minecraft:shulker_box | `3C67B7FEF02A3C38` |
| `3C61178D8C5CA6DF` | mekanism:advanced_energy_cube | `3CABDAAFEC1B75B1` |
| `3C7B81D173381B2E` | minecraft:beacon | `3C61178D8C5CA6DF` |
| `4FAD01000000000E` | Последняя надежда | `3C7B81D173381B2E` |
| `3CA9241EC8C2E989` | minecraft:recovery_compass | `3CEB54816ED2AB6B` |
| `3C5FA01E4F51A4FC` | minecraft:ender_chest | `3CEB54816ED2AB6B` |
| `3C149A5267AA8584` | minecraft:name_tag | `3CEB54816ED2AB6B` |
| `3CD82436FBBD82F6` | minecraft:map | `3CEB54816ED2AB6B` |
| `3C09AF2D668293B3` | create:stockpile_switch | `3CEB54816ED2AB6B` |
| `3C31A9844BF48DD3` | ae2:wireless_terminal | `3CEB54816ED2AB6B` |
| `3C5D96202319D2B6` | План отряда | `3C7AF4C7C8F15DB4` |
| `3CC5B830EFF1D621` | Итог. Последняя надежда | `3CEB54816ED2AB6B`, `3C688CDF8CE65726`, `3C67B7FEF02A3C38`, `3CABDAAFEC1B75B1`, `3C61178D8C5CA6DF`, `3C7B81D173381B2E`, `4FAD01000000000E` |
| `3CC726C74D268152` | Передача дежурства | `3C7AF4C7C8F15DB4` |

### Военная промышленность

Выделите цех игровых боеприпасов и подготовьте место для испытания орудий за пределами базы.

<!-- quest-table:cfa_defense -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C4A2A7E1ACFFA9C` | create:mechanical_press | `3CDEB5CBF2C9270C` |
| `3C01F0736DF6B0D7` | createbigcannons:cast_iron_ingot | `3C4A2A7E1ACFFA9C` |
| `3C66EC3443DC2F93` | createbigcannons:small_cast_mould | `3C01F0736DF6B0D7` |
| `3C364F94A2CDFB1F` | createbigcannons:cannon_mount | `3C66EC3443DC2F93` |
| `4FAD010000000008` | Военная промышленность | `3C364F94A2CDFB1F` |
| `3CD149452AB5C338` | createbigcannons:large_cast_mould | `3C4A2A7E1ACFFA9C` |
| `3C79EBCC2C394C3D` | create:mechanical_bearing | `3C4A2A7E1ACFFA9C` |
| `3CDAF5D4CCB0DF44` | create:brass_funnel | `3C4A2A7E1ACFFA9C` |
| `3CE1548CE03C2069` | minecraft:lever | `3C4A2A7E1ACFFA9C` |
| `3CA9A4626777E9FB` | createbigcannons:medium_cast_mould | `3C4A2A7E1ACFFA9C` |
| `3C9FEA4425729237` | create:display_board | `3C4A2A7E1ACFFA9C` |
| `3C13D17CA4D62AB3` | create:depot | `3C4A2A7E1ACFFA9C` |
| `3CDC574FBA8752ED` | План отряда | `3CDEB5CBF2C9270C` |
| `3CDF9B04B494BBE9` | Приёмка заказа | `3CDEB5CBF2C9270C` |

### Исследование бункеров

Постройте собственное убежище, осветите вход и оставьте второй выход.

<!-- quest-table:cfa_bunker_exploration -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C260843CE469E11` | minecraft:torch | `3CBC6D9159838C39` |
| `3C230E56470AD1E7` | minecraft:iron_door | `3C260843CE469E11` |
| `3C3F51AA127EC49A` | minecraft:stone_bricks | `3C230E56470AD1E7` |
| `3CF1648A77EEED73` | minecraft:redstone_lamp | `3C3F51AA127EC49A` |
| `4FAD010000000065` | Первое убежище | `3CF1648A77EEED73` |
| `4FAD010000000066` | Заброшенный бункер | `4FAD010000000065` |
| `4FAD010000000067` | Разведка помещений | `4FAD010000000066` |
| `4FAD010000000068` | Восстановление | `4FAD010000000067` |
| `4FAD010000000069` | Освещение и питание | `4FAD010000000068` |
| `4FAD01000000006A` | Промышленный бункер | `4FAD010000000069` |
| `3C2117BFC1AFBDD6` | minecraft:barrel | `3C260843CE469E11` |
| `3C37E6BA8EE69758` | minecraft:ladder | `3C260843CE469E11` |
| `3C0EDA4BAF8E0735` | minecraft:compass | `3C260843CE469E11` |
| `3CBCDE4DA1BB5BA5` | minecraft:oak_sign | `3C260843CE469E11` |
| `3CFCBC829347D9BE` | minecraft:lantern | `3C260843CE469E11` |
| `3CE1EDEBBE2D8B34` | minecraft:iron_trapdoor | `3C260843CE469E11` |
| `3C5EF9596D2B9E5F` | План отряда | `3CBC6D9159838C39` |
| `3CA1CCAA845F8F39` | Кому достаётся добыча | `3CBC6D9159838C39` |

### Медицина и снабжение

Сделайте тактический верстак. Соберите раздельные запасы еды, бинтов и аптечек и согласуйте, кто несёт медикаменты в отряде.

<!-- quest-table:cfa_medicine -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3CE6BB1BE3A78D87` | minecraft:paper | `3CBC6D9159838C39` |
| `3CEEAE7EE3BD7571` | minecraft:leather | `3CE6BB1BE3A78D87` |
| `3C6A32BC4ABD500E` | minecraft:glistering_melon_slice | `3CEEAE7EE3BD7571` |
| `3C1E379EB05E0FE8` | minecraft:golden_carrot | `3C6A32BC4ABD500E` |
| `3C5307514ED2E84B` | lrtactical:consumable | `3C1E379EB05E0FE8` |
| `4FAD010000000007` | Медицина и снабжение | `3C5307514ED2E84B` |
| `3C29587DAA939035` | minecraft:milk_bucket | `3CE6BB1BE3A78D87` |
| `3C304827E8074DD0` | minecraft:brewing_stand | `3CE6BB1BE3A78D87` |
| `3C8CE9D1B19F26A9` | lrtactical:consumable | `3CE6BB1BE3A78D87` |
| `3C5308526D3D821A` | farmersdelight:cooking_pot | `3CE6BB1BE3A78D87` |
| `3C8698878AD62479` | minecraft:cauldron | `3CE6BB1BE3A78D87` |
| `3C71EE976D08437C` | minecraft:honey_bottle | `3CE6BB1BE3A78D87` |
| `3C73C269C742B43E` | План отряда | `3CBC6D9159838C39` |
| `3C8F0AB7F9737900` | Как различить медицинские наборы | `3CBC6D9159838C39` |

### Наземная техника

Соберите лёгкое шасси и испытайте движение, остановку и погрузку на безопасном маршруте.

<!-- quest-table:cfa_ground -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C2646A483684E90` | trackwork:simple_wheel_part | `3C2D738311953D13` |
| `3C32CA68133C1A10` | trackwork:simple_wheel | `3C2646A483684E90` |
| `3C8539EB551D7D45` | trackwork:phys_track | `3C32CA68133C1A10` |
| `3C5D7C5E95631A61` | trackwork:track_tool_kit | `3C8539EB551D7D45` |
| `4FAD010000000009` | Наземная техника | `3C5D7C5E95631A61` |
| `3C27E24C54646006` | trackwork:med_simple_wheel | `3C2646A483684E90` |
| `3C5CC49512268291` | trackwork:horn | `3C2646A483684E90` |
| `3C251FE13D85182E` | create:gearshift | `3C2646A483684E90` |
| `3C425058CAD72779` | create:clutch | `3C2646A483684E90` |
| `3CB7E3285E84A2AF` | trackwork:track_level_controller | `3C2646A483684E90` |
| `3C0321AC3FA26855` | trackwork:large_simple_wheel | `3C2646A483684E90` |
| `3CEC24366FF4F6CC` | План отряда | `3C2D738311953D13` |
| `3C5B6BF3185DEDB6` | Испытательный маршрут | `3C2D738311953D13` |

### Освоение воздуха и моря

Соберите корпус у воды, проверьте тягу на малой мощности и отработайте посадку с грузом на аппарате Clockwork.

<!-- quest-table:cfa_sea_air -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C826886B91628AA` | createpropulsion:assembly_gauge | `3C2D738311953D13` |
| `3C2A2833CFCDFF7D` | createpropulsion:inline_optical_sensor | `3C826886B91628AA` |
| `3C54F921D82BAA6C` | createpropulsion:thruster | `3C2A2833CFCDFF7D` |
| `3CA659C5C81E2CBE` | createpropulsion:liquid_burner | `3C54F921D82BAA6C` |
| `4FAD01000000000A` | Освоение воздуха и моря | `3CA659C5C81E2CBE` |
| `3CFF8B8DADB65BAE` | createpropulsion:optical_sensor | `3C826886B91628AA` |
| `3CF175C7A1884B15` | vs_clockwork:propeller_blade | `3C826886B91628AA` |
| `3CF8731795676334` | vs_clockwork:flap | `3C826886B91628AA` |
| `3C31FB0DD659B0BD` | vs_clockwork:alt_meter | `3C826886B91628AA` |
| `3CC6DA64C34CFE56` | vs_clockwork:wing | `3C826886B91628AA` |
| `3CCF989D2A718410` | vs_clockwork:gyro | `3C826886B91628AA` |
| `3CE3D601865192AE` | План отряда | `3C2D738311953D13` |
| `3C2296A027A13F0C` | Погрузка и остойчивость | `3C2D738311953D13` |

### Свет во тьме

Осветите вход и рабочие места. Для экспедиции подготовьте переносной свет и запас энергии, если в профиле доступны фонари Vulcan.

<!-- quest-table:cfa_lighting -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3C38A21C2DCF76AB` | vfl:lens | `3CBC6D9159838C39` |
| `3CB2F04A8419754F` | vfl:battery | `3C38A21C2DCF76AB` |
| `3C6B64BBB867B8D3` | vfl:flashlight | `3CB2F04A8419754F` |
| `3CEBCCD16DE3110E` | vfl:helmet_miners | `3C6B64BBB867B8D3` |
| `3CF8F06471304B75` | vfl:battery_ultra | `3CEBCCD16DE3110E` |
| `4FAD010000000005` | Свет во тьме | `3CF8F06471304B75` |
| `3CBA7CC89FF75ABF` | vfl:flashlight_ultra | `3C38A21C2DCF76AB` |
| `3C2444F6017DF1D0` | vfl:helmet_miners_ultra | `3C38A21C2DCF76AB` |
| `3C9B87AEEC383A18` | vfl:lens_uv | `3C38A21C2DCF76AB` |
| `3C368519F470D067` | minecraft:redstone_lamp | `3C38A21C2DCF76AB` |
| `3C1779B4BFBFE24F` | minecraft:sea_lantern | `3C38A21C2DCF76AB` |
| `3C730F0DC04321E5` | minecraft:glowstone | `3C38A21C2DCF76AB` |
| `3C0513D513D36528` | План отряда | `3CBC6D9159838C39` |
| `3C177DD952D80788` | Темнота и резерв | `3CBC6D9159838C39` |

### Тактическое снаряжение

Соберите комплект Fracture Point и проверьте, как заменять израсходованные пластины. Сравните снаряжение для базы и вылазок.

<!-- quest-table:cfa_tactics -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `3CD339BEDE8E0957` | fracturepoint:steel_blend | `3CDEB5CBF2C9270C` |
| `3CC9187B57F0AC5E` | fracturepoint:industrial_press | `3CD339BEDE8E0957` |
| `3CE402E51AB96ED7` | fracturepoint:steel_plate_level_iii | `3CC9187B57F0AC5E` |
| `3C9F12567146951E` | minecraft:shield | `3CE402E51AB96ED7` |
| `4FAD010000000006` | Тактическое снаряжение | `3C9F12567146951E` |
| `3C51491A8120EDA4` | fracturepoint:ceramic_plate_level_iv | `3CD339BEDE8E0957` |
| `3CE22764C0069866` | fracturepoint:polyethylene_plate_level_iii | `3CD339BEDE8E0957` |
| `3C582512F409D447` | minecraft:anvil | `3CD339BEDE8E0957` |
| `3C83BC15A71B0E6E` | minecraft:armor_stand | `3CD339BEDE8E0957` |
| `3C75789723F05E85` | minecraft:spyglass | `3CD339BEDE8E0957` |
| `3C1FBC3819DC69E3` | minecraft:leather_boots | `3CD339BEDE8E0957` |
| `3C403D7923B1F006` | План отряда | `3CDEB5CBF2C9270C` |
| `3C30198F9BB28875` | Проверка комплекта | `3CDEB5CBF2C9270C` |

### Периметр и проходы

<!-- quest-table:cfa_perimeter -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020100000001` | Рама для прохода | `3CBC6D9159838C39` |
| `4CFA020100000002` | Сигнал у входа | `4CFA020100000001` |
| `45A41F1A8771F6C5` | Свободная полоса у входа | `4CFA020100000001` |
| `4CFA020100000004` | Обход в сумерках | `4CFA020100000002` |

### Бункерный перевалочный пункт

<!-- quest-table:cfa_bunker_logistics -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020200000001` | Метки на обратном пути | `3CBC6D9159838C39` |
| `4CFA020200000002` | Провизия на обратную дорогу | `4CFA020200000001` |
| `4CFA020200000003` | Пункт приёма находок | `4CFA020200000001` |
| `4CFA020200000004` | Передайте маршрут отряду | `4CFA020200000002` |

### Учения по эвакуации

<!-- quest-table:cfa_incident_drills -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020300000001` | Точка сбора | `3CBC6D9159838C39` |
| `4CFA020300000002` | Вода у выхода | `4CFA020300000001` |
| `4CFA020300000003` | Запасной выход по реке | `4CFA020300000001` |
| `4CFA020300000004` | Репетиция возвращения | `4CFA020300000002` |

### Сигналы мастерской

<!-- quest-table:cfa_signal_network -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020400000001` | Связь между пультом и лампой | `3C2D738311953D13` |
| `4CFA020400000002` | Показатель запаса | `4CFA020400000001` |
| `4CFA020400000003` | Остановка у станка | `4CFA020400000001` |
| `4CFA020400000004` | Звуковой вызов | `4CFA020400000002` |
| `4CFA020400000005` | Испытание при остановленной линии | `4CFA020400000002`, `4CFA020400000003` |

### Снабжение экспедиции в Край

<!-- quest-table:cfa_end_sortie -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020500000001` | Две точки доступа | `3C3DDACDAA0A77CD` |
| `2EB72E0DF95826B5` | Точка прибытия | `3C3DDACDAA0A77CD` |
| `4CFA020500000003` | Образец для выращивания | `2EB72E0DF95826B5` |
| `4CFA020500000004` | Запас для врат Края | `2EB72E0DF95826B5` |
| `4CFA020500000005` | Проверка груза перед возвращением | `4CFA020500000001`, `4CFA020500000003` |

### Энергия для форпостов

<!-- quest-table:cfa_field_power -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020600000001` | Питание от отдельного вала | `3CDEB5CBF2C9270C` |
| `4CFA020600000002` | Буфер для малой линии | `4CFA020600000001` |
| `4CFA020600000003` | Замер под нагрузкой | `4CFA020600000002` |
| `4CFA020600000004` | Отдельный привод | `4CFA020600000001` |
| `4CFA020600000005` | Проверка отключения питания | `4CFA020600000003` |

### Разведка заражённой зоны

<!-- quest-table:cfa_containment -->

| ID квеста | Цель | Предшественники |
|---|---|---|
| `4CFA020700000001` | Наблюдение с отмеченной позиции | `3CDEB5CBF2C9270C` |
| `4CFA020700000002` | Подготовьте противогаз Spore | `4CFA020700000001` |
| `4CFA020700000003` | Запас для криогенного оборудования | `4CFA020700000002` |
| `4CFA020700000004` | Одиночный контакт | `4CFA020700000001` |
| `4CFA020700000005` | Запись о встрече | `4CFA020700000001` |
