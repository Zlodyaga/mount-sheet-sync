# Mount Sheet Sync — addon changelog

The addon and the Windows program are released separately; the program's changes are in CHANGELOG.md on GitHub.

## 3.2.0
- Test build: Group, Plan and History have been checked in automated tests only, not in the game yet. Please report anything odd. If the game does not let the addon search for groups, the buttons open the game's own Group Finder.
- New tab "Plan": which old raids and dungeons to run now in 15, 30, 60 or 120 minutes, or with no time limit, for this character or all of them. Each row is one stop with travel included; characters are played one after another. Until you have your own runs, the run time is an estimate (the tooltip says which it is). World bosses, rares and current raids are not planned. Click a row for directions.
- New tab "Group": mount achievements, current mythic raids and world bosses - the goals where a group helps. "All players" searches the game's premade groups as soon as you click a goal, on every difficulty; the first line looks for all raids and world bosses at once. "Create group" opens the game's form with the right raid chosen and gives you a ready title to paste (the game does not let addons fill it in).
- "Group > Guild": optional sharing between guild members who have this addon. Off by default, enabled per character and guild. The first line lists everybody who is looking, by goal, and you can search for up to 10 goals at once and say whether you want a joint run or need help. You choose what to share: goals, a two-hour group search, readiness to help, mounts dropped in the last 7 days and their attempt numbers. Other addons of your guild members can read this data. Your alts, kill history and play time are never sent.
- "?" in the top right corner walks you through the open tab step by step, on made-up characters. Every tab has its own guide; your own data is not touched.
- "Group" also lists rares with several spawn points, such as the Time-Lost Proto-Drake. The game has no section for them, so "Find by title" opens its Custom section and gives you the name to paste into the search box.
- New setting "Old mounts in the guild" (off by default): also look for company for old raids and dungeons in "Group > Guild".
- "Group": the goals you marked come first ("My goals"). An achievement card lists what is still missing, and a click opens it in the game's achievement window. One achievement that gives two mounts is one card.
- /mss test: a live check in the game. It opens every tab, walks through the guides and tries the group finder, then shows a report to copy. It lists no group and sends no messages.
- "Dropped > History": drops this week and in 30 days, measured farming time, records and totals by character.
- A recap of last week opens once after the reset (can be turned off in the settings). Its text can be copied for Discord; character names are left out unless you tick them.
- The tooltip in "Attempts" shows how rare such a dry streak is (an estimate from the drop chance).
- Run times are now recorded in every raid and dungeon. In most of them (Dragon Soul, Karazhan, old dungeons) the game gave the addon no boss list and nothing was measured.
- Fixed "Group": raids are shown by their full names instead of MSV or HoF, the icon stays when a row is selected, and "Open finder" and "Create group" open the game's window or say why they cannot.
- Fixed: with a long kill log, or after "Clear log", a boss already killed this week could be counted a second time.
- Fixed without the program: a kill made this week before installing the addon was counted twice, and the kill statistics of characters that log in later were not added to the attempts.
- Fixed: two manual marks or plan changes in the same second could merge into one, and a kill in the same second as an attempt correction was missed.
- Fixed "History": older drops are included when it starts, and removing a run can no longer make a week negative.
- Fixed "Group": the game's own group search no longer replaces the list in the addon; turning guild sharing off is remembered if you reload at once; sharing does not come back by itself after you leave and rejoin a guild; in large guilds newcomers get an answer.
- Fixed "Plan": a mythic mount disappeared from the plan once another boss of the same raid was dead on mythic (Sylvanas after The Nine, for example). The plan is also made again after the weekly reset.
- Fixed "Group": an application that was declined, cancelled or timed out still said "Applied"; now it shows the game's own answer.
- Fixed "History": a run on a difficulty the mount does not drop on no longer counts as farming time.
- Fixed guild sharing coming back by itself in one more case after leaving and rejoining a guild.
- Less memory used after an evening of looting ordinary creatures.
- Fixed "Group > Guild": a guildmate who logged in later or had just joined did not see your search, nor you theirs, until /reload.
- "Group > Guild > Who is looking": a "Refresh" button asks everybody for their searches again.
- "Create group" did nothing for players without an authenticator: the game forbids addons to fill in the form for them. Now the addon shows what to press.
- New page "Group > Help": everything guildmates look for or need, also raids that are not on your own list.
- "Invite" beside "Whisper": asks a guildmate into your group at once.
- A guildmate's search no longer vanishes after a minute while the game's guild list is out of date.
- Settings are split into four sections: General, Display, Messages and Data.
- Fixed /mss test: it found no goals of the current character and skipped the whole group finder part. It also waits for the Plan and reports how many stops it has.
- "Hide" on "Left" is now "Show": a gold button means the kind is shown, as everywhere else in the window. The buttons are in the all-characters grid too, and while something is hidden the first line of the list, the grid and the Plan says so - a click brings everything back.
- Fixed: raids or rares hidden from "Left" also vanished from "Group"; a manual mark of a boss of a hidden kind was reported as unknown; hidden raids could still appear in the grid as grey rows.
- "Plan" has a clock: press "Start" (or click a row for directions) and after every boss the plan fits into the time that is left, on your other characters too, instead of starting the 30 minutes anew.
- Guild searches: each one ends two hours after you started it; starting another no longer renews the older ones.
- A new player sees a short note on the first opening: what the list is and where to begin.
- "Plan" names the old raids the story still keeps closed (click for the next step) and says what else it leaves out.
- Fixed: pointing at a character on the left lit a yellow column on tabs without the table.
- The list of characters now stands beside "Left" only; every other tab uses the whole width. In "Group > All players" a button picks whose goals to show.
- Fixed "Dropped > History": a character with an older drop was listed twice (once in white); a long mount name was cut; a second scroll bar was left at the edge. While there is no average time per mount yet, the page says when it comes.
- Normal dungeons can be repeated as often as you like (Stratholme, The Stonecore, The Vortex Pinnacle), so they have their own section "Repeatable" at the bottom: they do not go grey after a kill and are not part of the week's number. "Plan" offers them again after a kill.
- Fixed: heroic dungeons (Anzu, Kael'thas and others) come back every day, but the addon hid them until the weekly reset.
- Fixed marking a boss by hand in "Log": outside Russian the addon did not recognise most names, even the ones its own window shows, and still said "marked". Now any name you see works, a typo is reported at once, and a right-click on the row takes a wrong mark back.
- Fixed "Clear log": bosses killed this week became available again. Now the last seven days stay.
- Fixed: turning guild sharing off, or no longer sharing your goals, erased the goals you had picked. "Happy to help" can now be unticked when it is the only thing you share.
- Without the program the list no longer shows an old "updated" date or "waiting for the update".
- The "?" guide and the hint of the difficulty column explain N, H, M, M+, 10 and 25, and the letters some bosses have in "All characters" instead of a circle.

## 3.1.0
- Without the program, alts that have not logged in since the weekly reset show their full list, with no "(?)" after the name.
- Switching to standalone mode now uses realm-specific character keys when importing farming exclusions.
- Manage standalone characters in Settings or with /mss chars. Right-click a name to hide it, or turn off automatic additions. Hidden characters still contribute to mount attempts.
- The standalone log keeps up to 400 counted entries without losing attempt totals. Resolve differences in bulk or postpone the choice until your next login.
- Track mounts, weekly progress, attempts and rewards without the Windows companion. Log in with each character to update progress.
- Use /mss mode auto, local or program to choose the data source. When reconnecting, choose which attempt counts to keep.

## 3.0.15
- The attempt count in the game no longer misses a kill made in the same second as the program's list, or with the clock set back: with the program 2.10.5 it adds every kill the sheet has not got yet, never one it already has.
- Two characters with the same name on different realms no longer share progress: a kill goes to the one with the realm in the sheet's name. Two bosses with the same name in different raids (Attumen in Karazhan and Return to Karazhan) are told apart by the encounter.
- Without the program, the empty "Remaining" tab now says what the addon already does on its own, when the list will appear, that a Google sheet is optional, and how to check the setup (/mss check).
- The tooltip of the "Chance" column says that the chance of each single attempt does not grow.

## 3.0.14
- The kill log no longer drops records the program has not read yet (more than 450 kills in one session, the program off for weeks, many alts): they stay up to 45 days, and if any are removed anyway, the chat says how many.
- The chance over all attempts no longer rounds to a false 100% or 0%: 99.5% stays 99.5%, very high is shown as >99.99%, very low as <0.1%, and from 99% on with hundredths.

## 3.0.13
- The drop notice comes as soon as the mount's item lands in your bags, not when you learn it. Learning it later doesn't notify again.
- Faster: the "Remaining" lists of all characters and the "All characters" grid are rebuilt about 3 times faster when rare mounts are in the list.
- "All characters": with "Show rows nobody farms" on, a boss already killed this week by everyone who farms it (the others don't farm it) is shown in grey as well, so you can right-click it and turn farming on for another character. Before, the row was hidden until the weekly reset.
- Faster: the attempts list (Attempts tab, the "Mount here" line, run timing) is counted about 15 times faster with many rare mounts, characters and journal records. Before, entering a dungeon or raid could freeze the game for about a tenth of a second, and with rares in the list this could happen again every minute. Nothing else changed: the numbers are the same.

## 3.0.12
- All characters grid: a boss killed this week by every character who farms it, while the others do not farm it, was shown as a row nobody farms (with that setting on). The characters who killed it had a cross like the ones who do not farm it, and the "Who farms" menu left them out. Now such a row is hidden like any other boss that is done for the week; after the reset it is back with everyone in the menu.

## 3.0.11
- A mount that dropped was not noticed: no "dropped on attempt N" line in chat, nothing on the Drops tab and no panel (since 3.0.7). By the time the game says a mount was learned, it already counts it as collected, and the addon looked for it only among uncollected mounts. Now it finds it. The "New mount" chat line was there all along.

## 3.0.10
- Game patch 12.1.7 (interface 120107). Nothing else changed: the addon uses none of the functions the patch removed, and it keeps creature GUIDs only for the current session, so the new GUIDs (stable within a session only) do not affect it.

## 3.0.9
- Run times: the Min column stayed empty although the row's tooltip had a time - right after entering, the game does not know the difficulty yet, and 3.0.8 kept that unknown difficulty, so the runs fitted no row. Such runs now count for any row, and the addon asks the game again a moment later (or takes the difficulty from the first boss fight). The "Mounts here" line waits for the difficulty too.

## 3.0.8
- Dropped tab: mounts are in groups like on Remaining - raids, dungeons, world bosses, rares - instead of one mixed list; newest first inside each group.
- World map: Alani, Huolon and Breezebiter have no known route, so the places where players saw them are shown as a faint cloud of dots - it shows where they fly without guessing a line.
- On entering a raid or dungeon, one chat line with its mounts from your list on this difficulty: “Mounts here: Invincible (The Lich King, 1%) - attempt 87”. Once per entering (a /reload or a quick exit and back stays quiet); a setting turns it off.
- /mss check: a self-check of everything the addon relies on in your game (mount journal, lockouts, statistics, holidays, Rarity, chat, map, events seen this session). The text is selected in a window - press Ctrl+C and send it to the author when something does not work.
- Run times: the average is per difficulty of the row - 25 heroic and 10 normal runs no longer mix; no runs of that difficulty yet - no estimate.

## 3.0.7
- Needs the program 2.10.2 or newer (correcting attempts, “Farming” for other characters and the mounts collected earlier come from it); with an older one the window asks to update it.
- Dropped tab: the character column is replaced by the chance over all attempts at the drop (as on the sheet); who got it is in the row tooltip.
- Remaining: Hide buttons (raids, dungeons, world bosses, rares) to see only what you want this week. Display only - Farm / Do not farm stays as it is.
- How long a run takes, from your own runs: from entering the instance to the last boss with a mount from the list. “~12 min a run (from 5)” in the row tooltip, a Min column on the Attempts tab (sorting by it: chance per minute); right-click a row > Runs: count a run in the average or delete it.
- Raids where a boss skip through another character's saved lockout is reported to work (ICC, Ulduar, the Nighthold, Battle of Dazar'alor, Tazavesh): one line about it in the row tooltip.
- When a mount from the list drops, one line can go to the group and/or guild chat — two settings, both off by default.
- Holiday mounts (the Headless Horseman, Coren Direbrew, Apothecary Hummel): while the holiday is on and a mount is missing, a line on login and in the head of “Remaining”.
- /mss rarity copies attempt counts from Rarity (or Rarity: Collector's Edition) where Rarity has more; it shows the list first, /mss rarity ok copies. The same as a From Rarity button on the Attempts tab; one chat line on login says when there is something to copy. On Dropped, mounts collected earlier get the attempt of the drop from Rarity where the sheet has none.
- World map: the same icon can also show the entrances of the raids and dungeons this character still has to do this week, with what is left in each (its own tick in the icon's list).
- On login, one chat line: how much this character has left this week and where to start (a setting turns it off).
- The head of “Remaining” says how long until the weekly reset.
- Farming tips in German, French, Spanish and Portuguese for every mount (before, only the rares had them; the rest were in English).
- Russian farming tips no longer mix in English words (“Mythic-only”, “Achievement-run”, boss and mount names): about a hundred tips are rewritten.
- A bonus roll after a world boss now counts as one more attempt for its mount, as Rarity does; the “Attempts” tab says how many of them were bonus rolls.
- World map: a small icon on the right shows the routes and spawn points of rares whose mount you do not have (routes: Time-Lost Proto-Drake, Fallen Charger; spawn points: Aeonaxx, Poseidus, the Mysterious Camel Figurine, the Zandalari Warbringers, the Draenor rares, Soundless, Konthrogz and single spots of a dozen more). Hover over a spawn point to see whose it is; the Pandaria map shows the Warbringers of all its zones. It is there only on a map that has such a rare; with several mounts on one map you pick which to show.
- Rares that share a name (the three Zandalari Warbringers) are told apart by the creature: the tooltip shows the mount of that very Warbringer, says “already collected” when you have it, and a kill no longer counts as an attempt for another Warbringer's mount.
- Row tooltips in the window are shorter: what the clicks do and the full list of characters show while Alt is held (the key — Alt, Shift, Ctrl or “always show everything” — is in the settings); “any difficulty” is no longer written.
- Ny'alotha's chain: the step “Return of the Black Prince” / “An Unwelcome Advisor” now has a pin — at the letter that starts it, in the port of Zuldazar or in Boralus Harbor.
- “All characters”: a boss a character has killed this week no longer turns into “not farming” once the program has saved the kill.
- World bosses now show their mount and your attempts in the unit tooltip, like rares do.
- Farming tips in the row tooltips: where the boss is, what you need to get in, how to farm faster. In the addon's language where there is a translation, in English otherwise. Can be turned off in the settings.
- The number of attempts can be corrected in the game: on the “Attempts” tab right-click a row, type the number, press Enter (needs the program 2.10.2).
- The “Dropped” tab also lists the mounts you collected before the addon kept track of drops, without a date (needs the program 2.10.2).
- The Vault of Archavon mammoth is listed for Alliance characters too: both factions get their own version from the same bosses.
- “Farming / not farming” can now be changed in the game, for any character of your account: on the “All characters” tab right-click a raid or dungeon row and tick or untick a character. A row you turned off can be turned back on the same way (needs the program 2.10.2). A new setting shows the rows nobody farms, in grey.
- The settings window is rebuilt in two columns with sections; the week reset, the journal clean-up and the report are together, and there is a button that shows an example of the mount drop notice.
- A notice when a mount from your list drops: a panel at the top of the screen strikes the mount out, left to right, the “left to collect” count goes down by one, and you see the attempt it dropped on. With its own two sounds. Two ticks in the settings turn the notice or its sound off; `/mss drop` shows a test one. A third tick keeps our notice silent while Rarity is enabled.
- A new tab, “Dropped”: the mounts from your list that have dropped since the addon was installed, with the attempt they dropped on, the day and the character.
- The game's addon list shows Mount Sheet Sync under “Collections”, next to other collection addons.
- A mount only one faction can get (“… [Horde]”) is no longer listed or counted for characters of the other faction. The addon learns a character's faction when you log in with it.
- The addon counts how often its window, tabs and pins are used (numbers only, kept for 7 days in its saved file). Nothing leaves your computer unless you agree to anonymous statistics in the tray program.
- Ny'alotha's chain starts even earlier: “Send the Fleet”, the way to Nazjatar. If a later quest of a chain is already done, the addon no longer sends you back to an earlier one.

## 3.0.6
- Routes through portals with Mapzeroth: when the Mapzeroth addon is installed, Ctrl + click hands it the pin (entrance, rare,
  world boss, the next quest of a gated entrance) and its navigator leads the way, through portals and flights too. Without
  Mapzeroth the pin works as before; on another continent the addon says once that Mapzeroth can lead there. A tick
  “Route through Mapzeroth” in the settings (on by default). Mapzeroth is an optional dependency.
- Ny'alotha's chain now starts where it really starts: “Essential Empowerment”, which Magni sends once you reach Nazjatar
  (without it the Titan Translocator in Silithus doesn't let you into the Chamber of Heart). “Harnessing the Power” then has
  a pin at that translocator.
- Quest, item and place names in the hints of gated entrances are the game's own in every language (they were English).

## 3.0.5
- Two new groups in “Remaining”: rare monsters with a guaranteed drop and common mob farming. They are not counted in what is left this week and are not in the “All characters” grid.
- Entrances closed by a story chain or a zone phase (Antorus on Argus, Ny'alotha, Amirdrassil, Tazavesh, Sepulcher of the First Ones, Liberation of Undermine, Manaforge Omega; notes for Operation: Mechagon, the Underrot and the road to the Sanctum of Domination): Ctrl + click first says what to do and leads to the chain's next quest (tracks it when it is in your log, otherwise pins where it is given); if the chain is not done on this character there is no pin to the entrance, and a second Ctrl + click pins it anyway. Access the whole account shares (the Emerald Dream) is remembered once any character has it.
- Ctrl + click on a rare monster's row pins where it appears; for a rare with several spawn points the map of its zone opens.
- A rare is also recognised by the creature's number: each of the three Zandalari Warbringers counts for its own direhorn, and any rare of a Midnight zone counts for that zone's mounts, even when its name is unknown. Needs the program 2.10.1.
- Ctrl + click pins the entrance of every raid and dungeon in the list on the map when the game shows no entrance icon (a character who has never been there, newer raids), not only of a few places.

## 3.0.4
- Achievement requirements, rare monsters, chests and zones follow the addon's language when it differs from the game's.
- Ctrl + click now also works where the game shows no entrance icon or has no map for the boss: Freehold, Operation: Mechagon, Return to Karazhan, the Stratholme service entrance and Dunegorger Kraulok get a map pin at the known spot.
- Achievements and rewards have a tab of their own instead of a group in “Remaining”, in four tables: raids, dungeons, Mythic+ and other. Every achievement with a mount you can still get is there, the raid “Glory of…” ones too; past Mythic+ seasons' mounts appear as the Timelost Saddle with this season's requirement as the game words it: the full name, the requirement as the game words it and the mount; what is earned turns grey and goes to the bottom. Left-click the achievement to open it in the game's achievements window, the mount to open the Mount Journal. Needs the program 2.10.0.
- Mount, boss and place names follow the addon's language in German, French, Spanish and Portuguese too, not only English and Russian.
- Ctrl + click on a raid whose entrance is inside another zone (Dragon Soul in the Caverns of Time) leads to the Caverns of Time in Tanaris, and once you are inside, on to the entrance by itself. If you pick another target meanwhile, the addon leaves it alone. Entrances are looked for on every map, and by name too, so more dungeons are found.
- The offline line at the bottom of the window stands out: a warning icon and bold orange text. The window sits on whole screen pixels, buttons, tabs and headings use the same plain font as the rest (the decorative one blurred in game), and the bottom line is a size larger, so the letters are crisper.
- All characters: a character who doesn't farm a row (no tick in “Farming”, or no such group) now gets a faint cross instead of the same dash as a kill this week. The row tooltip names who killed it this week and who doesn't farm it.
- Mount, boss and place names follow the addon's language, not the sheet's. In the game's language they come from the game itself; in another one from translations the program sends (English and Russian; other languages get English). Needs the program 2.10.0.
- Without a Google sheet the addon talks about the list: the button is “Save marks”, and no text mentions a sheet. With a sheet everything stays as it was, including “Send to sheet”.
- Achievements and rewards (Glory of the Hero, Keystone Master and the like) have a group of their own at the end of the table and no longer count as left to kill, because they aren't boss kills. Needs the program 2.10.0.
- Clicks on a row, all named in its tooltip. Left-click the boss: the raid or dungeon in the Adventure Guide. Left-click the mount: the game's Mount Journal. Ctrl + left-click: the way to the entrance, or a map pin at the entrance when the game can't track it; for a world boss, a pin where the game shows it. The window steps aside and comes back when the game's window closes.
- Mount icons on every row of “Remaining”, including achievements and guaranteed drops. Needs the program 2.10.0; with an older one those rows stay without an icon.
- With one character there is no “All characters” row: it opens straight on that character. The all-characters table shows rows and attempts side by side.
- The row tooltip stands beside the table, so it covers no rows. The boss column keeps just the boss; what follows it is in the tooltip.
- The difficulty column is short and readable: “N10”, “Torg.”, “Ach.” and the like, with the full text in the tooltip. No word in it is cut off in any language.
- The tooltip about the program no longer says that a Google Sheet is required.

## 3.0.3
- Raids with separate lockouts (Normal/Heroic/Mythic rows): each difficulty now counts on its own. The letters N H M show what is still left, in "Remaining" and in the all-characters table. Needs the program 2.9.2.
- A new look: the windows have their own dark style with gold accents, fonts (PT Sans, Philosopher) and round selectors.
- The window is wider (1060x600) and its lists are real tables: mount icons, columns for boss, difficulty, mount, attempts
  and chance, full names in the tooltip. Numbers no longer get cut off by a long name.
- "Attempts": click a column title to sort, filter by raids, dungeons, world bosses and rares, hide mounts without
  attempts, and see the chance as a bar.
- "All characters" is now the first row of the list on the left: a table with a column per character. With many
  characters the columns scroll; "All columns at once" in the settings shows them all without scrolling.
- "Mark by hand" and "Search saved instances" moved to the "Log" tab.
- “Rare monsters” is a group of its own in “Remaining” and “All characters”. A rare killed by this character shows when it can
  be tried again (Ishak — after the daily reset), and comes back by itself. Needs the program 2.9.2 for the new sheet.
- “Weekly reset” moved to the settings: the program 2.9.2 does it by itself.
- Rares (Ishak of the Four Winds and the like): the attempt no longer depends on what is targeted when the loot window
  opens. The addon remembers rares you targeted, hovered or saw a nameplate of, and a corpse whose name it did not know
  still counts if you open it again.

## 3.0.2
- Kills are now recognised by the game's encounter ID from the sheet's list, not only by the boss name: the game
  calls Galleon «Галеон» while the sheet said «Галлеон», so in the Russian client the attempt line in chat did not show
  (the sheet counted it). Needs the program 2.9.1 — the window says so while an older one runs.

## 3.0.1
- The separator dot “·” and the arrow “→” showed as a box in the Russian game client (its font has no such glyphs):
  they are now a plain “-” and “>”.

## 3.0.0
- The mount hint when you hover a unit is now only for rares (Ishak of the Four Winds and the like). Inside raids and
  dungeons the game hides NPC names from addons even before the pull, so on bosses it could not work; raid and
  dungeon bosses have the Adventure Guide icon instead. `/mss tip` writes to chat what the addon sees when you hover
  a unit — to check it in the game.
- Adventure Guide: the horseshoe icon is there already on the raid or dungeon page, before you pick a boss, with the
  mounts of all its bosses; on a raid without such mounts it goes away instead of keeping the previous raid's hint.
- New window. On the left — every character from the sheet in class colour with how much is left this week (a tick
  when everything is done); click one to see its “Remaining” list. The window now opens on “Remaining”.
- “All characters” tab: what is still to kill this week across all characters, one line per boss, with who still
  needs it (“Eira, Mirna, Kaelia and 12 more”; every name in the tooltip).
- “Attempts” tab: every uncollected mount with a drop chance — attempts and chance so far, most expected drops first;
  the tooltip says on how many characters the boss is still alive this week.
- Lighter with many characters: the lists only create frames for the rows you see and are rebuilt only when their
  data changes, so opening the window or switching tabs does not stutter even with 20+ characters and a full log.
- “No chat messages” and “Clear log” moved to the settings (the gear button in the window or right-click on the icon).

## 2.9.1
- Lighter: the boss tooltip remembers its answer per boss until something changes (a kill, a new mount, the weekly
  reset), so hovering a boss no longer re-reads the whole kill journal on every tooltip refresh (about 150× less work
  in a test with real data). The mount journal read after login no longer stores the source text of every mount —
  the program never used it, and it was half of the saved file — so that read takes about 5× less time.

## 2.9.0
- Attempts from before the addon: at login the addon reads the game's kill statistics (Achievements → Statistics) of the
  bosses whose mounts the sheet counts; the program 2.9.0 adds them up over all characters and raises “Attempts” in
  the sheet. Log in once with each character to bring in its kills.
- Boss hints are shorter and no longer cover the Adventure Guide: the boss page gets a small horseshoe icon under the
  tabs on the right (hidden on the Model tab), and its tooltip has the lines — “Not killed this week on 6 characters”, then per mount
  “12 attempts, chance 11%” (“no attempts yet” at 0). The boss tooltip in the world uses the same lines.

## 2.8.0
- Attempt counter (with the program's spreadsheet): after a kill that could drop a mount you still need, the chat says
  “<mount> could drop: attempt 37 · chance over all attempts 31%” (kills not sent yet are counted too).
- Boss tooltip and the boss page of the Adventure Guide: attempts, chance and on how many characters the boss is still
  alive this week.
- Rares count too (Ishak of the Four Winds): recorded when you loot the corpse, if its mount is on the World Bosses
  sheet and not collected yet. A kill whose name the game hides is found in the lockouts a few seconds later and also
  gets its attempt line.
- Settings (right click) → “Bug report info…”: versions and state as text to copy into a bug report (no character
  names, realm or spreadsheet).
- The program and the addon are now released separately: a grey line in the window says when the program needs a
  newer addon (or the addon a newer program).
