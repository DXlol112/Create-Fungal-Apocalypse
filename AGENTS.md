# Repository Guidelines

## Project Structure

- `tools/release/` builds the pack and installs the server. `tools/instance/` handles profile updates, `tools/validation/` contains quest data helpers, and `tools/forge/` contains the Java sources and their build script. `tests/` contains the Python tests and the bunker placement sampler. `tests/validation/` contains the mod, quest and localization checks shipped with the profiles. `pack/` holds the upstream mod inventory, pinned downloads and SHA-256 hashes, and BgyAg balance data. `manifest.json` tracks the upstream CurseForge client manifest.
- `overrides/` contains the files shipped with the pack. Edit KubeJS recipes in `overrides/kubejs/server_scripts/`, localization and Patchouli pages in `overrides/kubejs/assets/cfa/`, and FTB Quests chapters and Paxi datapacks in `overrides/config/`.
- `server/` contains Bash launch, management, and backup scripts plus server defaults. `docs/` records gameplay, mod compatibility, and integration checks. Keep generated `dist/` output and `.cache/` downloads out of Git.

## Build and Run

- Run `python -m tools.release.build --output dist/dev` from the root with Python 3.11+. It checks pinned SHA-256 hashes and produces the public client ZIP, `CFA-Server-Setup.zip`, and `SHA256SUMS`. Use a fresh output directory for each build.
- Import `Create Fungal Apocalypse <version>.zip` into Prism Launcher and select Java 17. For a dedicated server, run `CFA-Server-Setup.zip` on Linux as described in [README.md](README.md). Run `bash manage.sh start` in the prepared server directory with `tmux` and `flock` available.

## Style and Naming

Use four spaces and `snake_case` in Python. Use two spaces in KubeJS, JSON, SNBT, and Bash, and keep `server/*.sh` on LF line endings. Follow existing `cfa_*.snbt` chapter names, preserve quest IDs, and update matching `en_us` and `ru_ru` entries together.

## Mod compatibility

Before adding or replacing a mod, check its Minecraft and Forge versions, mandatory dependencies and compatibility with the current client and server. If the mod is unsupported or a compatibility problem appears, explain the affected versions, symptoms, gameplay impact and available options to the user. Ask explicitly whether to include or omit it and wait for their decision before including it in the pack. Never silently omit a requested mod, substitute another mod or ship a known conflict. Test candidates in an isolated profile.

## Testing

Use the manual checks in [docs/TESTING.md](docs/TESTING.md). Check each edited shell script individually with `bash -n`, for example `bash -n server/manage.sh`. Smoke-test gameplay changes in a fresh world and inspect `logs/latest.log` for Forge startup, recipe errors, and enabled datapacks as relevant. For bunker changes, run `python tests/bunker_sample.py 620305 1526387` and confirm placement in-game.

## Commits and Pull Requests

Keep commit subjects short and scoped, as in `update/docs` and `release: alpha 0.1`. In PRs, explain the change, identify affected client or server behavior, and summarize the checks run. Link related issues when available and attach screenshots for visible changes or log excerpts for runtime fixes.
