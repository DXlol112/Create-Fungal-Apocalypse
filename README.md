<div align="center">
    <img src=".github/assets/icon.png" alt="Create: Fungal Apocalypse" width="256" height="256">
    <h1>Create: Fungal Apocalypse</h1>
    <p><sub>Неофициальная сборка для Minecraft. Mojang и Microsoft не одобряли эту сборку и не связаны с ней.</sub></p>
</div>

Кооперативная техническая сборка для Minecraft 1.20.1. Основа — The Fungal Infection v2.1.0, Create 6.0.8 и Fungal Infection: Spore 2.2.0j. Версия `0.3.3-alpha` рассчитана на Java 17 и Forge 47.4.28. [Оригинальный клиент](https://www.curseforge.com/minecraft/modpacks/the-fungal-infection-coop/files/7797046) · [Оригинальный сервер](https://www.curseforge.com/minecraft/modpacks/the-fungal-infection-coop/files/7797168) · [Forge](https://files.minecraftforge.net/net/minecraftforge/forge/index_1.20.1.html)

Книга CFA содержит 22 главы на русском и английском, в том числе семь полевых операций для командной игры. [Полевые операции](docs/QUEST_PROGRESSION.md#полевые-операции)

## Документация

- [Сборка, установка и сервер](docs/BUILD.md) · [Резервные копии](docs/BUILD.md#резервные-копии)
- [Игровой процесс и настройки клиента](docs/GAMEPLAY.md) · [Управление](docs/GAMEPLAY.md#управление) · [Графические профили](docs/GAMEPLAY.md#графические-профили)
- [Книга заданий](docs/QUEST_PROGRESSION.md) · [Правила редактирования и миграции](docs/QUEST_PROGRESSION.md#правила-редактирования-и-миграции) · [Проверка квестов](docs/QUEST_PROGRESSION.md#проверка-квестов)
- [Состав и совместимость модов](docs/MODS.md) · [Проверка модов](docs/MODS.md#проверка-модов) · [VirusTotal](docs/MODS.md#virustotal)
- [Результаты проверок и история версий](docs/TESTING.md)

## Быстрый старт

Из корня проекта запустите `python -m tools.release.build --version 0.3.3-alpha` с Python 3.11 или новее. В `dist/0.3.3-alpha/` появятся клиентский ZIP для Prism, `CFA-Server-Setup.zip` и `SHA256SUMS`. Для повторной сборки укажите новый каталог через `--output`. [Изменения в 0.3.3-alpha](docs/TESTING.md#обновление-033-alpha)

### Клиент на Windows

Импортируйте `Create Fungal Apocalypse 0.3.3-alpha.zip` в Prism Launcher, выберите Java 17 и выделите 8–12 ГБ ОЗУ. При первом запуске с интернетом встроенный мод CFA скачает The Biomass Must Grow 1.0 с Modrinth и подключит его как датапак. [Установка и обновление клиента](docs/BUILD.md#клиент)

### Установка сервера на Windows и Linux

Скачайте `CFA-Server-Setup.zip` и откройте терминал в папке с архивом. Для обеих систем нужны Python 3.11+ и 64-битная Java 17.

**Windows, PowerShell**

```powershell
python .\CFA-Server-Setup.zip --output .\CFA-Server
Set-Location .\CFA-Server
.\manage.bat start
```

Для просмотра журнала выполните `.\manage.bat logs`. Дождитесь строки `Done`. Нажмите `Ctrl+C` для выхода из просмотра. Остановить сервер можно командой `.\manage.bat stop`.

**Linux** дополнительно требует `tmux` и `flock`.

```bash
python3 CFA-Server-Setup.zip --output ~/create-fungal-apocalypse
cd ~/create-fungal-apocalypse
bash manage.sh start
```

В запросе Minecraft EULA введите `r`, чтобы получить ссылку на соглашение, `y`, чтобы принять его и продолжить, или `n`, чтобы отменить установку. После согласия установщик спросит параметры мира и сервера. Enter выбирает значение в квадратных скобках. В конце установки появится команда запуска. [Выбор Java, кеш и первый запуск](docs/BUILD.md#выделенный-сервер) · [Команды управления](docs/BUILD.md#управление-сервером)

При первом запуске Chunky автоматически генерирует круг радиусом 4000 блоков вокруг (0, 0) в Верхнем мире. При входе игроков и на время резервного копирования генерация ставится на паузу. Для проверки используйте `pregen status` в менеджере сервера. По умолчанию автоматические копии создаются раз в два часа, сохраняются последние 25 архивов без ограничения по возрасту. [Настройки сервера](docs/BUILD.md#первый-запуск)

## Карта отряда

Откройте JourneyMap клавишей `J`. Для обмена картой вступите в один отряд через меню FTB Teams. Карта привата FTB Chunks открывается клавишей `M`. Задания отряда по-прежнему находятся в книге FTB Quests.

Включайте и выключайте шейдеры клавишей `F8`.

## Лицензия

Лицензия GPL-3.0 распространяется на собственные материалы CFA, на которые у проекта есть права. Сторонние моды, ресурсы и материалы сохраняют лицензии своих правообладателей. [Полный текст GPL-3.0](LICENSE)
