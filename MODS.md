# Совместимость и состав

Таблица [исходного состава](pack/base-mods.tsv) содержит 198 записей клиентского манифеста с точными ID файлов, SHA-256, ссылками и доступными зависимостями JAR. `present_on_server=yes` означает активный файл в оригинальном серверном архиве. Ссылка, среда, версия, объявленные зависимости, лицензия и результат проверки новых файлов приведены в [файле закреплённых версий](pack/files.lock.json). Списки собранного клиента и сервера создаёт `tools/build.py`.

| Группа | Активные версии и зависимости | Состояние |
|---|---|---|
| Инфекция | Spore `2.1.9_1.20.1b`, Infestation Expansion `1.0.6`, Spore & Underground Bunker Spawner Compat `2` из базы | Загрузка на сервере подтверждена. Исправлен ID в таблице добычи заражённого серого цемента. Длительное развитие инфекции пока не измерялось. |
| Добыча | Simple Hammers `0.0.3`, Sifting `1.8.6-6.0.6`, Mechanical Extruder `1.6.11-6.0.6`, Ore Excavation `1.6.5` | Загружаются с Create `6.0.8`. Quarry `1.1.0` требует Forge `47.4.28`, Create `6.0.8` и GeckoLib `4.x`. Его включение зависит от результата VirusTotal. |
| Промышленность | Immersive Engineering `10.2.0-183`, Diesel Generators `1.3.9` из базы, Metallurgy `1.0.1`, Create Connected `1.2.3`, New Age `1.2.0`, Crafts & Additions `1.3.3`, Immersive Petroleum `4.3.1-36b` | New Age встраивает ESL `1.1.3`. Petroleum требует Forge от `47.4.6`. Энергетические цепочки, производительность и совместная работа требуют игровых замеров. |
| Высокие технологии | Mekanism, Generators и Tools `10.4.16.80`, AE2 `15.4.12` с GuideME `20.1.14`, MEGA Cells `2.4.6`, PneumaticCraft `6.0.20` | Общий профиль. Sophisticated Storage `1.4.25` отложен после ошибок рецептов Quark и достижений Chipped. Исходные Sophisticated Backpacks и Core остаются. |
| Командная игра | FTB Quests `2001.4.18`, Library `2001.2.12`, Teams `2001.3.2`, FTB Chunks `2001.3.8`, Lootr `0.7.35.94`, Chunky `1.3.146`, исходные Simple Voice Chat и Spark | Chunky установлен на сервере. Эффект привата на заражение ещё нужно подтвердить. |
| Конфигурация и руководства | Paxi `4.0`, Patchouli `84.1`, KubeJS `2001.6.5-build.26`, Rhino `2001.2.3-build.10`, LootJS `2.13.1` | Новые квесты используют библиотеку FTB, командную систему и локализации `ru_ru` и `en_us`. |

## Транспорт

| Компонент | Версия | Механики и проверка |
|---|---|---|
| Valkyrien Skies | `2.4.11` | Движущиеся физические конструкции. Kotlin for Forge `4.12.0` уже в базе. |
| Clockwork | `0.5.6` | Роторы, пропеллеры и воздушные конструкции. Kelvin `0.5.0` встроен. |
| Trackwork | `1.2.3` | Гусеницы, колёса и подвеска. |
| Eureka! Ships! | `1.6.3` | Суда и простые подвижные конструкции. Версия выбрана по архиву Sixth Valkyrien `1.5.0`. |
| Tournament Reforged | `1.0.3` | Дополнительные компоненты для физических конструкций. Зависимость Valkyrien Skies `2.4.9+`. |
| Create Big Cannons | `5.11.4` | Игровые орудия. Ritchie’s Projectile Library `2.1.1` и Create `6.0.7+`. |

Эта комбинация дошла до загрузки выделенного сервера. Полёт, посадка, коллизии, перенос предметов и сохранение машин пока требуют теста в игре. В ориентире есть Interactive и CC: Tweaked. Они исключены из состава текущего профиля. [Sixth Valkyrien](https://modrinth.com/modpack/sixth-valkyrien) · [Документация Clockwork](https://valkyrienskies.org/wiki/Clockwork) · [Tournament Reforged](https://modrinth.com/mod/vs-tournament-reforged/version/9UaEkxMW)

## TaCZ и тактика

| Компонент | Версия / расположение | Состояние |
|---|---|---|
| TaCZ | `1.1.8-hotfix2`, `mods/` | Заменяет `1.1.7-hotfix2` из 2.1.0. Базовые интеграции TaCZ Create, Suppressing, Ammo Query, Presence и X Guns Lights остаются в манифесте. |
| LRTactical | `0.4.3`, `mods/` | Точный вариант, с которым автор тестировал BgyAg. |
| Fracture Point | `3.0.0-PT2`, `mods/` | Требует GeckoLib от `4.8`. Нужен `4.8.4`, оригинальный GeckoLib Oculus Compat снят после ошибки запуска. В базе уже есть провайдер `curios` от Curios Compat Layer for Accessories. |
| BgyAg | `1.0.0`, `tacz/` | Пак найден TaCZ при запуске. Рецепты LRTactical меняются внутри локальной копии полного ZIP. |
| Alm’s Ammo Crafting Additions | `1.0.0`, `config/paxi/datapacks/` | Датапак из базы. Его загружает Paxi. |
| Suffuse GunSmoke, COD Equipment | `1.0.8-hotfix`, `1.2.0` | Отдельные кандидаты. В профиле alpha отсутствуют. |

В исходных архивах отдельной папки `tacz/` и Daffa’s Arsenal нет. Исходные встроенные ресурсы TaCZ берутся из его модов. В `config/paxi/datapacks/` также есть `ImmersiveBunkerItems.zip` и `TBMG.jar`. Paxi не показал `TBMG.jar` в списке загруженных паков. [Пара TaCZ и LRTactical для BgyAg](https://www.curseforge.com/minecraft/customization/tacz-lrtactical-bgyags-consumables) · [Fracture Point](https://www.curseforge.com/minecraft/mc-mods/fracture-point/files/8673148)

## JEI и графика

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
