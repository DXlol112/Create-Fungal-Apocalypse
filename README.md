# Create: Fungal Apocalypse

Кооперативная техническая сборка для Minecraft 1.20.1. Основа — The Fungal Infection v2.1.0, Create 6.0.8 и Fungal Infection: Spore 2.1.9. Профиль разработки `0.1.0-alpha` рассчитан на Java 17 и Forge 47.4.28. [Оригинальный клиент](https://www.curseforge.com/minecraft/modpacks/the-fungal-infection-coop/files/7797046) · [Оригинальный сервер](https://www.curseforge.com/minecraft/modpacks/the-fungal-infection-coop/files/7797168) · [Forge](https://files.minecraftforge.net/net/minecraftforge/forge/index_1.20.1.html)

## Документация

- [Состав и совместимость модов](MODS.md#совместимость) · [Сверка с ТЗ](MODS.md#сверка-состава-alpha-с-тз) · [VirusTotal](MODS.md#virustotal)
- [Игровая прогрессия и баланс](GAMEPLAY.md#прогрессия-и-баланс) · [Генерация мира](GAMEPLAY.md#генерация-мира) · [Освещение](GAMEPLAY.md#темнота-и-переносной-свет)
- [Результаты проверок](TESTING.md#проверка-сборки) · [История версий](TESTING.md#изменения)
- [Управление сервером через tmux](#управление-сервером-через-tmux)
- [Исходный список модов](../pack/base-mods.tsv) · [Закреплённые версии и SHA-256](../pack/files.lock.json)

## Локальная сборка пакетов

Установите Python 3.11 или новее и запустите в корне проекта.

```text
python tools/build.py --output dist/alpha
```

В `dist/alpha` появятся ZIP для импорта в клиентский лаунчер, ZIP выделенного сервера, их распакованные файлы, списки файлов сторон и сравнение медицинских расходников. Сборщик скачивает закреплённые версии с CurseForge и Modrinth и проверяет SHA-256. Для повторной сборки укажите новый каталог вывода. Кеш настраивается через `--cache`.

Оригинальная сборка распространяется автором на CurseForge под All Rights Reserved. Пакеты, созданные сборщиком из её файлов и файлов других авторов, предназначены для личной установки. Перед публикацией составного пакета нужны права на включённые файлы. **bgy_ag by 碧根果Ag**. Сборщик локально применяет баланс к `data/` полного пака с сохранением ресурсов и лицензии. [Автор bgy_ag](https://space.bilibili.com/3546390680570138) · [Страница пака](https://www.curseforge.com/minecraft/customization/tacz-lrtactical-bgyags-consumables)

### Windows

1. Импортируйте `Create-Fungal-Apocalypse-client.zip` в Prism Launcher или другой лаунчер. Лаунчер получит записи CurseForge из манифеста. Если он предложит ручную загрузку файлов отдельных проектов, используйте ссылки, показанные лаунчером.
2. Назначьте Java 17 и 8-12 ГБ ОЗУ для начала. Включите русский язык в настройках Minecraft для новых квестов и Patchouli. Исходные английские квесты доступны в тех же разделах, где были в 2.1.0.
3. Проверьте запуск без шейдеров и подключитесь к серверу того же профиля. Рецепты специализированных верстаков смотрите через интерфейс самих верстаков, если соответствующей страницы в JEI нет.

### Arch Linux

1. Распакуйте серверный ZIP в новый каталог. Установите 64-битную Java 17 и запустите установщик `forge-1.20.1-47.4.28-installer.jar --installServer` из этого каталога командой `java -jar forge-1.20.1-47.4.28-installer.jar --installServer`. [Установщик Forge](https://maven.minecraftforge.net/net/minecraftforge/forge/1.20.1-47.4.28/forge-1.20.1-47.4.28-installer.jar)
2. Установите `tmux`. Прочтите Minecraft EULA, создайте в каталоге сервера `eula.txt` со строкой `eula=true`, если принимаете условия, и запустите `bash manage.sh start`. Путь к отдельной Java 17 задаётся через `JAVA_BIN`. [Управление и переход с systemd](#управление-сервером-через-tmux) · [Minecraft EULA](https://www.minecraft.net/en-us/eula)
3. Выполните `bash manage.sh command function cfa:world_rules`, чтобы включить серверное значение темноты в новом мире. Проверьте `bash manage.sh command datapack list enabled` и наличие `cfa_bunkers` в журнале.
4. В `server.properties` установлены 10 мест, дистанция отображения 8 и симуляции 5. По умолчанию Java получает `-Xms4G -Xmx10G`. Для частного сервера используйте белый список и добавьте игроков перед открытием доступа.
5. Остановите сервер через `bash manage.sh stop`, затем выполните `bash manage.sh backup`. Скрипт берёт имя мира из `server.properties`, а каталог для копий можно задать через `BACKUP_DIR`.

## Управление сервером через tmux

Нужны Bash, Java 17, `tmux` и `flock` из `util-linux`. На Arch Linux установите `tmux` командой `sudo pacman -S tmux`, если его ещё нет. Команды управления выполняйте по SSH от пользователя, которому принадлежат файлы сервера.

Перейдите в [каталог подготовленного сервера](#arch-linux). На существующем сервере проекта это `~/create-fungal-apocalypse`.

| Команда | Действие |
|---|---|
| `bash manage.sh start` | Запускает Forge в фоновой сессии `tmux`. Сервер продолжает работать после закрытия SSH. |
| `bash manage.sh stop` | Передаёт Minecraft команду `stop` и ждёт завершения процесса после сохранения мира. |
| `bash manage.sh restart` | Дожидается остановки и запускает сервер заново. |
| `bash manage.sh status` | Показывает, есть ли сессия или активна ли служба проекта для этого каталога. Готовность мира к подключению проверяется по строке `Done` в журнале. |
| `bash manage.sh console` | Открывает интерактивную консоль Minecraft. Чтобы отсоединиться от неё, нажмите `Ctrl+B`, отпустите клавиши и нажмите `D`. |
| `bash manage.sh command list` | Выполняет команду Minecraft без начального `/`. Ответ появляется в консоли и журнале. |
| `bash manage.sh logs` | Показывает последние 100 строк `logs/latest.log` и новые записи. `Ctrl+C` завершает просмотр. |
| `bash manage.sh backup` | Архивирует остановленный мир и настройки в `backups/` и выводит путь к архиву. |
| `bash manage.sh help` | Показывает список команд. |

При запуске Java ищется по `JAVA_BIN`, затем по пути `~/.local/opt/cfa-java17/bin/java`, затем в `PATH`. Для другой установки укажите путь явно, например `JAVA_BIN=/opt/java17/bin/java bash manage.sh start`. При следующих запусках `start` и `restart` задавайте тот же путь, если он отличается от путей по умолчанию. Параметры памяти берутся из `user_jvm_args.txt`.

`stop` ждёт до 180 секунд и возвращает ошибку, если сессия ещё открыта. Процессу оставляется время на сохранение. Например, `CFA_STOP_TIMEOUT=300 bash manage.sh stop` ждёт до пяти минут. Для резервного копирования можно указать другую папку мира через `WORLD_DIR` и место хранения через `BACKUP_DIR`.

```bash
bash manage.sh stop
BACKUP_DIR=/путь/к/копиям bash manage.sh backup
```
