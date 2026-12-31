"""Mount Sheet Sync 3.3.0: what the review of every file by itself has found (30.12.2026), one block for a file.

    python3 test_addon_each_file.py
"""
from addon_env import start

env = start(with_sheet=False)
check, parts = env.check, [env]


def fresh(**kw):
    e = start(**kw)
    parts.append(e)
    return e.L


# MountSheetSync.lua: the client's language changed after the kill; a corrected number in /mss list
L = fresh(with_sheet=False)
got = L.execute("""
local ns, db = MSS_NS, MountSheetSyncDB
MOCK.inst = { name = "Кунь-Лай", type = "none", diff = 0, max = 0, id = 870 }
local function tries() for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == "Ша Злости" then return m.n end end end
Fire("BOSS_KILL", 691, "Ша Злости") RunTimers()
local a = tries()
Advance(300)
GetNumSavedWorldBosses = function() return 1 end
GetSavedWorldBossInfo = function() return "Sha of Anger", 691, MOCK.untilReset end
Fire("UPDATE_INSTANCE_INFO") RunTimers()
return a .. " " .. tries() .. " " .. #db.kills
""")
check("a world boss under its name in another language is the same kill", got == "1 1 1", got)
got = L.execute('return MSS_NS.Describe({ kind = "attempts", boss = "Ша Злости", mount = "Маунт", n = 42 })')
check("/mss list: a corrected number is not shown as a kill", "42" in got and "Маунт" in got, got)

# Standalone.lua
L = fresh()
got = L.execute("""
local ns, db, s = MSS_NS, MountSheetSyncDB, MountSheetSyncSheet
local function sha() for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == "Ша Злости" then return m.n end end end
s.mounts, s.had, db.kills, db.week = {}, {}, {}, nil
db.mode = "program" ns.StartMode() ns.AddManual("Ша Злости")
ns.StartMode() ns.StartMode()   -- two more logins with the program
db.mode = "local" ns.StartMode() local a = sha()
ns.StartMode() return a .. " " .. sha()
""")
check("a mount the sheet does not have: its kill in the program's mode counts without the program, once", got == "1 1", got)
got = L.execute("""
local ns, db, s = MSS_NS, MountSheetSyncDB, ns
db.chars["Alt-Realm"] = { name = "Alt", realm = "Realm", since = time() }
db.standalone.skipped["Alt-Realm"] = "auto"
db.mode = "program" ns.StartMode()
return ns.IsListed("Alt-Realm")
""".replace("MountSheetSyncDB, ns\n", "MountSheetSyncDB\n"))
check("left out by itself without the program: in the list of the program that adds new characters", got is True, got)

# Collection.lua: an empty journal at login
L = fresh(with_sheet=False)
got = L.execute("""
local ns, db = MSS_NS, MountSheetSyncDB
C_MountJournal.GetMountIDs = function() return { 1, 2, 3 } end
C_MountJournal.GetMountInfoByID = function(id) return "Mount " .. id, 0, 0, false, false, 1, false, false, nil, false, id < 3 end
local ids = C_MountJournal.GetMountIDs
ns.ScanCollection() local a = #db.collection.mounts
C_MountJournal.GetMountIDs = function() return {} end
local r = ns.ScanCollection() local b = #db.collection.mounts
C_MountJournal.GetMountIDs = ids
return tostring(a > 0 and a == b) .. " " .. tostring(r) .. " " .. tostring(ns.ScanCollection() ~= nil)
""")
check("the mount journal is not ready yet: what was read before stays", got == "true nil true", got)

# Basics.lua: a mythic dungeon in the player's own table without the difficulty
got = L.execute("""
local ns, n, bad = MSS_NS, 0, 0
for _, m in ipairs(ns.CATALOG.items) do
  if m.kind == "dungeon" and tostring(m.diff):find("^Mythic") and ns.LevelNeed(m) and m.src ~= "reward" then
    local own = {} for k, v in pairs(m) do own[k] = v end own.diff = nil
    n = n + 1
    if ns.LevelNeed(own).from ~= ns.LevelNeed(m).from or ns.HowOften(own) ~= ns.HowOften(m) then bad = bad + 1 end
  end
end
return n .. " " .. bad
""")
check("a mythic dungeon without its difficulty in the table: the catalogue knows it", got.endswith(" 0") and got != "0 0", got)

# Locales.lua, UI.Farm / FarmCopy
got = L.execute('local p = MSS_NS.ParseLanguage return table.concat({ p("English"), p("Русский"), p("español"), p("português"), p("russian"), p("de") }, " ")')
check("languages by their own and English names", got == "enUS ruRU esES ptBR ruRU deDE", got)

# UI.Route.lua: one map with an error
L = fresh(with_sheet=False)
got = L.execute("""
MSS_NS.Print = function() end
Enum = { UIMapType = { Zone = 3 } }
local pin
C_Map = { GetMapChildrenInfo = function() return { { mapID = 1 }, { mapID = 2 }, { mapID = 3 } } end,
  CanSetUserWaypointOnMap = function() return true end, SetUserWaypoint = function(m) pin = m end }
UiMapPoint = { CreateFromCoordinates = function(m) return m end }
C_SuperTrack = { SetSuperTrackedUserWaypoint = function() end }
C_EncounterJournal = { GetEncountersOnMap = function(m) if m == 2 then error("no map") end return { { encounterID = 100 + m, mapX = .4, mapY = .5 } } end }
local function click(id) pin = nil MSS_NS.UI.private.ShowRoute({ world = true, encounter = id, bossName = "Boss" }) return pin or "-" end
return click(101) .. " " .. click(103)
""")
check("one map answers with an error: the world bosses of the others are found", got == "1 3", got)

# Warfronts.lua: the game is silent about one rare
L = fresh(with_sheet=False)
got = L.execute("""
local ns = MSS_NS
local k = ns.GetPlayer().key
ns.GetDB().chars = { [k] = { faction = "Alliance" } }
local silent, done = true, false
C_QuestLog = { IsQuestFlaggedCompleted = function(id) if silent and id == 54695 then return nil end return id == 53083 and done end }
ns.ScanFronts() silent, done = false, true ns.ScanFronts()
local first = ns.FrontLoot(1180)
ns.GetDB().chars = { [k] = { faction = "Alliance" } }
ns.GetDB().kills = { { id = "x", kind = "world", boss = "x", time = time() - 60 } }
silent = true C_QuestLog.IsQuestFlaggedCompleted = function(id) if silent and id == 53517 then return nil end return false end
ns.ScanFronts() silent = false
local before, rev = ns.FrontTaken(1185, k, time() - 60), ns.rev
ns.ScanFronts()
return tostring(first) .. " " .. tostring(before) .. " " .. tostring(ns.FrontTaken(1185, k, time() - 60)) .. " " .. tostring(ns.rev > rev)
""")
check("silent about one warfront rare: the loot of another still counts; its answer makes the lists anew", got == "false true false true", got)

# Access.lua: the story skipped, a later quest in the log
got = L.execute("""
local ns = MSS_NS
local id, mine = 1180, {}   -- Ny'alotha
for _, s in ipairs(ns.ACCESS[id].steps) do if not s.faction or s.faction == "Horde" then mine[#mine + 1] = s end end
local third = mine[3].quest
assert(third ~= ns.ACCESS[id].quests[1])
UnitFactionGroup = function() return "Horde" end
C_QuestLog = { IsQuestFlaggedCompleted = function() return false end, IsOnQuest = function(q) return q == third end }
local r = ns.AccessCheck(id)
return tostring(r.step and r.step.quest == third) .. " " .. tostring(r.stepInLog)
""")
check("a later step of the story is in the log: that one is named, not the first", got == "true true", got)

# Runs.lua: a difficulty that comes late or is changed inside
RUN = """
local ns, db = MSS_NS, MountSheetSyncDB
db.quiet, db.runs, db.runOpen = true, nil, nil
db.journal = { instances = { { map = 42, id = 99 } }, encounters = { { id = 11, i = 99, j = 726 } } }
ns.GetAttemptsList = function() return { { je = 726, d = { 15, 16 } } } end
ns.ItemInstance = function() return 99 end
local diff, t = FIRST, 900
time = function() return t end
GetInstanceInfo = function() return nil, "raid", diff, nil, nil, nil, nil, 42 end
local timer C_Timer.After = function(_, f) timer = f end
ns.RunsOnZone()
if diff == 0 then for i = 1, 5 do t = t + 2 timer() end end
diff = 15 ns.RunsOnZone() diff = SECOND
t = 1050 ns.RunsOnKill(11, FIGHT, "Boss")
local r = (ns.Runs(99) or {})[1]
return r and r.secs .. " " .. tostring(r.diff) or "none"
"""
got = fresh(with_sheet=False).execute(RUN.replace("FIRST", "0").replace("SECOND", "0").replace("FIGHT", "nil"))
check("the difficulty known by the second look only: kept with the run", got == "150 15", got)
got = fresh(with_sheet=False).execute(RUN.replace("FIRST", "15").replace("SECOND", "16").replace("FIGHT", "16"))
check("switched to another difficulty inside: the run is of the one fought on", got == "150 16", got)

# Alert.lua: two bosses with one mount; silent means silent
L = fresh(with_sheet=False)
got = L.execute("""
local ns, seen, twice, n = MSS_NS, {}, nil, 0
for _, e in ipairs(ns.GetAttemptsList()) do if seen[e.id] then twice = e.id else seen[e.id], n = true, n + 1 end end
local sounds = 0 PlaySoundFile = function() sounds = sounds + 1 return true, 1 end
local left = twice and ns.DropInfo(twice).left
ns.ShowDrop({ name = "Example", test = true, quiet = true })
Advance(1) MountSheetSyncAlertFrame:GetScript("OnUpdate")(MountSheetSyncAlertFrame, 1)
return tostring(left == n) .. " " .. sounds
""")
check("\"left to collect\" counts mounts, not rows; the silent look makes no sound", got == "true 0", got)

# Check.lua: what the game does not say is no zero; a broken guild does not take the report away
L = fresh(with_sheet=False)
got = L.execute("""
local ns, secret = MSS_NS, {}
issecretvalue = function(v) return v == secret end
Enum = Enum or {} Enum.AddOnProfilerMetric = { SessionAverageTime = 1, PeakTime = 2 }
C_AddOnProfiler = { GetAddOnMetric = function(_, k) if k == 1 then return secret end return 12 end }
ns.Guild.Current = function() error("guild failed", 0) end
local ok, text = pcall(ns.SelfCheck)
return tostring(ok) .. " " .. tostring(ns.LoadText())
""")
check("/mss check: unknown load is «?», an error in the guild part keeps the rest", got.startswith("true since") and "? ms a frame" in got and "longest 12 ms" in got, got)

# Journal.lua: a mark made and taken back leaves nothing to send
L = fresh()
got = L.execute("""
local db, J = MountSheetSyncDB, MSS_NS.Journal
db.kills = { { id = "old", time = time() - 8 * 86400, kind = "manual", boss = "A", char = "A" }, { id = "kept", time = time(), kind = "manual", boss = "C", char = "A" } }
MountSheetSyncSheet.seen = { old = true }
J.Attach(db)
local a = J.Unsent()
local r = { id = "new", time = time(), kind = "manual", boss = "B", char = "A" }
J.Add(r) local b = J.Unsent()
J.Clear() J.Forget(r) local c = J.Unsent()
J.Forget(db.kills[1])
return tostring(a) .. " " .. tostring(b) .. " " .. tostring(c) .. " " .. tostring(J.Unsent())
""")
check("a mark taken back in the same session: nothing to send; one that is in the file: there is", got == "false true false true", got)

# Import.lua: a mount of two bosses
L = fresh(with_sheet=False)
got = L.execute("""
local ns, seen, twice = MSS_NS, {}, nil
for _, e in ipairs(ns.GetAttemptsList()) do if seen[e.id] then twice = e end seen[e.id] = true end
Rarity = { db = { profile = { groups = { mounts = { { spellId = 5, attempts = 1000 } } } } } }
C_MountJournal.GetMountFromSpell = function() return twice.id end
local out = {} ns.Print = function(t) out[#out + 1] = t end
local n = ns.RarityImport(false, true)
return tostring(n) .. "|" .. table.concat(out, "|") .. "|" .. twice.name
""")
bits = got.split("|")
check("Rarity: a mount of two bosses is named with its number, nothing false is said", len(bits) > 3 and bits[0] == "0" and len(bits) == 4 and bits[3] in bits[2] and "1000" in bits[2], got)

# UI.Load.lua: another tab while it measures
L = fresh()
got = L.execute("""
local U = MSS_NS.UI
debugprofilestop = debugprofilestop or function() return 1 end
U.CreateOnce()
local result
assert(U.Load.Measure(function() return true end, function(ok) result = ok end))
for i, k in pairs(U.private.TAB_KEYS) do if k ~= "group" and k ~= MountSheetSyncDB.tab then U.SelectTab(i) break end end
for i = 1, 10 do RunTimers() end
local a = tostring(result) .. " " .. tostring(U.state.frame:IsShown())
local own = U.state.frame.selectedTab
result = nil
assert(U.Load.Measure(function() return true end, function(ok) result = ok end))
U.SelectTab(own)
for i = 1, 10 do RunTimers() end
return a .. " " .. tostring(result)
""")
check("the player opens a tab while the load is measured: the window stays, the measurement is dropped", got == "false true false", got)

# UI.Rows.lua, UI.Views.lua, UI.Window.lua, UI.Edit.lua, UI.Settings.lua
got = L.execute("""
local ns, U, P, S = MSS_NS, MSS_NS.UI, MSS_NS.UI.private, MSS_NS.UI.state
local out = {}
S.frame:Show()
for i, k in pairs(P.TAB_KEYS) do if k == "left" then U.SelectTab(i) end end
local moved = 0
S.gridSlider:Show() S.gridSlider.GetValue = function() return 3 end S.gridSlider.SetValue = function(_, v) moved = v end
IsShiftKeyDown = function() return true end S.listBox:GetScript("OnMouseWheel")(S.listBox, -1)
out[1] = moved
IsShiftKeyDown = function() return false end moved = 0 S.listBox:GetScript("OnMouseWheel")(S.listBox, -1)
out[2] = moved
local names = 0 for k in pairs(ns.GetDB().chars) do names = names + 1 end
for i = 1, 25 do ns.GetDB().chars["Zz" .. i] = { name = "Zz" .. i, realm = "R", since = time() } end
U.ShowRoster(0)
local f = MountSheetSyncRoster
out[3] = tostring(f.prev._enabled) .. "/" .. tostring(f.next._enabled)
local was = f.heading:GetText()
ns.SetLanguage(ns.CurrentLanguage() == "deDE" and "enUS" or "deDE")
out[4] = tostring(was ~= f.heading:GetText())
return table.concat(out, " ")
""")
check("the grid: Shift + wheel moves along the characters, the wheel alone does not; the characters window: its arrows and language", got == "4 0 false/true true", got)

# UI.Window.lua: without the program the button's tip does not speak of it
L = fresh(with_sheet=False)
got = L.execute("""
local U = MSS_NS.UI U.CreateOnce() U.state.frame:Show()
local found for _, r in ipairs(ALL_REGIONS) do if r._type == "Button" and r._text == MSS_NS.L.button_sync then found = r end end
local said = {} local add = GameTooltip.AddLine GameTooltip.AddLine = function(self, t, ...) said[#said + 1] = t if add then return add(self, t, ...) end end
found:GetScript("OnEnter")(found) GameTooltip.AddLine = add
return table.concat(said, "|") .. "#" .. tostring(MSS_NS.L.tip_sync_solo)
""")
check("\"Save marks\" without the program: the tip speaks of the game's file, not of the program", got.split("#")[0] == got.split("#")[1] and "рограмм" not in got, got)

# UI.Minimap.lua: a square minimap
L = fresh()
got = L.execute("""
GetMinimapShape = function() return "SQUARE" end
local b = MountSheetSyncMinimapButton
if not b then return "none" end
local db, worst, at = MountSheetSyncDB, 0, nil
local set = b.SetPoint b.SetPoint = function(self, a, r, p, x, y) at = { x, y } end
GetCursorPosition = function() return 0, 0 end
Minimap.GetCenter = function() return CX, CY end Minimap.GetEffectiveScale = function() return 1 end
for deg = 5, 355, 25 do
  CX, CY = -math.cos(math.rad(deg)) * 100, -math.sin(math.rad(deg)) * 100
  b:GetScript("OnDragStart")(b) b:GetScript("OnUpdate")(b, 1) b:GetScript("OnDragStop")(b)
  if at then worst = math.max(worst, math.abs((math.deg(math.atan2(at[2], at[1])) - deg + 180) % 360 - 180)) end
end
b.SetPoint = set
return at and worst < 1.5 and "ok" or "off by " .. worst
""")
check("a square minimap: the button stays under the cursor", got == "ok", got)

# UI.Tour.lua: the example of the plan agrees with itself
got = L.execute("""
local e = MSS_NS.UI.private.TourExample()
local sum = 0 for _, l in ipairs(e.plan.legs) do sum = sum + l end
local stay = true for i, s in ipairs(e.plan.order) do stay = stay and s.seconds <= e.plan.legs[i] end
local drops = 0 for _, d in ipairs(e.ns.GetDrops()) do if d.time > 0 and not d.bought then drops = drops + 1 end end
local h = e.history.Summary() local own = 0 for _, c in ipairs(h.chars) do own = own + c.drops end
return tostring(sum == e.plan.seconds) .. " " .. tostring(stay) .. " " .. tostring(drops == own and h.recent <= drops)
""")
check("the example of the guide: its times and its drops agree", got == "true true true", got)

for e in parts[1:]:
    env.checks[:0] = e.checks
env.finish()
