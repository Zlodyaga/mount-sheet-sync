# Mount Sheet Sync — addon changelog

The addon and the Windows program are released separately; the program's changes are in CHANGELOG.md on GitHub.

## 3.3.0
- New players: the first window names a first target and shows the way there. It begins with Sartharion, whose mount always drops if you leave the three drakes alone; then come short raids of the old expansions, always one whose mount you do not have.
- Levels: the addon knows from which level a raid or a dungeon can be done alone. What it is too early for leaves the list of that character ("Level too low" at the end of the section), its numbers and the plan, and comes back when it has grown up; the table of all characters shows the level it needs. The addon works it out from the levels the game gives its creatures there.
- Search by name: a box to the right of the tabs on "Remaining", "All characters" and "Attempts". Part of a mount, a boss or a place is enough, in your language or in English. Bosses already killed, rows you do not farm and those it is too early for are found as well. Esc or closing the window brings the whole list back; your filters stay as they were.
- "Mounts I collect" in the settings: flying, ground, aquatic. Take "Ground" off, and mounts that cannot fly leave "Remaining", the table of all characters, "Attempts", "Achievements", "Plan", "Group", the map, the tooltips and the messages in chat, for all characters at once. The game itself says which mount can do what, so a mount that learns to fly in a patch comes back by itself. Attempts are counted as before, and a ground mount that drops is still noticed. A grey line at the end of the lists says what you do not collect and how many rows that is; a click opens the settings. The companion app and the spreadsheet still show everything.
- Holidays: four more mounts. Sun Festival's Painted Roc (Ahune) and Spring Butterfly (Apothecary Hummel) drop from a boss of the Dungeon Finder; Winterrrgl's Pine-Powered Candy Cane Contraption (Feast of Winter Veil) and Noble Flying Carpet (Noblegarden) come from the gift of a daily quest. At login the addon names the boss or the quest and says whether this character has done it today.
- The table of all characters explains its signs right above it: a dot is still to kill, a dash is killed, a cross is not farmed here.
- Names that do not fit end with a number, "Experiment 12-B, Blazing Drake +1", not in the middle of a word. "Remaining" says at the top that a click on the place shows the way, "Attempts" says at the bottom what "Total chance" means.
- Entering an old raid or dungeon on a difficulty where its mount cannot drop, the addon says which one is needed and how to change it. Special conditions are said too, such as no help from the Keepers for Mimiron's Head; an orange "!" before the name marks them in the lists.
- "Not available now: N", a quiet line at the end of the dungeons on "Remaining": mounts nobody can get today, with the reason in the tooltip. Those are the two hawkstriders of Magisters' Terrace and Windrunner Spire while their mythic mode is closed (they have left the season's keystones), and the Blue Drake of the Oculus above level 30 (the random heroic it needs is closed then). They are not in the week's number, in the plan or in the grid, and come back by themselves.
- "Killed: N", a line at the end of each section with the bosses already killed this week: when a friend needs help, Ctrl-click shows the way to the entrance. Off at first, the tick is in the settings, "Display".
- Conditions and farming tips checked against the game: Nightbane needs five crystals collected against the clock and then five minutes to the spirit of Medivh (the tip names the places); Aerial Unit R-21/X is not "always" but 20% for each player, and only in the hard mode - the tooltip says how to begin it. Its attempts are not counted: an ordinary fight looks the same to the addon.
- How often a dungeon opens again is the game's own rule now: heroic ones from Shadowlands on have no save and can be repeated at once, mythic ones of the season's keystones open every day. A keystone run is an attempt, but does not close the row: it has no save either.
- "Remaining": raids that need a group have a section of their own. A click on the place shows the way, without Ctrl. The tooltip tells the chance of one try, how often you can try and when again, and names difficulties in your language.
- "Plan": "Start" shows the way to the first place. Mounts that always drop are in the plan now: the drakes of Sartharion, the Bronze Drake.
- At the door of an old raid or dungeon: when the mount you need cannot drop on the chosen difficulty, a small window says so before you go in, and its button changes the difficulty. With both sizes or several difficulties it offers the one that gives the most of your mounts. Off in the settings, "Messages".
- "Plan": "Pause" keeps the time that is left until you press "Continue", for a break or a dungeon with friends. While the timer runs, the minutes left are on the button at the minimap: the last five in orange, grey on pause.
- "Plan": right-click a row to pin it - that run stays in the plan and the rest fits around it - or to skip it until the daily reset. "Remaining" and the spreadsheet stay as they are. A green button on top offers 10, 20 or 30 more minutes, the first of them that raises the chance, says what they would give and adds them with a click. "Not in the plan" at the bottom opens to show what was left out and why. A mount that has just dropped no longer keeps your other characters in the plan.
- The window opens faster the first time and after each kill: the lists of all characters are made ready beforehand, one character a frame, out of combat - and in half the time.
- When the companion app has not run for weeks and the log is full of kills it has not seen, choosing another character is about six times faster than before, and entering a raid twice as fast.
- A game patch that removes one thing the addon listens to no longer silences all the rest until an update; `/mss check` names what is gone.
- "History": your best and your worst luck, compared by the chance over all attempts, not by their number.
- "Dropped": a mount you bought or were given says "Acquired", with its day and character, and does not count as a drop - not for luck, "History" or the guild. The addon goes by the attempts and by how the item came into your bags; a right click on the row corrects it either way.
- Grand Black War Mammoth (Vault of Archavon) of the Alliance: its drop is on "Dropped" now, and the guild hears of it. Only the Horde's was known there.
- Rares of Arathi Highlands and Darkshore (10 mounts): their loot is once per warfront cycle for each character, not once a day as the addon used to say. It now asks the game whether the character you play has taken it; for the others it goes by what it saw last time, until there is a sign of a new cycle. Loot you had already taken in this cycle is no longer counted as an attempt, the tooltip says who holds the zone, and the two captains of Arathi are listed only for the side that can loot them.
- Five more mounts from rares of the Shadowlands: Lord of the Corpseflies, Mastercraft Gravewing, Forsworn Aquilon and Summer Wilderling in Korthia, Colossal Plaguespew Mawrat in Zereth Mortis. Each of the four in Korthia drops only to members of one covenant: the addon notes the covenant of your characters at login and lists the mount only for those who can get it. The ride on the Escaped Wilderling and a Rhuv whose corpse does not open count as attempts too. What drops in Korthia is an egg or an item that starts a quest: the addon says at once that the mount has dropped and what to do with it. Nobody has published these chances: 3% is an estimate, the tips say so.
- Joining a group whose raid or dungeon is half done: the bosses it had already killed are closed for the week, as before, but no longer counted as your attempts.
- A raid switched to another difficulty halfway, for example Dragon Soul to Heroic for the last boss: the bosses killed before the switch are not counted as attempts a second time. Nor are last week's saves that the game still shows in the second of the reset.
- Ready for patch 12.2: Soulfire Pegasus (Xal'atath, Mythic, The Worldcore) and Radiant Core Drake (Stenvarg, Thraegar's Stand) are built in and appear in the lists by themselves as soon as your game has them.
- "All characters": a boss that every character has already killed this week no longer vanishes from the grid until the reset. With "Show rows nobody farms" on it stays there in grey, a dash for everybody, and does not count.
- "Not farming" can be taken back where you set it: "Not farming: N", a quiet grey line at the end of the raids or the dungeons on "Remaining", opens the rows, a right click brings one back. Until now that was possible only in "All characters", which a player with one character does not have.
- A new week does not wait for the companion app: a list made before the weekly reset no longer shows last week's kills as done.
- A mount you have just learned leaves the lists of all your characters at once, also with the companion app.
- Old raids (10 and 25 players) have one lockout for all their difficulties: a boss killed on any of them closes his rows on the others until the reset (Invincible, Life-Binder's Handmaiden, the two drakes of Sartharion), and "Plan" goes to Sartharion once a week, not twice.
- Entering a raid whose boss this character has already killed this week no longer announces its mount in chat.
- With a kind hidden on "Remaining", the login line and the minimap tooltip said that a character called "Raids" was not in the list. Now they say what is hidden.
- "Plan": while the evening's clock runs, the plan and its green button follow the time that is left. "Guild" shows the goals of the character you play, never another one's. "History" starts a new week at the reset while it is open.
- "Plan": a place whose way the story or an introduction opens (Mechagon, Argus, Ny'alotha, the dungeons and raids of Battle for Azeroth and Shadowlands, Amirdrassil, the Throne of Thunder, the Stonecore and others) is planned only for a character who has already been there: a kill, or one visit. Until now it could send you where you cannot get in. The others are listed under "Not in the plan" with the reason; Raid Finder and the dungeon finder do not count, the game takes everybody there.
- The way to the Throne of Thunder and to Nalak goes through the portal: first to your faction's camp in the Townlong Steppes, and once you are on the Isle of Thunder, on to the entrance by itself. The pin used to stand on the isle, where you cannot fly.
- "Plan" of several characters begins with the one you are playing. It could come last, with one more login than needed.
- The header says how many bosses you have killed this week, not how many log records there are.
- One look for the whole window. What a section also has but does not need now is a grey line with an arrow at its end: "Not farming", "Earned" on "Achievements", "Collected earlier" on "Dropped". "Log" is a table. In "Plan" the result stands above the columns, characters have their class colour and mounts are purple as everywhere.
- "Achievements": a tick "Track" at the end of each row. The game then shows what is left to do in its own objective list on the right of the screen, up to ten achievements at once.
- "Achievements": the Timelost Saddle is one row, "Pick one of 10", with its mounts inside it and what each of them was the reward for. A mount collected in its season stands under that season's achievement.
- No empty cells: killed bosses on "Remaining" keep their place and attempts, "Log" shows where a world boss or a rare lives, and a dash stands where there is nothing to say.
- A button is red only when there is something to do: at the bottom when there are new marks for the companion app, "Mark" when a name is typed in, "Start" in the plan. Without the app the button at the bottom is always quiet: the game saves everything by itself when you leave.
- "Total chance" and "Per try": the two chances no longer have the same name.
- "Attempts": a dash instead of "0/5" where nobody can go for the boss - a mount from ordinary creatures of a raid, a boss none of your characters farms.
- Blue Drake drops from Malygos and in the Oculus: "Dropped" and the alert now take the attempts of the boss you have just killed, not of the other one.
- `/mss clear?` or `/mss clear help` shows the help instead of clearing the log. `/mss minimap on` and `off` do what they say.
- Rarity: the attempts at the Alliance's Grand Black War Mammoth are imported too. Once it is learned, its row leaves "Attempts" with the companion app as well.
- "Attempts" with the companion app: the number of characters who can still go no longer counts characters taken off the list and rows switched off in the game.
- `/mss add` refuses the second mark of the same boss also for a character taken off the list, for a dungeon you no longer farm and for a kind hidden on "Remaining": no extra attempt.
- Without the companion app: an attempt number you have corrected stays when an earlier mark by hand is taken back.
- Two mounts of one boss no longer swap places in the "All characters" grid.
- A mount out of the bank, the mail or the Black Market is announced as a drop only if this character has killed its boss within a day. Any kill in the last ten minutes used to be enough - and loot taken later than that was not announced at all.
- A boss marked by hand, then found in the game's saves: taking the mark back no longer takes the real kill out of the week's number and "History".
- A renamed character is called by the new name in "History" too.
- A boss whose name the game hides in the first of its two messages and tells in the second is no longer lost.
- Run times: hours outside the game are no longer part of a run left inside a raid, and a run broken off halfway is counted ten minutes after leaving, not at the next change of zone. A run you delete leaves "Min." at once.
- Dates are written in the order of your language: 12/28 in American English, 28/12 in European English, French, Spanish and Portuguese, 28.12 in German and Russian.
- "Guild": sharing switched off for all characters also takes back their searches for a group; in a big guild the messages of others cost far less. "Group" notices a raid that opens in the group finder while the tab is closed.
- "Group": the lists answer to the mouse. A group shows the game's own tooltip - the whole title, the comment, who is in it, which bosses are dead; a goal shows where it is, the chance and the level. A title the game has hidden is hidden here too.
- "Group": another page begins from the top of its list, and a goal opened from "Who is looking for a group" is shown in the list on the left. On "Help" the raids of an achievement are named in your language instead of "MSV / HoF / Terrace". The line of guild drops begins with the newest one.
- "Guild": your own search goes out at once instead of waiting up to 12 seconds behind an answer to somebody else, and two of your messages in a row no longer get lost.
- "Farming tips" in the settings works in the open window at once.
- Timewalking kills count as attempts for the mounts that drop there: Deathcharger's Reins, Swift White Hawkstrider, Blue Proto-Drake, Vitreous Stone Drake, Drake of the North Wind, Pureblood Fire Hawk, Flametalon of Alysrazor, Mimiron's Head. Raid Finder kills count where the mount drops there too: Abyss Worm, Antoran Charhound, Sanctum Gloomcharger - and the G.M.O.D., which in Raid Finder comes from Jaina, not from Mekkatorque (on normal, heroic and mythic it is his, as before). The weekly or daily row stays as it was: those saves are separate. The line at the entrance of Raid Finder and the Adventure Guide say so too.
- `/mss test` also tries the tooltips and the right-click menus of every tab, "Pin" and "Skip" of the plan (on a copy of your marks), the settings and the smaller windows, the pictures and the maps. `/mss check` says how much time the addon takes, as the game itself counts it.
- "Plan" uses up the time you give it: about one evening in ten had room for one more run. The raid you are standing in stays in the plan - no road to it, and only what is left of the run counts. A click on a run of another character also says who has to go there, and the list no longer blinks when you choose another time.
- "Dropped" with the companion app: a mount that dropped before 3.2.3 keeps its day, character and attempt. As soon as the app had taken it off the list it went to "Collected earlier". The tab also says how many mounts have dropped.
- The drop notice: a long name no longer runs into the attempts, and the second of two mounts waits for the first. A mount without a single attempt taken out of the bank or the mail shortly after a kill is no longer called a drop.
- Attempts from Rarity without the companion app: all the numbers are taken over. Only the last one of them stayed.
- A world boss or a rare marked by hand and then found in the game's own list of saves, killed or looted is one attempt, not two - also when you typed only a part of the name.
- Farming ordinary creatures (4 mounts): every kill is an attempt; until now only one in 15 minutes was. "Log" keeps them in one line, "x12". A rare of Harandar that has only one of the zone's two mounts no longer counts for both.
- A world boss looted twice in a week is one attempt. So is a raid boss you have killed again on the same difficulty, for a friend: its loot is once a week.
- A world boss killed before the game's language was changed is not counted a second time.
- The collection stays when the game has not loaded the mount journal yet at login; it is read again a little later. A mount the game still says nothing about after that stays collected. The same goes for the Adventure Guide: what the game leaves out this time stays from the last one.
- Entering a place whose difficulty the game does not name, the addon no longer promises a mount of one certain difficulty. A Raid Finder run for the G.M.O.D. is timed up to Jaina, who has it there, and counts in "Min.".
- Run times: a difficulty the game names late, or one switched inside before the first boss, goes with the run.
- Rares of the warfronts: the first loot counts even when the game says nothing about another rare.
- "All characters": Shift + mouse wheel over the table moves along the characters.
- World map: spawn points shared by several rares name all of them; on a map with entrances only, a click on the button shows or hides them at once.
- On a square minimap the button stays under the cursor while you drag it.
- "From Rarity" names the mounts it skips (two bosses, one number) with their numbers.
- "Left to collect" in the drop alert counts mounts, not rows. The preview of "Farm the same as" shows the difficulty and what is switched on.
- Lighter: the attempts of a long log with many rares are counted about a third faster, a long plan is put together in shorter steps.
- Without the companion program the tip of "Save marks" no longer speaks of it.
- A raid boss killed before the game's language was changed is not counted a second time, and a kill whose number the game hides in one of its two messages is one kill.
- A mark by hand of this week stays also when the log is full: the save the game shows later is not one more attempt.
- A collected mount keeps the number of the attempt that gave it when the companion app is no longer there.
- Run times: you entered on a difficulty without a mount and switched inside - the run is measured from the door, also after a `/reload`.
- A number of attempts set to nought no longer speaks of bonus rolls.
- The level-up message counts bosses, not mounts. `/mss left` prints exactly the rows it counts.
- "Achievements": with one mount left for the saddle its tip says too whether the saddle is earned and where to exchange it.
- "Who farms" with many characters can be scrolled. Freehold and The Underrot say "M/M+" instead of "M/CM".
- World map: entrances at the same spot are all named in one tip.
- A boss marked by hand and then found in the game's saves is one kill of the week, not two.
- Rares of the warfronts: the same rare again in one cycle is not one more attempt even while the game says nothing about its loot.
- The drop message to the group reaches everyone in a group of the dungeon finder also when you entered with friends.
- `/mss left` without the companion app no longer speaks of a spreadsheet and its date.
- /mss left names the difficulties in words; /mss list no longer shows a corrected number as a kill.
- "Attempts" is sorted by the total chance it shows. Rows with many tries at a small chance stood too high.
- Run times: minutes outside the game are not part of a run at all, and a run left before a `/reload` still ends by itself.
- "All characters": a rare says "killed today", a warfront rare that its loot of this cycle is taken, instead of "this week" for both. "Total" explains that it counts every difficulty.
- The attempts of the warfront rares: characters of the other faction are no longer among those who "still can". After a timewalking kill the chat no longer says that the raid is closed until the reset.
- Back with the companion app after a time without its list: a kill marked meanwhile is in the addon's number too. A number corrected in 3.2.4 or earlier stays when an older mark by hand is taken back.
- A renamed character keeps this week's kills on "Attempts" too.
- Rares of the warfronts: loot taken while the addon was off is no longer counted as an attempt when you loot the same rare again after logging in.
- "And N more" in `/mss left` is the number of rows left out. The line about the mounts of the raid you enter is also said to the second character that goes there within ten minutes.
- Way through a raid's entrance: a map pin you have set yourself meanwhile is not replaced by the addon's. A window you closed while the map was open stays closed.
- The guide said that "Min." sorts by the chance per minute; it sorts by the length of a run. Russian and Spanish texts address you the same way everywhere.
- The line about the mounts of the raid you are in is said once: not again after a `/reload` or at the border of two zones inside when you have been there for more than ten minutes.
- A mark by hand with a misspelt boss says so also for a character taken off the list and while the companion app has not given a list yet. Times under a minute are "1 min", not "0 min".
- "Log": after clearing marks the companion app has already seen, the button at the bottom no longer calls you to send them.
- A boss marked by hand and killed afterwards is one kill of the week as well, wherever the game saves it. Two bosses killed in the same second are two kills.
- Right after a loading screen the game may not tell when the week ends: kills the addon already has are not recorded a second time then.
- Raid Finder: the G.M.O.D. counts as an attempt also when the game gives the fight's number only in the second of its two messages. A run is timed when it hides the boss's name or number in one of them.
- What lies in your bags is known a few seconds after login, so a mount item that was there before is not announced as a drop.
- "Plan": a pinned run keeps only the bosses still alive, also those the companion app has already put into the table.
- "History" tells characters of the same name on two realms apart. Broken lines in the save file no longer stop it, nor the log.
- Your character taken off the list opens "All characters" instead of a list it no longer has. An attempt number over 100,000 cannot be saved.
- "Again in ..." on "Remaining" follows the clock while the window stays open.
- Adventure Guide: a boss whose name the game has not loaded yet no longer hides the mounts of the bosses after it.

## 3.2.4
- A character that logged in for the first time while the companion app was off is shown at once. Until now the lists had only the characters the app knew, and the new one was missing even while you played it.
- "Characters in the list" (`/mss chars`) shows everyone the addon remembers, also those the app does not have, and a tick brings them back.
- The last change of that list counts, made in the game or in the app (with the app 2.10.7).
- "Not farming" marks of a character the app has only now added go to the app.

## 3.2.3
- A new character no longer has to be set up row by row: a card above its "Left" list offers to farm the same raids and dungeons as another character, shows what will change and can be undone. For any other character: right-click its name on the left > "Farm the same as".
- One boss of a raid switched off as a whole can be switched on again at once. "Log" says "Farming again" for such marks instead of "Not farming".
- "Group" > "Guild": the form now says what it is for and what the guild will see, instead of "Sharing off". Your goals and the group search are ticked the first time; nothing is shown until you press "Show to the guild".
- "Guild": how long your search still runs is shown on the card, the eleventh goal is dimmed instead of silently refused, and empty pages explain what to do. Applying to a group as a member and listing a second group say what is wrong.
- "Plan" is made again without a character you have just removed from the list. If you removed the only one, "Remaining" says how to bring it back.
- "Remove from list" (right-click a character on the left) and `/mss forget <name>` now work with the companion app running too: the character disappears from the addon at once, its marks in the spreadsheet stay. `/mss chars` opens the list with ticks to bring it back. Characters you had unticked without the app are no longer brought back by it.
- `/mss forget`: a forgotten character that you had unticked before comes back at the next login, as the message says; without the companion app a namesake on another realm is no longer taken for the character you play; the open list of characters follows at once.
- New in the settings: "Optimization". One bar shows how much the addon does in combat, each choice makes it longer or shorter, and "Measure on this computer" puts a mark on it: past it the load may be noticeable. Three ready sets, or choose each function yourself. What is recorded does not depend on it.
- "Group" > "Guild": your choice is no longer forgotten at login. The next character finds the form filled in, and the tick "Turn on for my other characters in this guild too" makes it unnecessary. "Stop for all my characters" switches it off everywhere.
- 12 mounts you catch, feed or photograph instead of killing: Ivory Cloud Serpent, Elusive Quickhoof, Fabious, Sinrunner Blanchy, Springfur Alpaca, Frightened Kodo, Long-Forgotten Hippogryph, Voidtalon of the Dark Star, Sundancer, Darkmaul, Maelie the Wanderer, Echo of Aln'sharan. They are in "Rare monsters: 100% drop" with a tip on how to get them.
- N'Zoth's assaults: the tooltip of the Ivory Cloud Serpent and of five rares of the Vale and Uldum names the assault they need and says whether it is the one that is on now.
- "Group": a search above the list of goals, by mount, boss or raid, in your language or in English.
- "Group" > "All players" looks for groups by itself when you come back to the page, if the last answer is over a minute old. The game allows a search only on a click, so while the page stays open new groups come with "Refresh"; the line at the bottom says so.
- "Group": a goal clicked right after the common search shows its groups at once instead of "press Refresh", pressing "Refresh" twice no longer loses the answer, numbers on the left older than five minutes disappear, and only a group leader can apply.
- World map: rares with one known spawn point are shown too. Until now the addon's icon stood only on maps with 29 of the 101 rares; the Vale of N'Zoth, Maldraxxus, Revendreth and others had none. New: spawn points of the alpacas, the Elusive Quickhoof, the kodo, Fabious, Maelie and of three rares of Tanaan, the patrols of Ha-Li and Houndlord Ren, "Show all" in the list. A point of a mount you catch tells how, and which N'Zoth assault is on.
- Ctrl-click on a rare with several spawn points opens its map with the points already drawn. In Arathi each faction sees only its own of the two captains, and the map of Vashj'ir shows Poseidus.
- A boss marked by hand twice is counted once, and a boss that is already killed is no longer called unknown.
- The same for a boss you do not farm. "Refresh" in "Group" pressed again while the answer is on its way no longer loses it.
- Two characters of the same name on different realms no longer share "Not farming" marks when the addon goes on without the Windows program.
- Two characters of the same name on different realms no longer share kills in "All characters".
- "Plan" says that the time is up without reopening the window, and follows a change of the language at once.
- With the Windows program back and "The numbers differ" still open: a kill made meanwhile is not lost, and a number set by hand or taken from Rarity is taken as the answer.
- Attempts are counted more exactly: a world boss killed again in the same week is not one more attempt, a rare looted right after the daily reset is, and a bonus roll goes to the boss you have just killed.
- "Group" > "Guild": a guild member whose addon is newer (or whose clock is a little off) no longer disappears with all their searches.
- A renamed character no longer leaves its old name in the list, and a mount you bought or were given is not shown as dropped with zero attempts.
- Smaller things: `/mss forget` updates the open window, "Group" does not say "wait" beside an answer that has come, a refused guild invitation is not shown as sent, a row's tooltip folds when Alt is released, the Adventure Guide icon does not lose the other bosses when the game hides one name.
- The mount journal is read in small portions after login instead of all at once.
- The Windows program taken away for a while and started again: "Farming / Not farming" changed in the game meanwhile shows at once, not after a second `/reload`. Rows you changed only in the table stay as the table has them; for a row changed in both, the game's choice counts.
- The program removed together with its data and installed anew (2.10.6): the addon passes your "Not farming" marks to its new table.
- "Not farming" marks no longer disappear. An addon update empties the list the Windows program had written, and without the program running the addon forgot which bosses you do not farm. It keeps them itself now. Already lost? Start the program once and `/reload`: the marks come back from its list.
- "Group" no longer stutters while a search is open: the list was drawn anew at every change of any listed group, now at most once a second. The "Guild" and "Help" pages are not redrawn by the finder at all, and a forming raid no longer redraws them many times a second.
- The lists of all your characters are no longer rebuilt every minute, only when something has changed or a cooldown ends. "Again in ..." of an open window counts down, and a rare whose cooldown is over comes back by itself.
- `/mss perf` (off by default) writes how long the window took to open and on what, for reports about a slow first opening.

## 3.2.2
- The top left corner of the window is tidier: the tabs no longer cover the list of characters, the number stands only beside each name (not on the tab as well), "All characters" is set apart from the names, and the top line says who you are playing now.
- "Attempts": a click on "Min" sorts by the minutes shown, short runs first. It used to sort by chance per minute, which "Plan" now does better. An empty list after a filter says why it is empty and how to undo it.
- "Plan": "Chance per run" instead of "Chance" (in "Attempts" that word means the chance over all attempts), and the first line counts runs and mount attempts separately.
- "Group" > "Guild": "Joint run" / "Need help" is now chosen for each goal separately. "Need help" on one goal used to appear on all the others.
- Clearer words: "Log records this week", the two chat lines "at login" and "entering an instance", "You are looking for a group, goals: 2".

## 3.2.1
- Corrected drop chances of 23 mounts. Eight mounts from any rare of a Midnight zone (Cobalt Dragonhawk, Cerulean Hawkstrider, Amani Sharptalon and others) were counted at 1% per attempt; it is about 0.2%. Dungeon mounts such as Sharkbait and the Underrot Crawg are 0.5%, not 1%. Your attempts do not change, only the chance and the order in "Plan".
- If you use the Windows program, the chances in your list are corrected by the program 2.10.5.
- The description in the game's addon list no longer speaks of a Google spreadsheet only.

## 3.2.0
The addon now works fully without the Windows program (see 3.1.0 below), and the window has three new places: Plan, Group and History. "Group" and guild sharing are new and few players have used them yet - please report anything odd, `/mss test` makes a report to copy.

**Plan**
- Which old raids and dungeons to run now in 15, 30, 60 or 120 minutes, or with no limit, for this character or all of them. Each row is one stop with travel included; click it for directions. Until you have your own runs, the time is an estimate.
- Press "Start" and after every boss the plan fits into the time that is left, on your other characters too.
- It says what it leaves out: raids the story still keeps closed (click for the next step), world bosses, rares and current raids.

**Group**
- Goals where company helps: mount achievements, current mythic raids, world bosses and rares with several spawn points. Click a goal and the addon searches the game's premade groups; "Create group" opens the game's form with the right raid, or shows what to press if the game does not allow that.
- An achievement card lists what is still missing. The goals you marked come first.
- "Guild": optional sharing between guild members who have this addon. Off by default, enabled per character and guild; you choose what to share. See who looks for what, search for up to 10 goals at once (each search ends after two hours), whisper or invite.
- "Help": everything guildmates look for or need, also raids that are not on your own list.

**Dropped > History**
- Drops this week and in 30 days, measured farming time, records and totals by character. A recap of last week opens once after the reset (can be turned off) and can be copied for Discord.

**Remaining**
- Normal dungeons can be repeated as often as you like, so they have their own section "Repeatable" and are not part of the week's number.
- Heroic dungeons (Anzu, Kael'thas and others) come back every day. The addon used to hide them until the weekly reset.
- "Hide" is now "Show": a gold button means the kind is shown. The buttons are in the all-characters grid too, and while something is hidden the first line says so - a click brings everything back.
- The list of characters stands beside this tab only; every other tab uses the whole width.

**Also new**
- "?" in the top right corner walks you through the open tab step by step, on made-up characters. A new player sees a short note on the first opening.
- Settings are split into four sections: General, Display, Messages and Data.
- The tooltip in "Attempts" shows how rare such a dry streak is.
- `/mss test`: a live check in the game with a report to copy. It lists no group and sends no messages.

**Fixed**
- Run times are now recorded in every raid and dungeon. In most of them (Dragon Soul, Karazhan, old dungeons) nothing was measured.
- Marking a boss by hand in "Log": outside Russian most names were not recognised, though the addon said "marked". Now any name you see works, a typo is reported at once, and a right-click on the row takes a wrong mark back.
- "Clear log" made bosses killed this week available again. Now the last seven days stay.
- With a long kill log, a boss already killed this week could be counted a second time.
- Two manual marks in the same second could merge into one, and a kill in the same second as an attempt correction was missed.
- Less memory used after an evening of looting ordinary creatures.

## 3.1.0
- Without the program, alts that have not logged in since the weekly reset show their full list, with no "(?)" after the name.
- Switching to standalone mode now uses realm-specific character keys when importing farming exclusions.
- Manage standalone characters in Settings or with /mss chars. Right-click a name to hide it, or turn off automatic additions. Hidden characters still contribute to mount attempts.
- The standalone log keeps up to 400 counted entries without losing attempt totals. Resolve differences in bulk or postpone the choice until your next login.
- Track mounts, weekly progress, attempts and rewards without the Windows companion. Log in with each character to update progress.
- Use /mss mode auto, local or program to choose the data source. When reconnecting, choose which attempt counts to keep.

## 3.0.15
- The attempt count in the game no longer misses a kill made in the same second as the program's list, or with the clock set back: with the next version of the program it adds every kill the sheet has not got yet, never one it already has.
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
