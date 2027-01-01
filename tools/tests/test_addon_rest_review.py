"""Просмотр остальных файлов аддона, 3.3.0: what is counted twice or lost - the import from Rarity, marks by hand, statistics half
loaded, /mss left, the log after "Clear", the line at the entrance for the next character, the window coming back uninvited.

    python3 test_addon_rest_review.py
"""
from addon_env import start
from window_helpers import Window

# without the program
env = start(with_sheet=False)
L, ns, check, ev = env.L, env.ns, env.check, env.L.eval
L.execute("""
ns, db = MSS_NS, MountSheetSyncDB
function row(boss) for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == boss then return m end end end
A, B = MountSheetSyncSheet.mounts[1].boss, nil
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss ~= A and not B then B = m.boss end end
plan = ns.RarityPlan
ns.RarityPlan = function() return { { entry = { raw = row(A) }, to = 999 }, { entry = { raw = row(B) }, to = 888 } }, {} end
ns.RarityImport(true)
ns.RarityPlan = plan
""")
check("without the program: every number taken over from Rarity stays, not only the last one", ev("row(A).n") == 999 and ev("row(B).n") == 888, (ev("row(A).n"), ev("row(B).n")))

L.execute("""
db.kills = {} db.week = nil
marked = ns.AddManual("Ша Злости")
one = row("Ша Злости").n
GetNumSavedWorldBosses = function() return 1 end
GetSavedWorldBossInfo = function() return "Sha of Anger", 1, MOCK.untilReset end
Fire("UPDATE_INSTANCE_INFO") RunTimers()
""")
check("a world boss marked by hand, then found in the game's lockouts: one attempt, one record", ev("marked") and ev("row('Ша Злости').n") == ev("one") and ev("#db.kills") == 1, (ev("row('Ша Злости').n"), ev("one"), ev("#db.kills")))
L.execute("""MOCK.inst = { name = "Кунь-Лай", type = "none", diff = 0, max = 0, id = 870 } Fire("BOSS_KILL", 691, "Ша Злости") RunTimers()""")
check("...and killed again in the same week: no attempt either", ev("row('Ша Злости').n") == ev("one"), ev("row('Ша Злости').n"))
L.execute("""GetNumSavedWorldBosses = function() return 2 end
GetSavedWorldBossInfo = function(i) return i == 1 and "Sha of Anger" or "Nalak", i, MOCK.untilReset end
Fire("UPDATE_INSTANCE_INFO") RunTimers()""")
check("...another boss of the lockouts is recorded as ever", ev("#db.kills") == 2 and ev("db.kills[2].boss") == "Nalak", ev("#db.kills"))

L.execute("""
key = ns.RememberCharacter()
ns.STATISTIC_IDS = { 11, 12 }
GetStatistic = function(id) return id end
ns.ScanStatistics(key)
GetStatistic = function(id) return id == 11 and 13 or "--" end
ns.ScanStatistics(key)
stats = db.chars[key].stats
""")
check("statistics that have come only in part: the new number is taken, the missing one keeps the old", ev("stats[11]") == 13 and ev("stats[12]") == 12, (ev("stats[11]"), ev("stats[12]")))
L.execute("C_DateAndTime.GetSecondsUntilDailyReset, daily = function() error('no') end, C_DateAndTime.GetSecondsUntilDailyReset local ok, got = pcall(ns.LockoutDay, 'party', 2, time()) day = ok and got C_DateAndTime.GetSecondsUntilDailyReset = daily")
check("the game does not tell the daily reset: no error", ev("day") == "", ev("day"))

# a rare marked by hand under a short name, then its loot
L.execute("""
db.kills = {}
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAILY end
DAILY = 6 * 3600
MOCK.inst = { name = "Вершина Кунь-Лай", type = "none", diff = 0, max = 0, id = 870 }
function wait(s) Advance(s) DAILY = DAILY - s if DAILY <= 0 then DAILY = DAILY + 86400 end end
corpse = 0
function loot(name)
  corpse = corpse + 1
  local guid = "Creature-0-1-870-1-157134-0000000" .. corpse
  local g, n = UnitGUID, UnitName
  UnitGUID = function(u) if u == "target" then return guid end return g(u) end
  UnitName = function(u) if u == "target" then return name end return n(u) end
  GetNumLootItems = function() return 1 end GetLootSourceInfo = function() return guid, 1 end
  Fire("LOOT_READY")
  UnitGUID, UnitName = g, n
end
R = "Исхак Повелитель Четырех Ветров"
was = row(R).n
hand = ns.AddManual("Исхак") by = row(R).n
wait(120) loot(R) soon = row(R).n
wait(1800) loot(R) later = row(R).n
wait(6 * 3600) loot(R) tomorrow = row(R).n
""")
check("a rare marked by hand under a short name, then its loot: one attempt", ev("hand") and ev("by - was") == 1 and ev("soon - was") == 1, (ev("hand"), ev("by - was"), ev("soon - was")))
check("...half an hour later too, the rare is daily; after the daily reset it is a new one", ev("later - was") == 1 and ev("tomorrow - was") == 2, (ev("later - was"), ev("tomorrow - was")))

# loot by the number of the creature
L.execute("""
db.kills = {}
function mount(id) for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == id then return m end end end
function corpseOf(npc, name)
  corpse = corpse + 1
  local guid = "Creature-0-1-870-1-" .. npc .. "-0000000" .. corpse
  local g, n = UnitGUID, UnitName
  UnitGUID = function(u) if u == "target" then return guid end return g(u) end
  UnitName = function(u) if u == "target" then return name end return n(u) end
  GetNumLootItems = function() return 1 end GetLootSourceInfo = function() return guid, 1 end
  Fire("LOOT_READY") UnitGUID, UnitName = g, n
end
function grew(id, fn) local was = mount(id).n fn() return mount(id).n - was end
mob = mount(1018).npcs[1]
mobs = grew(1018, function() for i = 1, 5 do corpseOf(mob) wait(30) end end)
written, said = #db.kills, ns.Describe(db.kills[#db.kills])
reloaded = grew(1018, function() ns.mobs = nil corpseOf(mob) wait(30) corpseOf(mob) end)
again = #db.kills
ns.mobs = nil
wait(1000)
first = grew(2708, function() corpseOf(246735, "Рар") end)
other = grew(2615, function() wait(1000) corpseOf(246735, "Рар") end)
both = grew(2615, function() wait(1000) corpseOf(248741, "Рар") end)
""")
check("five mobs of one kind in two minutes: five attempts in one record", ev("mobs") == 5 and ev("written") == 1 and "x5" in ev("said"), (ev("mobs"), ev("written"), ev("said")))
check("...after a /reload a new record, the old one may be with the program already", ev("reloaded") == 2 and ev("again") == 2, (ev("reloaded"), ev("again")))
check("two mounts from the rares of one zone: only the one this rare has", ev("first") == 1 and ev("other") == 0 and ev("both") == 1, (ev("first"), ev("other"), ev("both")))
L.execute("""
db.kills = {} wait(86400)
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss:find("Пузцилла") then two = m.id end end
byHand = grew(two, function() ns.AddManual("Пузцилла") end)
same = grew(two, function() wait(120) corpseOf(mount(two).npcs[1], "Пузцилла") end)
second = grew(two, function() wait(120) corpseOf(126199, "Вракс'тул") end)
sha = 0 for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == "Ша Злости" then sha = m.id end end
db.kills = {} wait(86400 * 8) MOCK.untilReset = 3 * 86400
killed = grew(sha, function() Fire("BOSS_KILL", 691, "Ша Злости") wait(10) corpseOf(60491, "Ша Злости") end)
killedAgain = grew(sha, function() wait(1800) Fire("BOSS_KILL", 691, "Ша Злости") wait(10) corpseOf(60491, "Ша Злости") end)
""")
check("two rares with one mount: the mark of one does not hide the loot of the other", ev("byHand") == 1 and ev("same") == 0 and ev("second") == 1, (ev("byHand"), ev("same"), ev("second")))
check("a world boss killed and looted twice in a week: one attempt", ev("killed") == 1 and ev("killedAgain") == 0, (ev("killed"), ev("killedAgain")))

# warfront rares are for one faction; a timewalking kill leaves the raid open
L.execute("""
db.kills = {}
db.chars = { ["Аа-Гордунни"] = { name = "Аа", realm = "Гордунни", guid = "Player-1-A", faction = "Alliance", classFile = "MAGE", level = 90 },
  ["Бб-Гордунни"] = { name = "Бб", realm = "Гордунни", guid = "Player-1-B", faction = "Horde", classFile = "MAGE", level = 90 } }
ns.rev = ns.rev + 1 ns.BuildStandalone()
sides, wrong = 0, 0
for _, e in ipairs(ns.GetAttemptsList()) do
  local rare = ns.FRONT_RARES[e.id or 0]
  if rare and (rare[3] == "Horde" or rare[3] == "Alliance") then sides = sides + 1 if e.left > 1 then wrong = wrong + 1 end end
end
local id = nil for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == 425 then id = m end end
local kill = { id = "K1", kind = "raid", boss = "Алисразор", encounterID = id and id.e and id.e[1], difficultyID = 33, char = "Аа", realm = "Гордунни", charKey = "Player-1-A", time = time(), weekEnd = ns.WeekEnd() }
MOCK.guid, MOCK.name, MOCK.realm = "Player-1-A", "Аа", "Гордунни" ns.rev = ns.rev + 1
walk = ns.NextTryAfter(id, kill)
kill.difficultyID = 15
""" + "normal = ns.NextTryAfter(id, kill) or 0")
check("warfront rares of one faction: the other one's characters are not among those who still can", ev("sides") > 0 and ev("wrong") == 0, (ev("sides"), ev("wrong")))
check("a timewalking kill leaves the raid open: no \"again in 3 days\"; a normal one closes it", ev("walk") is None and ev("normal") > 0, (ev("walk"), ev("normal")))

# the total chance orders the list, not attempts times chance
check("31 tries at 1 % are less than 3 at 10 %", ev("ns.ChanceRank({ n = 31, p = 0.01 }) < ns.ChanceRank({ n = 3, p = 0.1 })") and ev("ns.ChanceRank({ n = 0, p = 0.1 }) == 0"))
L.execute("""
ORDER = true local list = ns.GetAttemptsList()
for i = 2, #list do ORDER = ORDER and 1 - (1 - list[i - 1].p) ^ list[i - 1].n >= 1 - (1 - list[i].p) ^ list[i].n - 1e-12 end
""")
check("...so stand the rows of \"Attempts\"", ev("ORDER"))

# a run: the time outside the game is not in it, and it ends by itself after a /reload in the city
L.execute("""
db.journal = { instances = { { id = 758, name = "ЦЛК", raid = true, map = 631 } }, encounters = { { id = 1106, j = 1636, name = "Король-лич", i = 758 }, { id = 1101, j = 1637, name = "Другой", i = 758 } } }
db.runs, db.runOpen = nil, nil
MountSheetSyncSheet.mounts = { { kind = "raid", mount = "Непобедимый", boss = "Король-лич", names = { "король-лич" }, d = { 6 }, e = { 1106 }, je = 1636, im = 631, n = 3, p = 0.01, id = 999363 },
  { kind = "raid", mount = "Второй", boss = "Другой", names = { "другой" }, d = { 6 }, e = { 1101 }, je = 1637, im = 631, n = 3, p = 0.01, id = 999364 } }
ns.rev = ns.rev + 1
function In() MOCK.inst = { name = "ЦЛК", type = "raid", diff = 6, max = 25, id = 631 } ns.RunsOnZone() end
function Out() MOCK.inst = { name = "Даларан", type = "none", diff = 0, max = 0, id = 1 } ns.RunsOnZone() end
In() Advance(120) ns.RunsOnLogout() Advance(480) In() Advance(60) ns.RunsOnKill(1101, 6, "Другой") Advance(60) ns.RunsOnKill(1106, 6, "Король-лич")
one = ns.Runs(758) and ns.Runs(758)[1].secs
db.runs = nil
In() Advance(120) Out() Advance(180) In() Advance(60) ns.RunsOnKill(1101, 6, "Другой") Advance(60) ns.RunsOnKill(1106, 6, "Король-лич")
two = ns.Runs(758) and ns.Runs(758)[1].secs
db.runs = nil
In() Advance(300) ns.RunsOnKill(1101, 6, "Другой") Out() Advance(120) ns.RunsOnLogout()
db.runOpen.left = db.runOpen.left - 1   -- the /reload took the timer with it: this one nobody waits for
local after = C_Timer.After
C_Timer.After = function(s, fn) DELAY, CLOSE = s, fn end
Out() C_Timer.After = after
early = ns.Runs(758)
Advance(DELAY or 0) if CLOSE then CLOSE() end
local fin = ns.Runs(758)
db.runs, db.runOpen = nil, nil
In() Advance(120) Out() Advance(30) ns.RunsOnLogout() Advance(300) In() Advance(60) ns.RunsOnKill(1101, 6, "Другой") Advance(60) ns.RunsOnKill(1106, 6, "Король-лич")
four = ns.Runs(758) and ns.Runs(758)[1].secs
db.runs = nil
In() Advance(120) ns.RunsOnKill(1101, 6, "Другой") Out() Advance(90) MOCK.untilReset = 7 * 86400 In() Advance(60) ns.RunsOnKill(1101, 6, "Другой") Advance(60) ns.RunsOnKill(1106, 6, "Король-лич")
five = #ns.Runs(758) .. " " .. ns.Runs(758)[1].secs .. " " .. ns.Runs(758)[2].secs
db.runs = { ["758"] = fin }
three = ns.Runs(758) and ns.Runs(758)[1].secs
""")
check("a run with eight minutes outside the game: four minutes, not twelve", ev("one") == 240, ev("one"))
check("...also when the player left the raid first and the game after it", ev("four") == 270, ev("four"))
check("...a raid entered again after the weekly reset is another run", ev("five") == "2 120 120", ev("five"))
check("...a way out of the raid and back is a part of it", ev("two") == 420, ev("two"))
check("a /reload in the city after an unfinished run: it still ends by itself, ten minutes after leaving", ev("early") is None and ev("three") == 300 and ev("DELAY") == 480, (ev("three"), ev("DELAY")))

# the program chosen, its list not there
env2 = start(with_sheet=False, before='MountSheetSyncDB={mode="program"}')
check("the program's mode without its list: a mark by hand is written", env2.L.eval('MSS_NS.AddManual("Ша Злости")') is True and env2.L.eval("#MountSheetSyncDB.kills") == 1)

# back with the program, its number and ours differ, the question is put off: a mark made and taken back leaves neither
env3 = start(with_sheet=False)
UNDO = env3.L.execute("""
local ns, db, row = MSS_NS, MountSheetSyncDB, nil
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == "Ша Злости" then row = m end end
local copy = {} for k, v in pairs(row) do copy[k] = v end
local sheet = { generated = time(), seen = {}, chars = MountSheetSyncSheet.chars, mounts = { copy }, known = MountSheetSyncSheet.known }
ns.SetAttempts(row, 20)
db.mode = "auto" MountSheetSyncSheet = sheet ns.StartMode() ns.DeferCounts()
local out = { ns.differences[1].ours }
Advance(10) ns.AddManual("Ша Злости") out[2] = ns.differences[1].ours out[3] = ns.differences[1].theirs
ns.Journal.Forget(db.kills[#db.kills]) out[4] = ns.differences[1].ours out[5] = ns.differences[1].theirs
local corpse = 0
local function loot(npc) corpse = corpse + 1 GetNumLootItems = function() return 1 end GetLootSourceInfo = function() return "Creature-0-1-870-1-" .. npc .. "-0000000" .. corpse, 1 end Fire("LOOT_READY") Advance(5) end
local mob for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == 1018 then mob = m end end
if not mob then for _, m in ipairs(ns.CATALOG.mounts) do if m.id == 1018 then mob = {} for k, v in pairs(m) do mob[k] = v end mob.n = 7 sheet.mounts[2] = mob end end end
for i = 1, 3 do loot(mob.npcs[1]) end
OURS = 0 for k, n in pairs(db.standalone.attempts) do if tostring(k):find("1018", 1, true) then OURS = n end end
db.mode = "local" ns.StartMode()
for _, e in ipairs(ns.GetAttemptsList()) do if e.raw.boss == "Ша Злости" then out[6] = e.n end end
return table.concat(out, " ")
""")
check("three mobs killed while the numbers are being compared: three in ours", env3.g.OURS == 3, env3.g.OURS)
check("a mark taken back while the two numbers are being compared: ours goes back too", UNDO == "20 21 1 20 0 20", UNDO)

# several sessions: the program's mode without its list in between; a number corrected before 3.3.0 (no time kept)
env4 = start(with_sheet=False)
BACK, OLD = env4.L.execute("""
local ns, db, row = MSS_NS, MountSheetSyncDB, nil
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == "Ша Злости" then row = m end end
local copy = {} for k, v in pairs(row) do copy[k] = v end
local sheet = { generated = time(), seen = {}, chars = MountSheetSyncSheet.chars, mounts = { copy }, known = MountSheetSyncSheet.known }
local function num() for _, e in ipairs(ns.GetAttemptsList()) do if e.raw.boss == "Ша Злости" then return e.n end end end
Advance(5) ns.AddManual("Ша Злости") Advance(5) ns.SetAttempts(row, 20)
for k in pairs(db.standalone.edited) do db.standalone.edited[k] = true end   -- as 3.2.4 wrote it
Advance(60) ns.StartMode()
ns.Journal.Forget(db.kills[#db.kills]) local old = num()
db.mode = "program" ns.programSheet = nil MountSheetSyncSheet = nil ns.StartMode()
Advance(60) local marked = ns.AddManual("Ша Злости")
MountSheetSyncSheet = sheet ns.StartMode()
return tostring(marked) .. " " .. ns.differences[1].ours .. " " .. ns.differences[1].theirs, old
""")
check("a kill marked in the program's mode while its list was not there: in our number when it is back", BACK == "true 21 1", BACK)
check("a number corrected before 3.3.0, then an older mark taken back: the number stays", OLD == 20, OLD)

# with the program
alone, env = env, start()
L, ns, ev = env.L, env.ns, env.L.eval
L.execute("""
ns, db, S = MSS_NS, MountSheetSyncDB, MSS_NS.UI.state
lines = {}
local add = DEFAULT_CHAT_FRAME.AddMessage
DEFAULT_CHAT_FRAME.AddMessage = function(self, t, ...) lines[#lines + 1] = t return add(self, t, ...) end
local real, items = ns.GetRemaining, {}
for i = 1, 40 do items[i] = { item = { kind = "raid", boss = "Босс " .. i, mount = "Маунт", diff = "Heroic 25", place = "Рейд" } } end
ns.GetRemaining = function() return { state = "ok", name = "Эйра", left = 99, total = 99, items = items } end
ns.PrintRemaining()
ns.GetRemaining = real
last = lines[#lines] first = lines[#lines - 25]
""")
check("/mss left: \"and N more\" counts the lines, not the kills of the week", "15" in ev("last"), ev("last"))
check("...and the difficulty in the language of the addon", ns.DiffText("Heroic 25") in ev("first") and "Heroic" not in ev("first"), ev("first"))

L.execute("""
db.kills = {} ns.Journal.Attach(db)
MountSheetSyncSheet.seen = {}
for i = 1, 5 do db.kills[i] = { id = "OLD" .. i, kind = "raid", boss = "Босс", char = "Эйра", time = MOCK.now - 9 * 86400 } MountSheetSyncSheet.seen["OLD" .. i] = true end
ns.Journal.Attach(db)
quiet = ns.Journal.Unsent()
gone = ns.Journal.Clear()
""")
check("the log cleared of what the program has already seen: nothing to send", ev("quiet") is False and ev("gone") == 5 and ev("ns.Journal.Unsent()") is False, (ev("quiet"), ev("gone"), ev("ns.Journal.Unsent()")))
L.execute("""ns.Journal.Add({ id = "NEW", kind = "raid", boss = "Босс", char = "Эйра", time = MOCK.now })
db.kills[#db.kills + 1] = nil waiting = ns.Journal.Unsent() ns.Journal.Clear()""")
check("...a new record is still waiting after it", ev("waiting") and ev("ns.Journal.Unsent()"))

# the line at the entrance
L.execute("""
db.journal = { instances = { { id = 758, name = "ЦЛК", raid = true, map = 631 } }, encounters = { { id = 1106, j = 1636, name = "Король-лич", i = 758 } } }
MountSheetSyncSheet.mounts = { { kind = "raid", mount = "Непобедимый", boss = "Король-лич", names = { "король-лич" }, d = { 6 }, e = { 1106 }, je = 1636, im = 631, n = 3, p = 0.01, id = 999363 } }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
ns.rev = ns.rev + 1
function Said() local n = 0 for _, t in ipairs(lines) do if t:find("Здесь маунт", 1, true) then n = n + 1 end end return n end
function Go(id) MOCK.inst = id and { name = "ЦЛК", type = "raid", diff = 6, max = 25, id = id } or { name = "Город", type = "none", diff = 0, max = 0, id = 1 } Fire("PLAYER_ENTERING_WORLD") RunTimers() end
lines = {} Go(631) a = Said() Go(nil) Advance(60) Go(631) b = Said()
Go(nil) Advance(60)
MOCK.guid = "Player-1-0000BBBB" MOCK.name = "Элтара"
Go(631) c = Said()
""")
check("the line at the entrance: once for this character", ev("a") == 1 and ev("b") == 1, (ev("a"), ev("b")))
check("...and again for the next one, though it came within ten minutes", ev("c") == 2, ev("c"))

# the window and the game's windows
L.execute("""
AchievementFrame = CreateFrame("Frame", "AchievementFrame") AchievementFrame:Hide()
AchievementFrame_ToggleAchievementFrame = function() AchievementFrame:Show() end
AchievementFrame_SelectAchievement = function() end
if not S.frame or not S.frame:IsShown() then ns.UI.Toggle() end
ns.UI.private.ShowAchievement(1) aside = S.frame:IsShown()
AchievementFrame:Hide() back = S.frame:IsShown()
ns.UI.private.ShowAchievement(1)
ns.UI.Toggle() ns.UI.Toggle()   -- opened by the player and closed again
AchievementFrame:Hide() uninvited = S.frame:IsShown()
""")
check("the window steps aside for the achievements and comes back after them", not ev("aside") and ev("back"))
check("...opened and closed by the player meanwhile, it stays closed", not ev("uninvited"))

L.execute("""
ns.UI.Toggle() ns.UI.SelectTab(1) RunTimers()
held = setmetatable({ ns.GetRemaining() }, { __mode = "v" })
ns.UI.Toggle() ns.rev = ns.rev + 1 ns.GetAllRemaining() ns.GetRemaining()
collectgarbage() collectgarbage()
""")
check("the list on the screen is kept while it is shown: a new one cannot get its address and pass for it", ev("held[1] ~= nil"))

# the open log follows the mobs added to its last record
L.execute("""
if not S.frame:IsShown() then ns.UI.Toggle() end
db.kills = { { id = "D-x-1-1", kind = "world", boss = "Обычные мобы: Друствар", char = "Эйра", realm = MOCK.realm, charKey = MOCK.guid, time = MOCK.now, weekEnd = ns.WeekEnd() } }
ns.Journal.Attach(db) ns.mobs = db.kills[1]
for i, key in pairs(ns.UI.private.TAB_KEYS) do if key == "log" then ns.UI.SelectTab(i) end end
RunTimers() before = S.shownList
ns.AnotherMob(MOCK.guid, "Обычные мобы: Друствар", MOCK.now + 5) RunTimers() ns.UI.Refresh()
after = S.shownList
""")
check("one more mob: the open log is drawn anew", ev("before ~= after and before:find('^log') ~= nil"), (ev("before"), ev("after")))

# renamed after the kill: "Attempts" and "Remaining" agree on who has been there
L.execute("""
local ch = MountSheetSyncSheet.chars[1]
MOCK.guid, MOCK.name = "Player-1-0000CCCC", "Прежний"
db.chars["Прежний-" .. MOCK.realm] = { name = "Прежний", realm = MOCK.realm, guid = MOCK.guid, classFile = "MAGE", level = 90 }
MountSheetSyncSheet.mounts = { { kind = "raid", mount = "Непобедимый", boss = "Король-лич", diff = "Heroic 25", names = { "король-лич" }, d = { 6 }, e = { 1106 }, n = 3, p = 0.01, id = 999363 } }
MountSheetSyncSheet.chars = { { name = "Новый", keys = { ns.Norm("Новый") }, off = {}, items = { { kind = "raid", mount = "Непобедимый", boss = "Король-лич", diff = "Heroic 25", names = { "король-лич" }, d = { 6 }, e = { 1106 }, id = 999363 } } } }
db.kills = { { id = "K1", kind = "raid", boss = "Король-лич", encounterID = 1106, difficultyID = 6, char = "Прежний", realm = MOCK.realm, charKey = MOCK.guid, time = MOCK.now - 60, weekEnd = ns.WeekEnd() } }
ns.Journal.Attach(db)
MOCK.name = "Новый" ns.RememberCharacter()
MountSheetSyncSheet._charKeys, MountSheetSyncSheet._byGuid = nil, nil
ns.rev = ns.rev + 1
remaining, tries = ns.GetRemaining().left, ns.GetAttemptsList()[1].left
""")
check("a character renamed after the kill: killed on \"Remaining\" and on \"Attempts\"", ev("remaining") == 0 and ev("tries") == 0, (ev("remaining"), ev("tries")))

# the grid: a rare comes back tomorrow, a warfront rare with the next cycle
L.execute("""
local daily = { kind = "rare", boss = "Рар дня", mount = "А", diff = "", every = "daily", id = 999001 }
local front = { kind = "rare", boss = "Рар фронта", mount = "Б", diff = "", every = "daily", id = 999002 }
db.showOff = true
local view = ns.UI.private.GridView({ { kind = "rare", item = daily, names = {}, total = 0, idle = true, done = { ["Новый"] = true } }, { kind = "rare", item = front, names = {}, total = 0, idle = true, done = { ["Новый"] = "front" } } },
  { { name = "Новый", key = MOCK.guid, r = { state = "ok", items = {}, left = 0, total = 0 } } })
TIP = {}
for _, r in ipairs(view.list) do if r.gridItem then TIP[#TIP + 1] = table.concat(r.tip, "|") end end
""")
check("the grid: a rare killed today is not \"killed this week\"", ns.UI is not None and "Убит сегодня: Новый" in (ev("TIP[1]") or ""), ev("TIP[1]"))
check("...the loot of a warfront rare is taken for the cycle", "цикла фронта взята: Новый" in (ev("TIP[2]") or ""), ev("TIP[2]"))

# two steps to an entrance (Dragon Soul): the player's own pin wins
L.execute("""
Enum = { UIMapType = { Zone = 3 }, SuperTrackingMapPinType = { AreaPOI = 0 } }
HERE, PIN, POI, MOVED = 1, nil, nil, 0
local info = { [75] = { mapID = 75, name = "Пещеры Времени", parentMapID = 71, mapType = 5 }, [71] = { mapID = 71, name = "Танарис", parentMapID = 12, mapType = 3 }, [12] = { mapID = 12, name = "Калимдор", parentMapID = 947, mapType = 2 } }
C_Map = { GetMapInfo = function(m) return info[m] end, GetBestMapForUnit = function() return HERE end, CanSetUserWaypointOnMap = function() return true end,
  GetMapChildrenInfo = function() return { { mapID = 75 } } end, GetMapRectOnMap = function() return 0.6, 0.7, 0.4, 0.5 end, GetMapLinksForMap = function() return {} end,
  SetUserWaypoint = function(p) PIN = p end, GetUserWaypoint = function() return PIN end }
C_EncounterJournal = { GetDungeonEntrancesForMap = function(m) return m == 75 and { { journalInstanceID = 187, areaPoiID = 99, position = { x = 0.5, y = 0.5 } } } or {} end }
C_SuperTrack = { SetSuperTrackedMapPin = function(_, id) POI = id end, GetSuperTrackedMapPin = function() return 0, POI end, SetSuperTrackedUserWaypoint = function() end,
  IsSuperTrackingAnything = function() return true end, IsSuperTrackingUserWaypoint = function() return true end }
UiMapPoint = { CreateFromCoordinates = function(map, x, y) return { uiMapID = map, position = { x = x, y = y } } end }
function Way() POI, HERE = nil, 1 ns.UI.private.ShowRoute({ instance = 187, placeName = "Душа Дракона" }) return PIN and PIN.uiMapID end
""")
first = ev("Way()")
L.execute("HERE = 75 RunTimers() Advance(3) RunTimers()")
check("the way in two steps: the pin at the cave, inside it the entrance", first == 71 and ev("POI") == 99, (first, ev("POI")))
L.execute("Way() PIN = UiMapPoint.CreateFromCoordinates(85, 0.4, 0.4) HERE = 75 RunTimers() Advance(3) RunTimers()")
check("...the player has put a pin of their own elsewhere: it is not replaced", ev("POI") is None and ev("PIN.uiMapID") == 85, (ev("POI"), ev("PIN.uiMapID")))
# the game hides the coordinates for a while (a fight): the next look still comes
L.execute("""Way() local own = PIN PIN = { uiMapID = 71, position = { x = SECRET, y = SECRET } }
HIDDEN = pcall(function() RunTimers() Advance(3) RunTimers() end) PIN = own HERE = 75 Advance(3) RunTimers() Advance(3) RunTimers()""")
check("...a pin with hidden coordinates does not stop the second step", ev("HIDDEN") is True and ev("POI") == 99, (ev("HIDDEN"), ev("POI")))
# «Plan»: names that do not fit turn into a number, and the number itself is never what gets cut
L.execute(r"""
if not ns.UI.state.frame then ns.UI.Toggle() ns.UI.Toggle() end
function plain(s) return (s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
function wide(s) local n = 0 for _ in s:gmatch("[%z\1-\127\194-\244][\128-\191]*") do n = n + 1 end return n * 6 end
LIST, WRONG = { "Очень длинное название первого маунта", "Пылающий дракон", "Конь" }, {}
for w = 42, 600, 6 do
  local said = plain(ns.UI.private.NamesIn(LIST, w))
  local _, shown = said:gsub(", ", "") shown = shown + 1
  local hidden = tonumber(said:match("%+(%d+)$")) or 0
  if wide(said) > w or shown + hidden ~= #LIST or said:find("\239\191\189") then WRONG[#WRONG + 1] = w .. ": " .. said end
end
CUT, ALL, ONE = plain(ns.UI.private.NamesIn(LIST, 150)), ns.UI.private.NamesIn(LIST, 600), ns.UI.private.NamesIn({ LIST[1] }, 60)
""")
check("names in a narrow column: what is left out is always counted", ev("#WRONG") == 0, [ev("WRONG[%d]" % i) for i in range(1, min(4, ev("#WRONG")) + 1)])
check("...one long name gets shorter, not the number; a single name is left to the column", str(ev("CUT")).startswith("Очень длинное") and str(ev("CUT")).endswith("… +2")
      and ev("ALL") == "Очень длинное название первого маунта, Пылающий дракон, Конь" and ev("ONE") == ev("LIST[1]"), (ev("CUT"), ev("ALL"), ev("ONE")))
# the line about the chance at the bottom of «Attempts»: in a narrow window it is cut, the whole of it is in its tooltip
w = Window(alone)
w.tab(2)
alone.L.execute("""
function Foot()
  local hint = MSS_NS.UI.state.footerHint
  for _, r in ipairs(ALL_REGIONS) do
    local p = r._type == "Frame" and r._shown and r._scripts.OnEnter and r._points[1]
    if p and p.rel == hint then
      r._scripts.OnEnter(r)
      return hint._text, GameTooltip.lines[1], GameTooltip.lines[2]
    end
  end
  return hint._text
end
""")
words = alone.ns.L
foot = alone.L.eval("{Foot()}")
check("«Попытки»: the line at the bottom says what the chance means, its tooltip says it whole", foot[1] == foot[3] == words.attempts_hint and foot[2] == words.col_chance, list(foot.values()))
w.tab(0)
foot = alone.L.eval("{Foot()}")
check("...on the other tabs the line and its tooltip are about the mode", foot[1] != words.attempts_hint and foot[2] == words.mode_local, list(foot.values()))
env.checks[:0] = alone.checks
env.finish()
