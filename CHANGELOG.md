# Changelog

The tray program (GitHub releases). The addon has its own list from 2.8.0 on: [CHANGELOG-addon.md](CHANGELOG-addon.md).

## 2.11.0
- Rares of Arathi Highlands and Darkshore (10 mounts): the table says "once per warfront cycle" instead of "daily", and the tips follow. Existing tables change by themselves (layout 12), in any language; what you have written there yourself stays.
- Five mounts from rares of the Shadowlands that were missing: Lord of the Corpseflies, Mastercraft Gravewing, Forsworn Aquilon and Summer Wilderling (Korthia, each for one covenant), Colossal Plaguespew Mawrat (Zereth Mortis). Existing tables get the rows by themselves (layout 13). The chances are not published, 3% is an estimate.
- Mounts of patch 12.2 (Soulfire Pegasus, Radiant Core Drake) are in the catalog and join your table by themselves once your game has them: on "Raids" / "Dungeons" and on every character's sheet. A row you delete does not come back.
- Old raids (10 and 25 players) have one lockout for all their difficulties: a boss marked on one of them is no longer listed as left for the mount of another (the two drakes of Sartharion, Deathwing). The table keeps its own marks.
- Raids with separate Normal / Heroic / Mythic saves: the difficulties already killed this week are remembered for a row you no longer farm too. Farmed again in the game, it does not offer them once more.
- Farming ordinary creatures (4 mounts, group "Mob farming"): every kill is an attempt; until now one in 15 minutes was. Needs addon 3.3.0.
- Two mounts from the rares of Harandar: a rare that has only one of them no longer counts for both.
- "Dropped Mounts": a mount that was bought or given says "Acquired" instead of a boss, without a chance. Needs addon 3.3.0.
- Blue Drake has two sources, Malygos and the Oculus: "Dropped Mounts" names the one it dropped from, with its own attempts (addon 3.3.0). With a table that is not in Russian the addon got the place of Malygos for both.
- Facts of the table checked against the game: dungeons of the season's keystones open every day on mythic, Tazavesh on heroic has no save, Mawsworn Soulhunter is weekly, Aerial Unit R-21/X is not guaranteed but 20% for each player and only in the hard mode, and 20 farming tips say more or say it right (Nightbane, Ulduar, Vault of Archavon, Raid Finder). They change in existing tables too; attempts and your own words stay.
- Timewalking kills count as attempts for eight mounts that drop there, Raid Finder kills for Abyss Worm, Antoran Charhound, Sanctum Gloomcharger and the G.M.O.D. (there Jaina has it, not Mekkatorque); the weekly mark is not touched.
- A formula of your own drawn down below the last row stays when new mounts are added to the sheet: the program no longer writes into columns that are not its own.
- Your own columns, formulas and notes in the spreadsheet are safer: a column such as "Farm with a friend" is no longer taken for ours, the weekly reset and kills do not write over a formula, a new character's column does not cover notes to the right.
- "Export to a Google spreadsheet" also carries over the dropped mounts, the difficulties of a raid killed this week and which characters have a column on "World Bosses". Data of an older version is brought up to date first (Mimiron's Head could lose its mark), and a character you took off the list does not come back.
- "Attempts (all)" and the like: the attempts column is found when its header carries your note in brackets.
- Characters in the US and in Europe in one table: the reset of one region no longer opens what the other has killed in its week.
- If the addon's list cannot be written (no permission, no free space), the program says so instead of only noting it in the log.
- The characters' own sheets get the corrected difficulty (Mimiron's Head) and the reworded ways through dungeons as well: the addon reads the difficulty there.
- A column you have renamed with a note, such as "Mount (name)", gets its value when new mounts are added; the cell used to stay empty.
- Uninstalling with the settings deletes only the program's own files from a data folder you have chosen. Until now it deleted that whole folder, with everything else in it.
- A save file the game is still writing is read a little later: the weekly reset no longer passes over the kills in it. Another spreadsheet chosen - the addon is not given the list of the one before. A data file left without any sheets or rows is restored from its backup copy.
- "Characters…" removes only what it has shown you, not a sheet another computer has added in the meantime; "Attempts…" adds the kills counted while its window was open. A text column of your own on "World Bosses" is no longer listed as a character.
- A kill is not counted twice when the connection breaks, Google's answer does not come or the PC is switched off in the middle of sending: before sending again, the program looks whether the attempts are already in the table, and all kills of one sending are written together. The same for data kept on this computer.
- After an answer that did not come the spreadsheet is read anew. Until now the program could take away the row of another mount when a collected one left a character's sheet. What deletes or inserts rows is never sent twice after an error of Google.
- "Summary": dungeon mounts nobody can get any more are counted as "Not available". In spreadsheets made by 2.9.0 or later they stood in "Left"; existing ones are corrected.
- An older spreadsheet gets its new look and new mounts also where you have coloured a sheet in stripes yourself or cleared its last rows. Google refused the whole change there, every time.
- The last mount of a character's sheet leaves it too once it is collected. With no empty row below, Google refused, and nothing left any sheet.
- Your own sheets: "Collected?" is marked only in a column with exactly that name next to "Mount"; rows are deleted from the program's own sheets only.
- A character named like a column of ours ("Mount", "Status"), a renamed character and a sheet without its "Tried..." column no longer confuse the program. A missing column is named in the error.
- "Export to a Google spreadsheet" works after the game's language was changed: mounts are found by their number. Kills already sent are not counted again in the new table.
- A copy of the data folder broken off halfway is made anew instead of taking a part of it for the whole. "Restore data of a day" offers no copy without mounts.
- A spreadsheet in another language: a rare that moves to "Rare Monsters" is known by its name in any of the six languages.


## 2.10.7
- The last change of the list of characters counts, made here or in the addon (3.2.4): a character removed in "Characters…" comes back when you tick it in the game later, one unticked in the game is not added again by itself. With a Google spreadsheet the addon shows such a character, its sheets are still added by you.

## 2.10.6
- 12 more mounts in the catalog, the ones you catch, feed or photograph: Ivory Cloud Serpent, Elusive Quickhoof, Fabious, Sinrunner Blanchy, Springfur Alpaca, Frightened Kodo, Long-Forgotten Hippogryph, Voidtalon of the Dark Star, Sundancer, Darkmaul, Maelie the Wanderer, Echo of Aln'sharan. Existing tables get them by themselves (layout 10); rows you have deleted do not come back.
- The tips of the N'Zoth rares name the assault they need.
- "Export to a Google spreadsheet": a kill made while the spreadsheet is being created is no longer lost.
- Moving the data between this computer and Google waits for the running synchronization, and the list of sent kills is read again afterwards: a kill made at that moment is neither lost nor counted twice.
- New catalog mounts you already have are marked as collected at once. A renamed "Rare monsters" sheet does not get a second one beside it.
- A character put back into the table while the addon's file is busy gets its marks of this week when the file can be read.
- Moving the data from a spreadsheet this computer has never synced: kills it does not have are now sent to it (the program took them for sent).
- If another program holds the addon's file, it is read again on the next pass, not only after the game changes it; the weekly reset waits for it, so nobody's marks of the new week are lost.
- After an addon update the program says "I am running" to the addon at once. A `/reload` within a minute of the update used to show the running program as switched off.
- A new table tells the addon when it was made: installed anew after its data was deleted, the program gets your "Not farming" marks back from the addon (3.2.3).

## 2.10.5
- "Settings" has a "Check for updates now" button: no need to restart the program or toggle the test-versions tick to see a new version. The tick counts right away, without "Save".
- The spreadsheet shows the chance without a false 0% or 100% either: one attempt at a 0.03% rare is "0.03%" (was "0.0%"), above 99.99% it is ">99.99%", from 99% on with hundredths. Existing tables get the new format by themselves (layout 8). The "Dropped mounts" sheet keeps the exact chance.
- Two characters with the same name on different realms ("Mirna" and "Mirna-Gordunni" sheets) no longer get each other's kills; two bosses with the same name in different raids (Attumen) are told apart by the place in the catalog.
- If a SavedVariables file cannot be read, the program does not tell the addon which records it has handled for that pass, so the addon never counts a kill twice.
- Kills made while the program was off are sent even after a break of more than two months: the program now remembers what it has sent for 400 days (was 60), so an old record can neither be lost nor counted twice.
- Corrected drop chances of 23 mounts: eight mounts from any rare of a Midnight zone are about 0.2% per attempt (was 1%), some dungeon mounts 0.5% (was 1%). Existing tables are corrected by themselves (layout 9): only a chance you have not changed yourself; the attempts stay.
- The usage statistics are no longer called "anonymous": every installation has a random number of its own. What is sent has not changed, and nothing is sent without your consent.

## 2.10.4
- The program tells the addon which kill log records it has already handled, so the addon never trims records it has not read.
- A SavedVariables file left untouched for two months is no longer sent to the sheet a second time (that doubled the attempts).
- The tray's line "chance over all attempts" no longer rounds to a false 100% or 0% (same rule as the addon 3.0.14).

## 2.10.3
- Tray menu, Remaining this week: characters with everything marked (or hidden) go to the end of the list.
- Tray menu is shorter (8 items): Characters and farming ▸ (Characters, What to farm, Attempts), Settings, Maintenance ▸ (collection check, export to Google, restore a day, data folder, log, what is sent). The ticks (start with Windows, notifications, auto-add characters, statistics, updates, test versions) and the language are now in the Settings window. Settings has “(Settings)” next to it in every other language.

## 2.10.2
- Tray menu, Remaining this week > Hide: tick raids, dungeons, world bosses or rares to leave them out of the counts and lists in the menu. Display only - Farm / Do not farm and the sheet stay as they are.
- Farming tips of the catalog in German, French, Spanish and Portuguese for every mount (new spreadsheets in those languages).
- New sheet “Dropped Mounts” (spreadsheet layout 7): a row with the date, the mount, the boss, the attempts and the chance over all attempts at that moment for each mount that drops; drops the addon 3.0.7 has remembered are added too. Existing spreadsheets get the sheet on the next start, and their Russian catalog texts are updated where you have not edited them.
- The catalog's Russian texts about raid skips and dungeon routes are rewritten the same way.
- Russian farming tips of the catalog are rewritten without English jargon (new spreadsheets and the addon's tooltips; a spreadsheet made earlier keeps its texts).
- The list for the addon tells which creature drops a mount you already have (addon 3.0.7 shows “already collected” on that rare).
- “Export to a Google spreadsheet…” in the tray menu (data on this computer): makes a new spreadsheet and copies your marks, “Farming” ticks and attempts into it. The file on the computer stays.
- “Attempts…” in the tray menu: correct the number of attempts for any mount.
- An unknown start option no longer starts the program as usual: it writes a line to the log and exits.
- “Data folder…” in the tray menu: keep the settings and the data in a folder of your choice (another drive, a synced folder). The files are copied there and the program restarts; the old ones stay.
- A number of attempts corrected in the game (addon 3.0.7) is written to the “Attempts” column.
- The list for the addon carries the mounts already collected, for its “Dropped” tab.
- The list for the addon now carries the rows a character does not farm, so that the addon 3.0.7 can turn them back on from the game.
- Anonymous statistics, only if you agree: on the first start the program asks once. If you say yes, it sends the author one short message a day (versions, language, where the data is kept, a rough number of characters, how often the addon's window, tabs and pins are used, a random installation number). No character names, realms or anything from your list. “What is sent…” in the tray menu shows the exact message; the tick next to it turns it off.
- Data on this computer: “Bring back the data of a day” in the tray menu lists the daily copies from the “backups” folder. Pick a day and the data becomes what it was then; the current data is kept next to the copies (before-restore).

## 2.10.1
- 88 more rare-monster mounts on the “Rare monsters” sheet, from Wrath of the Lich King to Midnight (13 of them a sure drop): drop chance, loot cooldown, and the zone and map point in the farming tip; names in all six languages. Sheets made earlier get the new rows at the end of that sheet by themselves.
- Rares the addon can't tell by name are told by the creature's number: the three Zandalari Warbringers (№1–№3, each with its own direhorn) and “Any rare: <zone>” rows of Midnight. Rows with several rares have “No cooldown”. Needs the addon 3.0.5.
- The drop chance on the rare sheet shows tenths (0.3%, not 0%).
- Data kept on this computer: a dated copy a day in the “backups” folder next to the data file, the last 7 are kept.
- A kill reaches the list sooner: the program notices the game writing the addon's file at once instead of checking every 5 seconds.
- Errors the program used to skip silently are now written to the log (once per run), so a bug report has something to show.
- Data on this computer: “Add new characters automatically” in the tray menu. Turn it off and a character you merely log in with no longer joins the list.
- A shorter log: the list of characters and “the collection already matches” are written when they change, not on every check.
- German, French, Spanish and Portuguese spreadsheets get the rare farming tips in their own language (they were English).
- Raid drops with the status “Current content” and “Farmable / needs content grouping” now go to the character's raid sheet and to “Remaining” too; sheets made earlier get these rows by themselves.
- Two more groups on the rare sheet: rares with a guaranteed drop (the Time-Lost Proto-Drake, Aeonaxx, Nok-Karosh, Gorok, Poundfist, Alani) and common mob farming in Battle for Azeroth zones (about 1 in 3000, every kill counts); plus any Forbidden Reach rare and any Theater of Pain champion.

## 2.10.0
- Achievement requirements, rares, chests, zones and general rows now come in all six languages too.
- The list for the addon carries names in all six languages, taken from the game's own tables, and every reward row of the sheet with its achievement, for the addon's “Achievements” tab.
- A character removed and added back gets this week's kills marked again on the next pass, without counting attempts twice. Before, their rows stayed “killed, waiting for an update” in the addon.
- Choosing “On this computer” with a spreadsheet already in place now asks whether to move its data over, so marks and “not farming” aren't lost. “Move from the spreadsheet…” also works over data already created here: the old data is kept next to it, and kills marked only here are marked in the copy again.
- The list for the addon carries English and Russian names of its mounts and bosses, so the addon can show them in its own language (needs the addon 3.0.4).
- The program no longer needs Google: new players start with the data in a file on this computer, with no sign-in and nothing to set up. It appears by itself as soon as the addon knows your characters, and the addon's window shows the list.
- A Google Sheet is still there as an option in the settings, and players who already have one stay on it. “Move from the spreadsheet…” copies an existing sheet to this computer without counting kills twice; the sheet stays in Google as it is.
- “Characters…” and “What to farm…” work with the data on this computer too. The menu, notifications and the “Characters…” window mention the spreadsheet only if there is one.
- With the data on this computer, new characters join by themselves when you log in on them, and their kills count from the start. A character you remove in “Characters…” stays removed until you tick them again.
- The list tells the addon which rows are achievements and rewards rather than boss kills, and where each row is in the Adventure Guide (needs the addon 3.0.4). The tray menu doesn't count achievements and rewards as left to kill.
- A spreadsheet with one character no longer gets a phantom character named after its “Attempts left” column.
- Every row sent to the addon carries its mount's ID, so achievements and guaranteed drops get an icon too (needs the addon 3.0.4).

## 2.9.2
- Raids with separate lockouts: on a Normal/Heroic/Mythic row a kill on one difficulty no longer closes the row. It becomes “Yes” when all three are killed; the killed ones are kept in a hidden “N/H/M” column.
- World boss mounts now reach the addon with their game ID: their icons show in its window, and a collected one leaves its lists.
- The weekly reset happens by itself: when a new game week has started and the sheet has not been reset yet, the program
  sets “No” for every character and marks this week's kills again — at the first update of the “Remaining” list, for
  example when you start the game. The “Weekly reset” button in the addon still works.
- Fewer requests to Google: one pass (send the kills, check the collection, update the list) loads the spreadsheet once
  instead of once per step, so sending kills with the list takes 3 reads instead of 6.
- A smaller list for the addon: SheetData.lua no longer carries the sheet and row of every line (about 15% of the file).
- Rare monsters have their own sheet: Ishak of the Four Winds moves from “World Bosses” to “Rare Monsters” by itself, with
  “Collected?” and “Attempts”; the sheet shows the last kill. A rare has its own cooldown from “Reset / frequency” (Ishak —
  until the daily reset), not the weekly reset. Needs the addon 3.0.3.

## 2.9.1
- The "Remaining" list and the attempt rows the program writes for the addon now carry the encounter IDs of each
  boss, so the addon 3.0.2 recognises a kill even when the game spells the boss differently from the sheet.
- The catalog spells Galleon as the Russian client does: «Галеон» (sheets made before keep «Галлеон»; both work).

## 2.9.0
- Attempts made before you installed the addon now count too. The game keeps kill statistics for every character
  (Achievements → Statistics); the addon 2.9.0 reads them for the bosses of the sheet's random-drop mounts each time a
  character logs in, and “Check against collection” (it also runs by itself after a login) raises “Attempts” to the
  sum over all characters — only upwards, so a bigger number typed by hand stays and kills counted already are not
  counted twice. Mounts you already have get it once, while their “Attempts” is still 0, so you can see what
  Invincible cost you (kills after it dropped are in that number too); after that their number stays. Each character adds its kills once it has logged in with the new
  addon. About 50 mounts have such a statistic; bosses without one of their own (Attumen, Anzu, Skadi, rares such as
  Ishak, trash in Ahn'Qiraj, Torghast…) keep counting from the addon's kills only.
- “Chance over all attempts” showed a fraction (0.0394) instead of 3.9% in rows the sheet's filter hid when 2.8 added
  the counter (collected mounts): the sheet gets the format again, cell by cell, on its own.
- The program needs the addon 2.9.0 for this and says so in the icon menu while an older addon is installed.

## 2.8.0
- Attempt counter: “Attempts” and “Chance over all attempts” next to “Drop chance” on the Raids, Dungeons and World
  Bosses sheets (existing spreadsheets get them on their own, counting from 0; a number typed by hand is continued).
  Every kill with a fitting difficulty of a boss whose mount is not collected yet adds one attempt, all characters
  together; mounts without a random chance (achievements, purchases, guaranteed) have no counter.
- In the game: after such a kill the chat says “<mount> could drop: attempt 37 · chance over all attempts 31%”
  (kills the program has not sent yet are counted too), and the boss tooltip — and the boss page of the Adventure
  Guide — shows the attempts and on how many characters the boss is still alive this week.
- The addon settings (right click) have “Bug report info…”: versions and state of the addon and the program as text to
  copy into a bug report, without character names, realm or spreadsheet.
- The program refreshes the “Remaining” list on its 30-minute schedule only while the game is running (and right when
  it starts), so it asks Google much less often; after sending kills it refreshes as before.
- Rares count too: killing a rare is not an encounter and leaves no lockout (Ishak of the Four Winds), so the addon
  records it when you loot its corpse (if its mount is on the World Bosses sheet and not collected yet) — with the
  attempt line in chat. A kill whose name the game hides is found in the lockouts a few seconds later and also gets
  its attempt line.
- When the CurseForge app updates the addon, it puts back an empty “Remaining” list (`SheetData.lua`); the
  program now notices that within seconds and writes the list again (before, it took up to 10 minutes).
- Test versions: icon menu → “Update to test versions (alpha, beta)” — the program then also offers GitHub
  pre-releases (tags like v2.8.0-alpha1) and updates to them like to a release; untick it to get only releases again.
  A test build shows its full number (2.8.0-alpha1) and moves on to the release with the same number when it is out.
- From now on the program and the addon are released separately, each with its own version: a program update no
  longer means an addon update in CurseForge, and the other way round. If one of them needs a newer other half, it
  says so: the icon menu (and one notification) “update the addon in CurseForge”, or a grey line in the addon window.

## 2.7.0
- The addon says, quietly, when the tray program is not running: a grey line at the bottom of its window (details on
  hover), one grey line in the Data Broker tooltip, and after the first kill of the session “the kill is remembered and
  goes to the sheet once the program starts” instead of the usual hint. Kills are recorded as always. While it runs,
  the program writes `Program.lua` into the addon folder once a minute; the game reads it at login and `/reload`.

## 2.6.0
- The program is also published on its own, as `MountSheetSync.exe` (the home page links to the latest one), and
  installs itself: started from Downloads, the desktop or an archive, it offers to copy itself to
  `%LOCALAPPDATA%\Programs\MountSheetSync` (no administrator rights), adds a Start menu shortcut and registers in
  Windows' “Installed apps”, where it can be uninstalled (with or without its settings). “No” runs it where it is and
  is remembered. `--install`, `--uninstall [--yes]` on the command line.
- The addon says where to get the program when it has nothing to show yet: in the empty “Remaining” tab (with the
  address in a box to copy) and in the `/mss left` reply.

## 2.5.0
- The program updates itself: once a day it looks for a new release on GitHub, says so in a notification and in
  the icon menu (“Update to version…”), and one click downloads it, checks its checksum, replaces the program and
  restarts it. An addon installed from the release archive is updated with it (from 2.5.0 the archive marks such an
  addon); an addon from CurseForge is left to the CurseForge app. “Check for updates” in the icon menu turns the check
  off; `--check-update` and `--update` on the command line.

## 2.4.0
- A new spreadsheet can be in any of the six languages: “Spreadsheet language” in “Create spreadsheet…”
  (`--sheet-lang` on the command line); by default the game's language, otherwise the program's. Sheet names,
  headers, “Yes”/“No”, statuses, drop-down lists, the summary and the formulas are in that language. Mount, boss
  and instance names come from the game when it runs in that language (the addon now also notes the Encounter
  Journal), English otherwise; farming tips and skip notes are in English for German, French, Spanish and
  Portuguese spreadsheets. Existing spreadsheets stay as they are.
- Kills are recognised by the encounter ID as well as by the boss name: a spreadsheet in one language works with a
  game client in another, and bosses the game names a little differently are found too.
- The addon's icon (minimap button, addon list, Data Broker) is now the horseshoe of the tray program.

## 2.3.1
- Google sign-in no longer stalls (and sometimes fails the first time) when the browser opens spare
  connections to the program: every connection is now read on its own.

## 2.3.0
- Addon in six languages (English, Russian, German, French, Spanish, Portuguese): the game language when known,
  English otherwise. Settings window (right-click the minimap/DataBroker/compartment icon, `/mss settings`):
  language, chat messages, minimap button. `/mss lang`.
- Tray program in the same six languages: the Windows language when known, English otherwise; switch in the
  icon menu → “Language”.
- The program says clearly when the addon is not installed, and shows a message instead of failing silently when
  something goes wrong in a window.
- Test hooks are no longer compiled into release builds.

## 2.2.0
- “Yes”/“No” in colour; existing spreadsheets are upgraded automatically.
- “Farming” column on character sheets, “What to farm…” window in the program, and right-click
  “Not farming on this character” in the addon's “Remaining” list.
- “Characters in the spreadsheet…”: add, change or remove characters and their sheets.

## 2.1.0
- Mounts are matched by their in-game ID; names as in the game.
- “Check against collection”: marks “Collected?” for mounts you already own and removes them from character sheets.
- More reliable Google sign-in (“Try again” page when file access was not granted).

## 2.0.0
- The program creates the spreadsheet itself (sign in with Google, `drive.file` access only).
- The addon remembers characters and the mount collection; new mounts are marked automatically.

## 1.x
- Addon + tray program + your own spreadsheet with the Apps Script `Code.gs`.
