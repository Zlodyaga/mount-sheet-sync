# Mount Sheet Sync

[Русский](README.ru.md) · [Home page](https://zlodyaga.github.io/) · [Privacy policy](https://zlodyaga.github.io/privacy.html)

**All your characters in one table, and a plan for the time you have.** A World of Warcraft (Retail) addon for mount farmers.
It works in the game on its own: install it, log in, type `/mss`.

- **Remaining:** what every character can still kill this week, with Normal, Heroic and Mythic lockouts apart. Kills are recorded automatically. Only after the ones that fly? Ticks in the settings take ground and aquatic mounts out of every list.
- **Plan:** which old raids and dungeons to run in 15, 30, 60 or 120 minutes, travel included. Until you have your own runs the time is an estimate.
- **Group:** achievement mounts, current mythic raids, world bosses and some rares. Search the game's premade groups or, if you turn sharing on, find guildmates.
- **Attempts, and Dropped > History:** which attempt this is, the chance to have seen the mount by now, drops and farming time. Attempts from before the addon come from the game's own kill statistics.
- **The way there:** click the place in a row (or Ctrl + click anywhere in it) to mark the entrance, the rare or the world boss.

Useful commands: `/mss help` lists them all, `/mss chars` chooses the characters, `/mss check` and `/mss test` make a report to copy when something is wrong. The “?” in the window explains the open tab.

## The Windows program (optional)

One file, Windows 10/11, no administrator rights. It adds up to seven daily backups of your local list, the list outside the game and, if you want one, a
spreadsheet in your own Google Drive. It reads the addon's saved data and brings the list back into the game:

```
WoW addon ──(SavedVariables file)──► tray program ──► a file on this computer, or your Google Sheet
     ▲                                     │
     └──────────(SheetData.lua: what is left this week)──┘
```

`/mss mode auto` (the default) uses the program while its data is fresh and otherwise works on its own, `/mss mode local` never does, `/mss mode program` always does. Changing the mode reloads the interface.

## Languages

The addon and the program speak English, Russian, German, French, Spanish and Portuguese (the addon follows the game
language, the program follows Windows; both can be switched). The spreadsheet can be in any of these languages
too — you choose when you create it (the game's language by default). Mount, boss and instance names then come
from your game when it runs in that language.

## Screenshots

| All characters | Plan |
| --- | --- |
| ![All characters](docs/screens/en/addon-all.png) | ![Plan](docs/screens/en/addon-plan.png) |

| Group: open groups | Group: your guild |
| --- | --- |
| ![Group: open groups](docs/screens/en/addon-group.png) | ![Group: your guild](docs/screens/en/addon-guild.png) |

| Remaining | Attempts |
| --- | --- |
| ![Remaining](docs/screens/en/addon-remaining.png) | ![Attempts](docs/screens/en/addon-attempts.png) |

| History | Settings |
| --- | --- |
| ![History](docs/screens/en/addon-history.png) | ![Settings](docs/screens/en/addon-settings.png) |

Drawn from the addon's real window, version 3.2.0 without the Windows program, by `tools/screens/gallery.py`; the characters,
players and numbers are made up.

| The tray program | Its settings |
| --- | --- |
| ![Tray menu](docs/screens/en/program-menu.png) | ![Settings](docs/screens/en/program-settings.png) |

The spreadsheet — the top of a character's raid sheet:

![Spreadsheet](docs/screens/en/sheet.png)

The program's own texts and menu, drawn in a Windows 11 style, and the sheet as the program creates it, with a few
sample marks (`tools/screens/program.py`).

## Install

1. **Addon:** install *Mount Sheet Sync* from [CurseForge](https://www.curseforge.com/wow/addons/mount-sheet-sync) or with the CurseForge app. The archive
   of the Windows program in [Releases](../../releases) holds the addon as it was when that program came out, so it can be older.
2. **Optional Windows program:** download
   [MountSheetSync.exe](https://github.com/Zlodyaga/mount-sheet-sync/releases/latest/download/MountSheetSync.exe) and
   run it. Windows SmartScreen may warn about an unknown publisher: “More info” → “Run anyway” (the program is not
   code-signed; its full source is in this repository). On the first start it offers to install itself: it copies
   itself to `%LOCALAPPDATA%\Programs\MountSheetSync` (no administrator rights), adds a Start menu shortcut and appears
   in Windows' “Installed apps”, where it can be uninstalled. “No” runs it from where it is. The program from the full
   archive (`2-program\MountSheetSync.exe`) works the same way.
3. With the program running, log in to the game and go back to character selection: that is when the game writes the addon's data and the program reads it.
   Want a sheet in the browser? In the settings pick **Google Sheet**: **Sign in with Google…** → **Create spreadsheet…**.

The full step-by-step guide (in Russian) is in [docs/README.ru.txt](docs/README.ru.txt); it is also `README.txt` in the
release archive.

## Privacy

Full text: [privacy policy](https://zlodyaga.github.io/privacy.html).


- By default the data stays on your computer only (`%APPDATA%\MountSheetSync\local-data.json`), and no Google sign-in is needed.
- If you pick the Google Sheet, the program asks Google only for `drive.file` (plus your e-mail address to show which account is signed in).
  With `drive.file` it can open **only the spreadsheets it created itself** — nothing else on your Google Drive.
- Everything runs on your computer. There is no server of ours in between: with a sheet, the program talks to Google directly.
- After it starts and then once a day it asks GitHub whether a new version is out (Settings → “Check for updates” turns that off).
- The sign-in key is stored in `%APPDATA%\MountSheetSync\google-token.dat`, encrypted by Windows (DPAPI) for your
  Windows user only. “Sign out” in the settings deletes it and asks Google to revoke the access.
- The program asks whether it may send usage statistics; without your consent it sends none (Settings turns them off again).
- The addon has no access to the internet: WoW addons cannot have it. Through the game itself it can share your goals with your guild and
  write a line in the group or guild chat when a mount drops. Both are off until you turn them on.

## Older way: your own sheet with Apps Script

Versions 1.x worked with a spreadsheet of your own plus the Apps Script in [script/Code.gs](script/Code.gs).
That still works (“Your own spreadsheet with the Code.gs script” in the settings), see the Russian guide.

## Building

How everything works inside (addon, program, sheet, releases, tests, decisions), in Russian: [docs/reference](docs/reference/README.md).


- **Program:** on Windows run `program\build.cmd`. It uses the C# compiler that ships with Windows (.NET Framework 4.8),
  nothing to install. The code is C# 5 for that reason.
- **Addon:** no build step; the repository root *is* the addon (`MountSheetSync.toc`).
- **Release archive:** `tools/package.sh <MountSheetSync.exe>` → `dist/MountSheetSync-<version>.zip`.
- **Translations of the program:** texts in the code are the Russian originals and serve as keys
  (`Tr._("…")`). Translations live in `tools/i18n/ui*.txt` (all languages) and `tools/i18n/log.txt`
  (English for the activity log); `python3 tools/i18n/build.py` checks them and writes `program/i18n.json`.
- **Translations of the spreadsheet:** `tools/i18n/sheet_words.txt` (sheet names, headers, list values, summary —
  all languages), `sheet_content.txt` (catalog texts → English) and `mounts_en.txt` (English mount names, from
  SimpleArmory); `python3 tools/i18n/build_sheet.py` checks them and writes `program/sheet-i18n.json`. The
  catalog's boss and instance IDs come from the BigWigs / LittleWigs boss modules: `tools/catalog/encounter_ids.py`.

## Tests

`tools/run_tests.sh` (Linux) runs everything: the addon in a mock WoW API (Lua 5.1 via `lupa`), the program under
mono against a mock Google server, `Code.gs` in Node, and UI walk-throughs under Xvfb. The test build is compiled with
`-define:TESTS`; the test hooks (mock Google address, browser log, forced language) are not in release builds.

Needs: `mono-devel`, `python3` with `lupa`, `nodejs`, and for the UI tests `xvfb xdotool stalonetray imagemagick`.

## License

[MIT](LICENSE). Bundled libraries: LibStub and LibDataBroker-1.1 (public domain), CallbackHandler-1.0 (BSD-style Ace3
license, see `Libs/CallbackHandler-1.0/LICENSE.txt`).

Data sources, with thanks: creature IDs, drop chances, lockout quests and spots of the rare-monster mounts were taken from
the database of the [Rarity](https://github.com/WowRarity/Rarity) addon (GPL-2.0) — facts only, none of its code; names,
spawn points and routes of rares come from [Wowhead](https://www.wowhead.com/) and [Warcraft Wiki](https://warcraft.wiki.gg/),
game tables from [wago.tools](https://wago.tools/).

World of Warcraft is a trademark of Blizzard Entertainment. Google Sheets and Google Drive are trademarks of Google LLC.
This project is not affiliated with either.
