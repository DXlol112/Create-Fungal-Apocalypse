# Create: Fungal Apocalypse

Кооперативная техническая сборка для Minecraft 1.20.1. Основа — The Fungal Infection v2.1.0, Create 6.0.8 и Fungal Infection: Spore 2.1.9. Профиль разработки `0.1.0-alpha` рассчитан на Java 17 и Forge 47.4.28. [Оригинальный клиент](https://www.curseforge.com/minecraft/modpacks/the-fungal-infection-coop/files/7797046) · [Оригинальный сервер](https://www.curseforge.com/minecraft/modpacks/the-fungal-infection-coop/files/7797168) · [Forge](https://files.minecraftforge.net/net/minecraftforge/forge/index_1.20.1.html)

## Состав и проверки

- [Совместимость](MODS.md) · [198 оригинальных записей](pack/base-mods.tsv) · [Версии и SHA-256 дополнений](pack/files.lock.json)
- [Игровая прогрессия](BALANCE.md) · [Освещение](LIGHTING.md) · [Генерация мира](WORLDGEN.md)
- [Фактические тесты](TESTING.md) · [Отчёты VirusTotal](VIRUSTOTAL.md) · [Изменения](CHANGELOG.md)

## Локальная сборка пакетов

Установите Python 3.11 или новее и запустите в корне проекта.

```text
python tools/build.py --output dist/alpha
```

В `dist/alpha` появятся ZIP для импорта в клиентский лаунчер, ZIP выделенного сервера, их распакованные файлы, списки файлов сторон и сравнение медицинских расходников. Сборщик скачивает закреплённые версии с CurseForge и Modrinth и проверяет SHA-256. Для повторной сборки укажите новый каталог вывода. Кеш настраивается через `--cache`.

Оригинальная сборка распространяется автором на CurseForge под All Rights Reserved. Пакеты, созданные сборщиком из её файлов и файлов других авторов, предназначены для личной установки. Перед публикацией составного пакета нужны права на включённые файлы. **bgy_ag by 碧根果Ag**. Сборщик локально применяет баланс к `data/` полного пака с сохранением ресурсов и лицензии. [Автор bgy_ag](https://space.bilibili.com/3546390680570138) · [Страница пака](https://www.curseforge.com/minecraft/customization/tacz-lrtactical-bgyags-consumables)

### Windows 11

1. Импортируйте `Create-Fungal-Apocalypse-client.zip` в Prism Launcher как новый профиль. Лаунчер получит записи CurseForge из манифеста. Если он предложит ручную загрузку файлов отдельных проектов, используйте ссылки, показанные лаунчером.
2. Назначьте Java 17 и 8 ГБ ОЗУ для начала. Включите русский язык в настройках Minecraft для новых квестов и Patchouli. Исходные английские квесты доступны в тех же разделах, где были в 2.1.0.
3. Проверьте запуск без шейдеров и подключитесь к серверу того же профиля. Рецепты специализированных верстаков смотрите через интерфейс самих верстаков, если соответствующей страницы в JEI нет.

### Arch Linux

1. Распакуйте серверный ZIP в новый каталог. Установите 64-битную Java 17 и запустите установщик `forge-1.20.1-47.4.28-installer.jar --installServer` из этого каталога командой `java -jar forge-1.20.1-47.4.28-installer.jar --installServer`. [Установщик Forge](https://maven.minecraftforge.net/net/minecraftforge/forge/1.20.1-47.4.28/forge-1.20.1-47.4.28-installer.jar)
2. Запустите `bash start.sh`. Если Java 17 установлена отдельно, вызовите `JAVA_BIN=/path/to/java17/bin/java bash start.sh`. Прочтите Minecraft EULA и подтвердите её в `eula.txt` для своего сервера. [Minecraft EULA](https://www.minecraft.net/en-us/eula)
3. В консоли нового мира выполните `function cfa:world_rules`, чтобы включить серверное значение темноты. Проверьте `datapack list enabled` и наличие `cfa_bunkers`.
4. В `server.properties` установлены 10 мест, дистанция отображения 8 и симуляции 5. По умолчанию Java получает `-Xms4G -Xmx10G`. Для частного сервера используйте белый список и добавьте игроков перед открытием доступа.
5. Остановите сервер командой `stop` перед резервным копированием. Выполните `bash backup.sh`. Для нестандартного имени мира задайте `WORLD_DIR=имя_мира`, для отдельного каталога копий задайте `BACKUP_DIR=/путь/к/копиям`.
