"""Mount Sheet Sync 3.3.0: what the second circle of the review of every file has found (31.12.2026).

    python3 test_addon_each_file2.py
"""
import os

from addon_env import start

env = start(with_sheet=False)
check, parts = env.check, [env]
HERE = os.path.dirname(os.path.abspath(__file__))


def fresh(**kw):
    kw.setdefault("with_sheet", False)
    e = start(**kw)
    parts.append(e)
    return e.L


COUNT = """
function Tries(boss) for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == boss then return m.n end end end
function Icc(name)   -- the saved raid: the last of twelve bosses is dead
  GetNumSavedInstances = function() return 1 end
  GetSavedInstanceInfo = function() return "ICC", 1, MOCK.untilReset, 6, true, false, 0, true, 25, "Heroic", 12, 1, false, 631 end
  GetSavedInstanceEncounterInfo = function(_, j) return j == 12 and name or "Boss " .. j, 1106, j == 12 end
  Fire("UPDATE_INSTANCE_INFO") RunTimers()
end
MOCK.inst = { name = "Icecrown Citadel", type = "raid", diff = 6, max = 25, id = 631 }
"""

# MountSheetSync.lua, Match.lua
L = fresh()
L.execute(COUNT)
got = L.execute("""
Fire("ENCOUNTER_END", 1106, "The Lich King", 6, 25, 1) RunTimers()
local a = Tries("Король-лич") Icc("Король-лич")
return a .. " " .. Tries("Король-лич") .. " " .. #MountSheetSyncDB.kills
""")
check("the client's language changed after a raid boss: its lockout is the same kill", got == "1 1 1", got)
for first, second in (("1106", "SECRET"), ("SECRET", "1106")):
    L = fresh()
    L.execute(COUNT)
    got = L.execute("""
    Fire("ENCOUNTER_END", %s, "Король-лич", 6, 25, 1) Fire("BOSS_KILL", %s, "Король-лич") RunTimers()
    return Tries("Король-лич") .. " " .. #MountSheetSyncDB.kills
    """ % (first, second))
    check("two events of one fight, the number hidden in one (%s, %s): one kill" % (first, second), got == "1 1", got)
L = fresh()
got = L.execute("""
local n = 0
Fire("BOSS_KILL", 1, "One") Fire("BOSS_KILL", 2, "Two") Fire("BOSS_KILL", 1, "One") RunTimers()
return #MountSheetSyncDB.kills
""")
check("two different fights stay two", got == 2, got)
got = L.execute("""
local ns = MSS_NS
for _, m in ipairs(ns.CATALOG.items) do
  if m.kind == "dungeon" and m.id and ns.DungeonCycle(m) == "daily" then return tostring(ns.DungeonCycle({ kind = m.kind, id = m.id, je = m.je })) end
end
""")
check("a heroic dungeon without its difficulty in the table: once a day all the same", got == "daily", got)

# Basics.lua
got = L.execute("""
local ns, said = MSS_NS, ""
UnitLevel = function() return 34 end
ns.RememberCharacter() ns.rev = ns.rev + 1
local seen, rows, bosses = {}, 0, 0
for _, e in ipairs(ns.GetRemaining().early) do
  local m = e.item
  local need = (m.kind == "raid" or m.kind == "dungeon") and ns.LevelNeed(m)
  if need and need.from == 35 then
    local k = m.je or m.boss
    rows = rows + 1
    if not seen[k] then seen[k], bosses = true, bosses + 1 end
  end
end
ns.Print = function(s) said = said .. s end
Fire("PLAYER_LEVEL_UP", 35)
return rows > bosses and said:find(": " .. bosses .. "[^%d]") and "ok" or rows .. " " .. bosses .. " " .. said
""")
check("level up: the chat counts bosses, not their mounts", got == "ok", got)

# Journal.lua
L = fresh()
L.execute(COUNT)
got = L.execute("""
local ns, db = MSS_NS, MountSheetSyncDB
ns.AddManual("Ша Злости")
for i = 1, 400 do
  db.kills[#db.kills + 1] = { id = "r" .. i, kind = "rare", boss = "Other", char = "Alt", charKey = "Alt", time = time(), weekEnd = ns.WeekEnd() }
  db.standalone.seen["r" .. i] = true
end
ns.Journal.Attach(db)
GetNumSavedWorldBosses = function() return 1 end
GetSavedWorldBossInfo = function() return "Sha of Anger", 1, MOCK.untilReset end
Fire("UPDATE_INSTANCE_INFO") RunTimers()
return db.kills[1].kind .. " " .. Tries("Ша Злости")
""")
check("a mark by hand of this week stays in a full log: the lockout is not one more attempt", got == "manual 1", got)

# Standalone.lua
L = fresh()
got = L.execute("""
local ns, db, boss, mount = MSS_NS, MountSheetSyncDB, "Ша Злости", nil
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == boss then mount = m end end
mount.n = 50
db.mode, db.standalone.active = "program", false
MountSheetSyncSheet = { chars = {}, mounts = {}, had = { mount }, generated = time(), seen = {}, known = ns.CATALOG.known }
MOCK.mounts[mount.id] = { mount.mount, 12345 } db.collection = { ids = { mount.id }, time = time() }
ns.StartMode()
MOCK.inst = { name = "Кунь-Лай", type = "none", diff = 0, max = 0, id = 870 }
Fire("BOSS_KILL", 691, boss) RunTimers()
ns.StartMode()
return db.standalone.attempts[mount.id]
""")
check("a collected mount keeps the number of the attempt that gave it", got == 50, got)

# Warfronts.lua
got = L.execute("""
local n, key, t = MSS_NS, MSS_NS.GetPlayer().key, time() - 3 * 86400
local c = n.GetDB().chars[n.RememberCharacter()]
c.front, c.frontAt = {}, t - 100
local silent = true
C_QuestLog = { IsQuestFlaggedCompleted = function(id) if silent and id == 54695 then return nil end return false end }
n.ScanFronts()
return tostring(n.RareFreeIn({ id = 1180, every = "daily" }, key, t, time(), time() + 86400))
""")
check("silent about one warfront rare: another the game calls free is free", got == "0", got)

# Runs.lua: normal with nothing to go for, then heroic inside
for first in (6, 4):
    L = fresh(before="MOCK.mounts[363] = nil")
    got = L.execute("""
    local ns, db = MSS_NS, MountSheetSyncDB
    db.journal = { instances = { { map = 631, id = 758 } }, encounters = { { id = 1106, i = 758, j = 1636 } } }
    MOCK.inst = { name = "ICC", type = "raid", max = 25, id = 631, diff = %d }
    ns.RunsOnZone() Advance(900) MOCK.inst.diff = 6 Advance(60)
    ns.RunsOnKill(1106, 6, "The Lich King")
    return ns.RunAverage(758, { 6 })
    """ % first)
    check("in at difficulty %d, the boss on heroic: the run is measured from the door" % first, (got[0] if isinstance(got, tuple) else got) == 960, got)
got = L.execute("""
local ns, db = MSS_NS, MountSheetSyncDB
db.runOpen, db.runs = nil, {}
MOCK.inst.diff = 4 ns.RunsOnZone() Advance(100)
MOCK.inst = { name = "Dalaran", type = "none", max = 0, id = 571, diff = 0 } ns.RunsOnZone() Advance(5000)
MOCK.inst = { name = "ICC", type = "raid", max = 25, id = 631, diff = 6 } ns.RunsOnZone() Advance(60)
ns.RunsOnKill(1106, 6, "The Lich King")
return ns.RunAverage(758, { 6 })
""")
check("...but not from the door of an earlier visit", (got[0] if isinstance(got, tuple) else got) == 60, got)

# Tooltip.lua: the last mount of the boss is learned while its page is open
L = fresh()
L.execute("""
MOCK.mounts[363] = nil MSS_NS.rev = (MSS_NS.rev or 0) + 1
EncounterJournal = { encounter = { info = {} } }
function EncounterJournal_DisplayEncounter() end
function hooksecurefunc(k, f) if k == "EncounterJournal_DisplayEncounter" then HOOK = f end end
function EJ_GetEncounterInfo() return "Король-лич" end
local function none() end
local create = CreateFrame
function CreateFrame(t, ...)
  if t ~= "Button" then return create(t, ...) end
  BUTTON = { SetSize = none, SetPoint = none, SetTexture = none, CreateTexture = function(self) return self end }
  function BUTTON:SetShown(v) SHOWN = v end
  function BUTTON:SetScript(k, f) self[k] = f end
  return BUTTON
end
GameTooltip = { SetOwner = none, SetText = function() TIP = 0 end, AddLine = function() TIP = TIP + 1 end, Show = none, Hide = function() TIP = nil end }
""")
L.execute(open(os.path.join(HERE, "..", "..", "Tooltip.lua"), encoding="utf-8").read(), "MountSheetSync", L.globals().MSS_NS)
got = L.execute("""
HOOK(1) BUTTON:OnEnter()
local a = tostring(SHOWN) .. "/" .. tostring((TIP or 0) > 0)
local old = C_MountJournal.GetMountInfoByID
function C_MountJournal.GetMountInfoByID(id) if id ~= 363 then return old(id) end return "Непобедимый", 72286, 1, false, true, 0, false, false, nil, false, true, 363 end
MSS_NS.rev = MSS_NS.rev + 1
BUTTON:OnEnter()
return a .. " " .. tostring(SHOWN) .. "/" .. tostring(TIP)
""")
check("the last mount of the boss on the open page is got: no button with an empty tip", got == "true/true false/nil", got)

# Attempts.lua, Alert.lua
L = fresh()
got = L.execute("""
local ns = MSS_NS
for _, a in ipairs(ns.GetAttemptsList()) do
  if a.id and a.n == 0 and a.kind == "raid" then
    C_MountJournal.GetMountInfoByID = function(i) return a.name, nil, nil, nil, nil, nil, nil, nil, nil, nil, i == a.id end
    Fire("NEW_MOUNT_ADDED", a.id)
    for _, d in ipairs(ns.GetDrops()) do if d.id == a.id and not d.bought then return "dropped" end end
    return "no"
  end
end
""")
check("a mount got without a single attempt is a gift, not a drop", got == "no", got)
L = fresh()
got = L.execute("""
local ns = MSS_NS
MOCK.inst = { name = "Кунь-Лай", type = "none", diff = 0, max = 0, id = 870 }
Fire("BOSS_KILL", 691, "Ша Злости") Fire("CURRENCY_DISPLAY_UPDATE", 697, 0, -1) RunTimers()
local function sha() for _, a in ipairs(ns.GetAttemptsList()) do if a.boss == "Ша Злости" then return a end end end
local a = sha() local was = a.n .. "/" .. a.coins
ns.SetAttempts(a.raw, 0) a = sha()
return was .. " " .. a.n .. "/" .. a.coins
""")
check("the number set to nought: no bonus rolls among nought attempts", got == "2/1 0/0", got)
L = fresh()
got = L.execute("""
local ns, get = MSS_NS, C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id)
  if id == 286 or id == 287 then return "Mammoth", 0, 1, false, true, 0, false, false, nil, false, true end
  return get(id)
end
ns.rev = ns.rev + 1
return tostring(ns.DropInfo(286) ~= nil) .. " " .. tostring(ns.DropInfo(287) ~= nil)
""")
check("a mount of two factions has dropped: known by either number", got == "true true", got)

# Collection.lua
for mode in ("first", "partial"):
    L = fresh()
    got = L.execute("""
    local mode, db = "%s", MountSheetSyncDB
    local id = MountSheetSyncSheet.mounts[1].id
    db.collection = mode == "partial" and { ids = { id }, names = { "A" }, mounts = { { id = id, got = true } } } or nil
    MOCK.mounts[id], MOCK.mounts[id + 99999] = { "A", 1 }, { "B", 2 }
    local calls, info = 0, C_MountJournal.GetMountInfoByID
    C_MountJournal.GetMountInfoByID = function(m) if calls == 1 and m == id then return nil end return info(m) end
    C_MountJournal.GetMountIDs = function()
      calls = calls + 1
      return calls == 1 and mode == "first" and {} or { id, id + 99999 }
    end
    local q = {} C_Timer.After = function(_, f) q[#q + 1] = f end
    MSS_NS.OnLoginCollection()
    for _ = 1, 5 do Advance(20) local a = q q = {} for _, f in ipairs(a) do f() end end
    for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == id then return "still listed" end end
    return "hidden"
    """ % mode)
    check("the journal is not read whole at first (%s): asked again, the collected mount is hidden" % mode, got == "hidden", got)

# Access.lua
L = fresh()
got = L.execute("""
MountSheetSyncDB.access = {}
C_QuestLog = { IsQuestFlaggedCompleted = function() return false end, IsQuestFlaggedCompletedOnAccount = function(id) return id == 75918 end,
  IsOnQuest = function(id) return id == 75918 end }
local r = MSS_NS.AccessCheck(1207)
return r.step.quest .. " " .. tostring(r.stepInLog)
""")
check("a step another character has done, in this one's log: that one is named", got == "75918 true", got)

# Remaining.lua
L = fresh()
got = L.execute("""
local ns, n = MSS_NS, 0
for _, k in ipairs(ns.HIDE_KINDS) do ns.ToggleHidden(k) end
ns.Print = function() end DEFAULT_CHAT_FRAME.AddMessage = function() n = n + 1 end
ns.PrintRemaining()
return n
""")
check("/mss left prints what it counts: no achievements with everything hidden", got == 0, got)

# UI.Views.lua, UI.lua, UI.Window.lua, UI.Settings.lua, UI.Tour.lua
got = L.execute("""
local ns, rows, out = MSS_NS, {}, {}
ns.UI.state.listWidth = 900
for _, m in ipairs(ns.GetAchievementRows()) do if m.via == "saddle" then rows[#rows + 1] = m end end
GetAchievementInfo = function(id) return id, "Season", 0, true end
for i = 1, 2 do
  for j, m in ipairs(rows) do m.got = j > i end
  local t = table.concat(ns.UI.private.AchievementsView(rows).list[2].tip, "|")
  out[i] = tostring(t:find(ns.L.ach_earned, 1, true) ~= nil) .. "/" .. tostring(t:find(ns.L.tip_saddle, 1, true) ~= nil)
end
return table.concat(out, " ")
""")
check("the last mount for a saddle: earned or not and where to exchange it, as for several", got == "true/true true/true", got)
L = fresh()
got = L.execute("""
local n = MSS_NS
local k = n.RememberCharacter() n.BuildStandalone()
n.UI.Toggle() n.UI.SelectChar(n.UI.private.ALL_CHARS) n.SetListed(k, false)
return #n.GetAllRemaining() .. " [" .. tostring(n.UI.state.emptyText:GetText() or "") .. "]"
""")
check("\"All characters\", this one left the list, one other stays: the other is shown", got == "1 []", got)
got = L.execute("""
local e = MSS_NS.UI.private.TourExample()
local got, dated, old, first = {}, 0, 0, nil
for _, d in ipairs(e.ns.GetDrops()) do got[d.id] = true if d.bought then gift = (gift or 0) + 1 elseif d.time > 0 then dated = dated + 1 first = math.min(first or d.time, d.time) else old = old + 1 end end
for _, s in ipairs(e.plan.order) do if got[s.item.id] then return "in the plan: " .. s.mounts[1] end end
local s = e.history.Summary()
return tostring(math.abs(s.avg - s.secs / dated) < 1) .. " " .. tostring(s.unknown == old) .. " " .. tostring(s.since < first) .. " " .. #e.plan.order .. " " .. gift
""")
check("the example of the guide: its history is of its drops, its plan of what has not dropped, one mount is a gift", got == "true true true 4 1", got)
words = L.execute("""
local out = {}
for lang, w in pairs(MSS_NS.LIST_WORDS) do out[#out + 1] = tostring(w.roster_program ~= nil and not w.roster_program:find("Google")) end
return table.concat(out, " ")
""")
check("the characters window with the program and no spreadsheet: nothing about Google, six languages", words == " ".join(["true"] * 6), words)

# SelfTest.lua
L = fresh()
L.execute(open(os.path.join(HERE, "selftest_widgets.lua"), encoding="utf-8").read())
got = L.execute("""
local ns, box, report = MSS_NS, nil, nil
ns.ToggleWindow() ns.UI.EditAttempts(ns.GetAttemptsList()[1])
local f = MountSheetSyncAttemptsFrame
for _, r in ipairs(ALL_REGIONS) do if r._type == "EditBox" and r._parent == f then box = r end end
LONGEST = box._maxLetters
box:SetText("777")
ns.ShowCheck = function(t) report = t end
SlashCmdList.MOUNTSHEETSYNC("test")
for _ = 1, 200 do Advance(.1) RunTimers() if report then break end end
return tostring(f:IsShown()) .. " " .. box:GetText()
""")
check("/mss test with the player's editor of attempts open: it stays, and so does its number", got == "true 777", got)
check("...there is room for the 100000 attempts the addon accepts", L.eval("LONGEST") == 6, L.eval("LONGEST"))

# The third circle: what the fixes of the second one had left
L = fresh()
L.execute(COUNT)
got = L.execute("""
local ns = MSS_NS
ns.AddManual("Король-лич") Advance(60) Icc("Король-лич")
return Tries("Король-лич") .. " " .. #MountSheetSyncDB.kills .. " " .. ns.CountThisWeek() .. " " .. ns.History.Summary().kills
""")
check("a raid boss marked by hand, then found in the lockouts: one attempt, one kill of the week", got == "1 2 1 1", got)
L = fresh()
L.execute(COUNT)
got = L.execute("""
MSS_NS.AddManual("Король-лич")
GetNumSavedInstances = function() return 1 end
GetSavedInstanceEncounterInfo = function(_, j) return j == 12 and "Король-лич" or "Boss " .. j, 1106, j == 12 end
GetSavedInstanceInfo = function() return "ICC", 1, MOCK.untilReset, 3, true, false, 0, true, 10, "Normal", 12, 1, false, 631 end
Fire("UPDATE_INSTANCE_INFO") RunTimers()
return #MountSheetSyncDB.kills .. " " .. MSS_NS.CountThisWeek() .. " " .. Tries("Король-лич")
""")
check("...in the lockout of another difficulty: the same kill, an old raid has one lockout for all of them", got == "2 1 0", got)
L = fresh()
L.execute(COUNT)
got = L.execute("""
MOCK.inst = { name = "Karazhan", type = "raid", diff = 3, max = 10, id = 532 }
Fire("ENCOUNTER_END", 652, "Attumen the Huntsman", 3, 10, 1) RunTimers()
GetNumSavedInstances = function() return 1 end
GetSavedInstanceInfo = function() return "Каражан", 1, MOCK.untilReset, 3, true, false, 0, true, 10, "Normal", 1, 1, false, 532 end
GetSavedInstanceEncounterInfo = function() return "Ловчий Аттумен", 652, true end
Fire("UPDATE_INSTANCE_INFO") RunTimers()
return #MountSheetSyncDB.kills
""")
check("a boss with a namesake in a dungeon, another language: one kill", got == 1, got)

# Warfronts.lua: the game is silent all the time
FRONT = """
local s, db = MSS_NS, MountSheetSyncDB
local key, r, t = s.RememberCharacter(), { id = 1180, every = "daily" }, time() - 2 * 86400
local c = db.chars[key]
c.front, c.frontTold = {}, { [1180] = t - 60 }
db.kills = { { id = "D-old", char = s.GetPlayer().name, charKey = s.GetPlayer().key, kind = "world", boss = "Укротитель Кама", time = t } }
"""
L = fresh()
got = L.execute(FRONT + """
C_QuestLog = { IsQuestFlaggedCompleted = function() return nil end }
s.ScanFronts()
GetNumLootItems = function() return 1 end
GetLootSourceInfo = function() return "Creature-0-1-1-1-142709-99", 1 end
Fire("LOOT_READY")
return #db.kills
""")
check("a warfront rare again in the same cycle while the game says nothing: not one more attempt", got == 1, got)
got = L.execute(FRONT + """
db.chars["Other-Realm"] = { front = { [1180] = time() - 15 * 86400 }, frontTold = { [1180] = time() - 15 * 86400 } }
return s.RareFreeIn(r, "Other-Realm", t, time()) == math.huge
""")
check("another character: a kill newer than the last known loot decides", got is True, got)

# Runs.lua: /reload between the door and the switch of the difficulty
L = fresh(before="MOCK.mounts[363] = nil")
L.execute("""
ns, db = MSS_NS, MountSheetSyncDB
db.journal = { instances = { { map = 631, id = 758 } }, encounters = { { id = 1106, i = 758, j = 1636 } } }
MOCK.inst = { name = "ICC", type = "raid", max = 25, id = 631, diff = 4 }
ns.RunsOnZone() Advance(900) ns.RunsOnLogout() Advance(10)
""")
L.execute(open(os.path.join(HERE, "..", "..", "Runs.lua"), encoding="utf-8-sig").read(), "MountSheetSync", L.globals().MSS_NS)
got = L.execute("""
ns.RunsOnZone() MOCK.inst.diff = 6 Advance(60)
ns.RunsOnKill(1106, 6, "The Lich King")
return (ns.RunAverage(758, { 6 }))
""")
check("a /reload between the door and the switch: still from the door, without the time outside the game", got == 960, got)

# Standalone.lua
SHA = """
local s, d, m = MSS_NS, MountSheetSyncDB, nil
for _, r in ipairs(MountSheetSyncSheet.mounts) do if r.boss == "Ша Злости" then m = r end end
s.SetAttempts(m, 20) Advance(10) m.n = 7
MountSheetSyncSheet = { generated = time() - 20, seen = {}, chars = MountSheetSyncSheet.chars, mounts = {}, had = { m }, known = MountSheetSyncSheet.known }
s.StartMode()
"""
L = fresh()
got = L.execute(SHA + """
s.ResolveAll(true)
d.mode, d.collection = "local", { ids = { m.id } }
s.StartMode()
return d.standalone.attempts[m.id]
""")
check("a collected mount whose number was corrected and is not in the sheet yet: the player's number", got == 20, got)
L = fresh()
got = L.execute(SHA + """
s.DeferCounts()
s.AddManual(m.boss) s.Journal.Forget(d.kills[#d.kills])
return d.standalone.attempts[m.id]
""")
check("...a mark by hand taken back does not lessen it", got == 20, got)

# Attempts.lua, Collection.lua
L = fresh()
got = L.execute("""
local ns, s, db, first = MSS_NS, MountSheetSyncSheet, MountSheetSyncDB, {}
for _, m in ipairs(s.mounts) do
  if m.id and m.p and m.p < 1 then
    local a = first[m.id]
    if a then
      local out = {}
      for i = 1, 2 do
        a.n, m.n = i == 1 and 12 or 0, i == 1 and 0 or 12
        db.drops, db.kills = {}, { { id = "x" .. i, kind = "mount", mountID = m.id, time = time(), char = "Test" } }
        s.had, s.mounts = { a, m }, {}
        ns.rev = ns.rev + 1
        local d = ns.GetDrops()[1]
        out[i] = tostring(d and d.n) .. "/" .. tostring(d and d.char)
      end
      return table.concat(out, " ")
    end
    first[m.id] = m
  end
end
""")
check("a mount of two rows in an old log: the row with the attempts, with its day and character", got == "12/Test 12/Test", got)
L = fresh()
L.execute("""
n, db = MSS_NS, MountSheetSyncDB
id = MountSheetSyncSheet.mounts[1].id
function listed() for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == id then return true end end return false end
C_MountJournal.GetMountIDs = function() return { id, 99999 } end
C_MountJournal.GetMountInfoByID = function(i)
  if i == 99999 then return "Other" end
  return label, nil, nil, nil, nil, 1, nil, false, nil, nil, true
end
db.collection = nil
""")
got = L.execute("""
local out = { tostring(n.ScanCollection()), tostring(n.ScanCollection(nil, true)) .. "/" .. tostring(listed()) }
label = "Known" out[3] = tostring(n.ScanCollection())
label = nil out[4] = tostring(n.ScanCollection()) .. "/" .. tostring(db.collection.names[1])
C_MountJournal.GetMountIDs = function() return { 99999 } end
out[5] = tostring(n.ScanCollection()) .. "/" .. tostring(listed())
C_MountJournal.GetMountIDs = function() return { id, 99999 } end
C_MountJournal.GetMountInfoByID = function() return "Known" end
out[6] = tostring(n.ScanCollection()) .. "/" .. tostring(listed())
return table.concat(out, " ")
""")
check("collected, but the game does not tell its name, or not all the numbers yet: never back in the list", got == "nil 1/false 1 1/Known nil/false nil/false", got)
L = fresh()
got = L.execute("""
local ns, db, name = MSS_NS, MountSheetSyncDB, nil
db.collection = { ids = {}, names = {}, mounts = {} }
local id = MountSheetSyncSheet.mounts[1].id
local old = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(i) if i ~= id then return old(i) end return name, nil, nil, nil, nil, nil, nil, nil, nil, nil, true end
Fire("NEW_MOUNT_ADDED", id)
name = "Mount" Advance(3) RunTimers()
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == id then return "still listed" end end
return "gone"
""")
check("a mount learned while the game does not tell its name yet: out of the list a little later", got == "gone", got)
BLUE = """
local ns, db, s, k, raid, box = MSS_NS, MountSheetSyncDB, MountSheetSyncSheet, MSS_NS.GetPlayer().key, nil, nil
for _, m in ipairs(s.mounts) do if m.id == 247 then if m.kind == "raid" then raid = m else box = m end end end
"""
L = fresh()
got = L.execute(BLUE + """
raid.n, box.n = 40, 2
db.kills = { { kind = "party", boss = "Сундук хранителя силовых линий", time = time() - 15, charKey = k, id = "a", diff = 2, instance = 578 },
  { kind = "mount", mountID = 247, time = time(), charKey = k, id = "b" } }
for _, d in ipairs(ns.GetDrops()) do if d.id == 247 then return d.boss == ns.Shown(box, "boss") and d.n < 40 end end
""")
check("a mount of two rows in an old log: of the boss killed right before it, not of the one with more attempts", got is True, got)
L = fresh()
got = L.execute(BLUE + """
raid.n, box.n = 0, 12
s.had, s.mounts, db.kills = { raid, box }, {}, {}
local n, c = nil, 0
for _, d in ipairs(ns.GetDrops()) do if d.id == 247 then n, c = d.n, c + 1 end end
return n .. " " .. c
""")
check("...collected before the addon: the row with the attempts, once", got == "12 1", got)

# Remaining.lua, Alert.lua, Access.lua, UI.Tour.lua
L = fresh()
got = L.execute("""
local ns, said = MSS_NS, nil
ns.Print = function(s) said = said or s end DEFAULT_CHAT_FRAME.AddMessage = function() end
ns.PrintRemaining()
local r = ns.GetRemaining()
return said:find(string.format(ns.L.left_live, r.left, r.total), 1, true) ~= nil and not said:find("табл")
""")
check("/mss left without the program: no spreadsheet and no date of it", got is True, got)
got = L.execute("""
local ns, to = MSS_NS, nil
MountSheetSyncDB.tellGroup = true
LE_PARTY_CATEGORY_HOME, LE_PARTY_CATEGORY_INSTANCE = 1, 2
IsInGroup, IsInRaid = function() return true end, function() return false end
C_ChatInfo = C_ChatInfo or {} C_ChatInfo.SendChatMessage = function(_, c) to = c end
ns.TellDrop("Маунт", 3)
return to
""")
check("friends in a group of the dungeon finder: the drop is told to the whole group", got == "INSTANCE_CHAT", got)
got = L.execute("""
local asked
C_QuestLog = { GetTitleForQuestID = function() end, RequestLoadQuestByID = function(id) asked = id end }
MSS_NS.QuestTitle({ quest = 5, name = "Five" })
return asked
""")
check("the name of a quest the game has not loaded is asked for", got == 5, got)
got = L.execute("""
local e, miss = MSS_NS.UI.private.TourExample(), 1
for _, s in ipairs(e.plan.order) do miss = miss * s.none end
return math.abs(e.plan.chance - 1 + miss) < 1e-9
""")
check("the example of the guide: the chance of its plan is of its stops", got is True, got)

for e in parts[1:]:
    env.checks[:0] = e.checks
env.finish()
