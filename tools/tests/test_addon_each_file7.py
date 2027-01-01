"""Mount Sheet Sync 3.3.0: one more pass over every function of every file (01.01.2027) - a fight without a number, a boss marked by hand
and killed afterwards, a save file somebody edited, two characters of one name, the plan's pins once the boss is dead, a character taken
off the list, and a self-check that only looks.

    python3 test_addon_each_file7.py
"""
from pathlib import Path
from addon_env import start
from window_helpers import CHAR, ROW, Window, plain

HELP = r"""
n, u, db = MSS_NS, MSS_NS.UI, MSS_NS.GetDB()
function settle() for _ = 1, 40 do RunTimers() end end
function row(id) for _, m in ipairs(n.CATALOG.items) do if m.id == id then return m end end end
function fits(id, r) local M = n.Match return M.Fits(row(id), r, M.RecordName(r), M.KnownIds(MountSheetSyncSheet or {})) and true or false end
"""
parts = []


def game(sheet, code=None, **kw):
    e = start(with_sheet=sheet, **kw)
    e.L.execute(HELP)
    if code:
        e.L.execute(code)
    parts.append(e)
    return e


first = game(False)
check, both = first.check, (False, True)   # without the program and with it


def each(name, code, want, ask="ANSWER", **kw):
    """The same scene in both modes; the answer of both must be the same."""
    got = [game(sheet, code, **kw).L.eval(ask) for sheet in both]
    check(name, got == [want, want], got)


# ------------------------------------------------------------ MountSheetSync.lua, Match.lua: a kill and what is known of it
each("a fight the game gives no number: known by its name, the second message with the number is the same fight", """
MOCK.inst = { type = "raid", diff = 3, id = 532, name = "Karazhan", max = 10 }
Fire("BOSS_KILL", 0, "Attumen the Huntsman") Fire("ENCOUNTER_END", 652, "Attumen the Huntsman", 3, 10, 1) settle()
ANSWER = #db.kills .. " " .. tostring(fits(168, db.kills[1]))""", "1 true")
each("...and it is given to the record: in Raid Finder the G.M.O.D. comes from Jaina, whom only the number tells", """
MOCK.inst = { type = "raid", diff = 17, id = 2070, name = "Battle of Dazar'alor", max = 25 }
if not MountSheetSyncSheet.standalone then MountSheetSyncSheet.mounts = {} for _, m in ipairs(n.CATALOG.mounts) do if m.id == 1217 then MountSheetSyncSheet.mounts[1] = m end end n.rev = n.rev + 1 end
local function count() for _, m in ipairs(n.GetAttemptsList()) do if m.id == 1217 then return m.n end end end
local was = count()
Fire("ENCOUNTER_END", 0, "Lady Jaina Proudmoore", 17, 25, 1) Fire("BOSS_KILL", 2281, "Lady Jaina Proudmoore") settle()
ANSWER = #db.kills .. " " .. db.kills[1].encounterID .. " " .. count() - was""", "1 2281 1")
each("two bosses without a number killed in one second are two kills", """
MOCK.inst = { type = "raid", diff = 3, id = 532, name = "Karazhan", max = 10 }
Fire("BOSS_KILL", 0, "Attumen the Huntsman") Fire("BOSS_KILL", 0, "Moroes") settle()
ANSWER = #db.kills .. " " .. tostring(db.kills[1].id ~= db.kills[2].id)""", "2 true")
for silence in ("nil", "0"):
    each("the game does not tell the weekly reset for a moment (%s, a loading screen): the bosses of this week are no new kills" % silence, """
MOCK.inst = { type = "party", diff = 2, id = 859, name = "Zul'Gurub", max = 5 }
C_DateAndTime.GetSecondsUntilDailyReset = function() return 7200 end
Fire("ENCOUNTER_END", 1180, "High Priestess Kilnara", 2, 5, 1) settle()
GetNumSavedInstances = function() return 1 end
GetSavedInstanceInfo = function() return "Zul'Gurub", 1, C_DateAndTime.GetSecondsUntilDailyReset(), 2, true, false, 1, false, 5, "Heroic", 1, 1, false, 859 end
GetSavedInstanceEncounterInfo = function() return "High Priestess Kilnara", 1, true, false end
C_DateAndTime.GetSecondsUntilWeeklyReset = function() return """ + silence + """ end
Fire("UPDATE_INSTANCE_INFO") settle()
ANSWER = #db.kills .. " " .. n.CountThisWeek()""", "1 1")
each("...nor the level and the number of the character: the known ones stay", """
UnitLevel = function() return 47 end n.RememberCharacter() local key = n.GetPlayer().key
UnitLevel, UnitGUID = function() return 0 end, function() return nil end n.RememberCharacter()
ANSWER = n.CharInfo(key).level .. " " .. tostring(n.GetPlayer().key == key and key:find("Player", 1, true) == 1)""", "47 true")
each("no message about the bags at login: what comes into them later is still new", """
if not MountSheetSyncSheet.standalone then for _, m in ipairs(n.CATALOG.mounts) do if m.id == 168 then MountSheetSyncSheet.mounts = { m } end end n.rev = n.rev + 1 end
settle() MOCK.inst = { type = "raid", diff = 3, id = 532, name = "Karazhan", max = 10 }
Fire("ENCOUNTER_END", 652, "Attumen the Huntsman", 3, 10, 1) Advance(5)
BAG[2] = 888 Fire("BAG_UPDATE_DELAYED") settle()
ANSWER = db.drops["168"] ~= nil and db.drops["999"] == nil""", True, before="""
BAG = { 999 }
C_Container = { GetContainerNumSlots = function(b) return b == 0 and 16 or 0 end, GetContainerItemID = function(b, s) return b == 0 and BAG[s] or nil end }
C_MountJournal.GetMountFromItem = function(item) return ({ [888] = 168, [999] = 363 })[item] end""")
each("the character's name is hidden at the first message: the second one is not taken for a repeat", """
local name = MOCK.name
MOCK.name = SECRET Fire("BOSS_KILL", 2537, "Тюремщик") MOCK.name = name
Fire("ENCOUNTER_END", 2537, "Тюремщик", 16, 20, 1) settle()
ANSWER = #db.kills""", 1)
MARK = """
function tries(id) for _, m in ipairs(n.GetAttemptsList()) do if m.id == id then return m.n end end end
function marked(boss, enc, name, diff, kind, map)
  MOCK.inst = { type = kind, diff = diff, id = map, name = "x", max = 20 }
  n.AddManual(boss) Advance(90) Fire("ENCOUNTER_END", enc, name, diff, 20, 1) settle()
  return n.CountThisWeek()
end
"""
each("marked by hand, then killed: one kill of the week", MARK + 'ANSWER = marked("Тюремщик", 2537, "Тюремщик", 16, "raid", 2481) .. " " .. #db.kills', "1 2")
each("...also when the game speaks another language than the mark", MARK + 'ANSWER = marked("The Jailer", 2537, "Тюремщик", 16, "raid", 2481)', 1)
each("...one mark is one kill: the boss of the second difficulty is the next one", MARK + """
marked("Тюремщик", 2537, "Тюремщик", 16, "raid", 2481)
Advance(900) MOCK.inst.diff = 15 Fire("ENCOUNTER_END", 2537, "Тюремщик", 15, 20, 1) settle() ANSWER = n.CountThisWeek()""", 2)
each("...a dungeon without a save can be done again after the mark", MARK + """
for _, m in ipairs(n.CATALOG.items) do if m.kind == "dungeon" and m.e and #m.e == 1 and n.CanRepeat(m.im, 1) then M = M or m end end
ANSWER = marked(n.Shown(M, "boss"), M.e[1], n.Shown(M, "boss"), 1, "party", M.im)""", 2)
each("...another boss is not touched by it", MARK + """
n.AddManual("Король-лич") ANSWER = marked("Тюремщик", 2537, "Тюремщик", 16, "raid", 2481)""", 2)
each("the mark is taken back: the world boss the game does remember comes back by itself", """
function GetNumSavedWorldBosses() return 1 end
function GetSavedWorldBossInfo() return "Ша Злости", 691, MOCK.untilReset end
ASKED = 0 function RequestRaidInfo() ASKED = ASKED + 1 end
n.AddManual("Ша Злости") Fire("UPDATE_INSTANCE_INFO") settle()
local was = #db.kills
ASKED = 0 n.Journal.Forget(db.kills[1])
ANSWER = was .. " " .. #db.kills .. " " .. ASKED Fire("UPDATE_INSTANCE_INFO") settle() ANSWER = ANSWER .. " " .. #db.kills""", "1 0 1 1")

# ------------------------------------------------------------ Journal.lua, History.lua: a save file somebody edited
each("a hole in the journal, a broken record, a time as text: the sound records stay, nothing stops", """
ANSWER = #db.kills .. " " .. db.kills[#db.kills].id .. " " .. n.History.Summary().kills .. " " .. tostring(n.GetRemaining().state ~= nil)""", "3 d 3 true", before="""
MountSheetSyncDB.kills = { { id = "a", kind = "raid", boss = "One", char = "Эйра", time = time() - 50 }, false,
  [4] = { id = "c", kind = "raid", boss = "Two", char = "Эйра", time = tostring(time() - 40), weekEnd = "bad" }, [7] = { id = "d", kind = "raid", boss = "Three", char = "Эйра", time = time() - 30 } }""")
each("«History»: two characters of one name are told apart by the realm, the others keep the short name", """
for i = 1, 2 do
  local k = "Test-R" .. i
  db.chars[k] = { name = "Test", realm = "R" .. i, guid = k, classFile = "MAGE" }
  for _ = 1, i do n.History.Kill(db, { kind = "raid", charKey = k, char = "Test", time = time() }) end
end
n.History.Kill(db, { kind = "raid", charKey = MOCK.guid, char = MOCK.name, time = time() })
local s = {} for _, r in ipairs(n.History.Summary().chars) do s[#s + 1] = r.name .. " " .. r.kills end
ANSWER = table.concat(s, ", ")""", "Test-R1 1, Test-R2 2, Эйра 1")

each("...a drop with its time as text, a drop that is not one, a history without its parts", """
ANSWER = n.History.Summary().drops .. " " .. tostring(db.drops["999"] == nil) .. " " .. n.History.Summary().kills""", "1 true 1", before="""
MountSheetSyncDB.history = {}
MountSheetSyncDB.kills = { { id = "a", kind = "raid", boss = "One", char = "Эйра", time = time() - 50 } }
MountSheetSyncDB.drops = { ["168"] = { time = tostring(time() - 60), char = "Эйра", n = 3 }, ["999"] = true }""")

# ------------------------------------------------------------ Runs.lua: a hidden number of the fight
RUN = """
REAL = n.RunsOnKill
function run(id, diff, kind, enc)   -- a run for this one mount; enc: the number of the fight as the game gives it
  local m = row(id)
  db.journal = { instances = { { id = m.im, map = m.im, name = n.Shown(m, "place") } }, encounters = { { id = m.e[1], j = m.je, i = m.im } } }
  local r = { raw = m, id = m.id, kind = m.kind, e = m.e, je = m.je, im = m.im, d = m.d, p = m.p, amb = m.amb, names = m.names, n = 0, mount = m.mount, boss = m.boss }
  n.GetAttemptsList = function() return { r } end
  n.rev = n.rev + 1
  MOCK.inst = { id = m.im, type = kind, name = n.Shown(m, "place"), diff = diff, max = 25 }
  n.RunsOnZone() Advance(600) n.RunsOnKill(enc, diff, n.Shown(m, "boss")) settle()
  return #(n.Runs(n.ItemInstance(m)) or {})
end
"""
each("the number of the fight is hidden, the boss is not: the run ends with him all the same", RUN + 'ANSWER = run(363, 6, "raid", SECRET)', 1)
each("...the first message names nothing at all, the second one does", RUN + """
n.RunsOnKill = function() end   -- the run is measured by the events alone here
local m = row(363) run(363, 6, "raid", SECRET)""" + """
n.RunsOnKill = REAL Fire("ENCOUNTER_END", SECRET, SECRET, 6, 25, 1) Fire("BOSS_KILL", m.e[1], n.Shown(m, "boss")) settle()
ANSWER = #(n.Runs(n.ItemInstance(m)) or {}) .. " " .. #db.kills""", "1 1")
each("...also where two raids have a boss of this name, and when the number is 0 or none", RUN + """
row(168).amb = true ANSWER = run(168, 3, "raid", SECRET) .. run(168, 3, "raid", 0) .. run(168, 3, "raid", nil)""", "123")

# ------------------------------------------------------------ UI.Plan.lua: a pinned stop that is done
PLAN = """
u.Toggle() C = n.GetAllRemaining()[1] n.GetAllRemaining = function() return { C } end
function plan() u.SelectTab(6) u.StartPlan() settle() return u.state.planView end
function pinned() local out = 0 for _, r in ipairs(plan().list) do if r.stop and r.stop.pin then out = out + 1 end end return out end
function first() for _, r in ipairs(plan().list) do if r.stop then return r.stop.key end end end
"""
each("a pinned stop whose bosses are dead stays under «Not in the plan», where it can be unpinned: a raid of two sizes", PLAN + """
db.journal = { instances = { { id = 755, map = 615, name = "OS" } }, encounters = { { id = 1090, j = 1616, i = 755 } } }
local items = {}
for _, m in ipairs(n.CATALOG.items) do if m.id == 250 or m.id == 253 then items[#items + 1] = { item = m } end end
C.r.items = items
local key = first()
db.plan = { pin = { [key] = true }, out = true }
ALIVE = pinned() for _, r in ipairs(items) do r.done = true end
ANSWER = ALIVE .. " " .. pinned()""", "1 1")
each("...and when the program has the kill already", PLAN + """
local m = C.r.items[1].item
m.p = .01 n.ItemInstance = function() return 758 end n.RunAverage = function() return 300, 1 end
C.r.items = { { item = m } }
local key = first()
db.plan = { pin = { [key] = true }, out = true }
ALIVE = pinned() C.r.items, C.r.marked = {}, { m }
ANSWER = ALIVE .. " " .. pinned()""", "1 1")

each("a broken list of pins in the saves does not stop the plan", """
db.plan = { pin = { true }, skip = { 5 } }
db.chars["Весна-Ревущий фьорд"] = { name = "Весна", realm = "Ревущий фьорд", classFile = "MAGE", guid = "Player-1602-0000002", level = 80 }
n.rev = n.rev + 1 u.Toggle() u.SelectTab(6) u.StartPlan() settle() ANSWER = u.state.planView ~= nil""", True)

# ------------------------------------------------------------ the window
for sheet in both:
    how = "with the program" if sheet else "without it"
    e = game(sheet)
    w = Window(e)
    e.L.execute("""
    for i, name in ipairs({ "Торвин", "Весна" }) do db.chars[name .. "-Ревущий фьорд"] = { name = name, realm = "Ревущий фьорд", classFile = "MAGE", guid = "Player-1602-000000" .. i, level = 80 } end
    n.rev = n.rev + 1 u.state.selectedChar = nil u.Refresh(true) settle()""")
    own = [r for r in w.pool(CHAR) if r.elem.entry and r.elem.entry.current] or [r for r in w.pool(CHAR) if "Эйра" in plain(r.name._text)]
    own[0].MockClick(own[0], "RightButton")
    menu = e.g.MENUS[len(e.g.MENUS)]["items"]
    removed = [menu[i] for i in range(1, len(menu) + 1) if menu[i].text == e.L.eval("n.L.roster_remove")]
    removed[0].cb()
    e.L.execute("settle()")
    rows = [x for x in w.char_rows()]
    check("the character you play is taken off the list: the window goes to all the others, %s" % how,
          not any("Эйра" in r[0] for r in rows) and rows[0][2] and e.L.eval("u.state.selectedChar") is not None, (rows, e.L.eval("u.state.selectedChar")))
    e.L.execute("u.state.selectedChar = nil u.SelectTab(1) u.Refresh(true) settle()")
    check("...its own list is not shown either, %s" % how, "Персонажа «Эйра» нет в списке" in plain(e.L.eval("u.state.emptyText._text")) and not w.pool(ROW),
          (e.L.eval("u.state.emptyText._text"), w.shown_rows()[:3]))

e = game(False)
w = Window(e)
w.tab(2)
line = next(b for b in w.pool(ROW) if b.elem.attempt)
line.MockClick(line, "RightButton")
e.L.execute("""
EDIT = MountSheetSyncAttemptsFrame
for _, r in ipairs(ALL_REGIONS) do
  if r._parent == EDIT and r._type == "EditBox" then BOX = r end
  if r._parent == EDIT and r._type == "Button" and r._text == n.L.button_save_attempts then SAVE = r end
end
function typed(text) BOX:SetText(text) BOX:GetScript("OnTextChanged")(BOX) return SAVE:IsEnabled() and true or false end
""")
check("a number nobody would take cannot be saved", [e.L.eval('typed("%s")' % x) for x in ("100000", "100001", "999999", "", "0")] == [True, False, False, False, True])

TIME = """
n.ShowHidden() db.showKilled = false u.Toggle() u.SelectTab(1)
for _, v in ipairs(n.GetRemaining().items) do if v.item.kind == "raid" and not v.done then ITEM = v.item break end end
n.AddManual(n.Shown(ITEM, "boss")) settle() u.Refresh()
function tip()
  for _, b in ipairs(u.state.listBox._pool) do
    if b._shown and b.elem.done then
      b:GetScript("OnEnter")(b) local s = table.concat(GameTooltip.lines, "|") b:GetScript("OnLeave")(b)
      local at = s:find(n.FormatDuration(n.NextTry(ITEM)), 1, true)
      if s:find("снова", 1, true) then return at ~= nil end
    end
  end
end
local early = tip()
MOCK.now, MOCK.untilReset = MOCK.now + 7200, MOCK.untilReset - 7200
u.state.frame:GetScript("OnUpdate")(u.state.frame, 31)
ANSWER = tostring(early) .. " " .. tostring(tip())"""
each("a killed boss: «again in …» of its tooltip goes on counting while the window is open", TIME, "true true")

# ------------------------------------------------------------ Collection.lua: the Adventure Guide without one name
each("a boss of the guide whose name the game has not loaded yet: those after him are read, and the guide is read again later", """
EJ_GetNumTiers = function() return 1 end EJ_SelectTier = function() end
EJ_GetInstanceByIndex = function(i) if i == 1 then return 44, "Raid" end end
EJ_GetEncounterInfoByIndex = function(i)
  if i <= 3 then return (i ~= 2 or READY) and "Boss" .. i or nil, nil, 100 + i, nil, nil, nil, 200 + i end
end
n.ScanJournal(true) local was, whole = #n.GetDB().journal.encounters, n.GetDB().journal.tierChecked
READY = true n.ScanJournal()
ANSWER = was .. " " .. tostring(whole and true or false) .. " " .. #n.GetDB().journal.encounters""", "2 false 3")
each("...also when of such a boss only the number of the fight is known", """
EJ_GetNumTiers = function() return 1 end EJ_SelectTier = function() end
EJ_GetInstanceByIndex = function(i) if i == 1 then return 44, "Raid" end end
EJ_GetEncounterInfoByIndex = function(i)
  if i <= 3 then local all = i ~= 2 or READY return all and "Boss" .. i or nil, nil, all and 100 + i or nil, nil, nil, nil, 200 + i end
end
n.ScanJournal(true) local was = #n.GetDB().journal.encounters
READY = true n.ScanJournal()
ANSWER = was .. " " .. #n.GetDB().journal.encounters""", "2 3")
each("...and in the icon of the guide's page the bosses after him keep their lines", """
local info, hook = CreateFrame("Frame", nil, UIParent)
EncounterJournal = { encounter = { info = info } }
function EncounterJournal_DisplayEncounter() end
function EncounterJournal_DisplayInstance() end
hooksecurefunc = function(name, fn) if name == "EncounterJournal_DisplayInstance" then hook = fn end end
Fire("ADDON_LOADED", "Blizzard_EncounterJournal")
n.BossHint = function(name) return name == "Ловчий Аттумен" and { { kind = "raid", name = "Полночь", p = .01, n = 0 } } or {} end
function EJ_GetEncounterInfoByIndex(i) if i == 1 then return nil, nil, 101 elseif i == 2 then return "Ловчий Аттумен", nil, 2435 end end
hook(1193) ANSWER = false
for _, r in ipairs(ALL_REGIONS) do if r._parent == info and r._type == "Button" and r:IsShown() then ANSWER = true end end""", True)

# ------------------------------------------------------------ Check.lua, SelfTest.lua: a check looks and changes nothing
each("/mss check leaves the marks of the Darkshore and Arathi rares as they are", """
n.RememberCharacter()
C_ContributionCollector = { GetState = function() return 1 end }
C_QuestLog = { IsQuestFlaggedCompleted = function() return false end }
local id, c = next(n.FRONT_RARES), n.CharInfo(n.GetPlayer().key)
c.front = { [id] = time() - 600 }
local was = n.FrontTaken(id, n.GetPlayer().key) n.SelfCheck()
ANSWER = tostring(was and true or false) .. " " .. tostring(c.front[id] ~= nil)""", "true true")
each("/mss check right after the login: the guide is not read yet, and that is no fault; a minute later it would be", """
n.GetDB().journal, n.journalAsked = nil, nil
local function line() return n.SelfCheck():match("%[(..)%] journal:") end
local early = line() n.journalAsked = true ANSWER = early .. " " .. line()""", "-- !!")
here = Path(__file__).parent
test = {"__file__": str(here / "test_addon_selftest.py"), "__name__": "selftest"}
exec((here / "test_addon_selftest.py").read_text(encoding="utf-8").split("report = g.test()")[0], test)
parts.append(test["env"])
L = test["L"]
L.execute("""
local fn, hide = C_MountJournal.GetMountInfoByID, {}
for _, m in ipairs(ns.CATALOG.mounts) do if m.id and not m.soon and fn(m.id) then TARGET = m.id break end end
local was = issecretvalue
issecretvalue = function(v) return v == hide or was(v) end
C_MountJournal.GetMountInfoByID = function(id)
  if id == TARGET then return (function(_, ...) return hide, ... end)(fn(id)) end
  return fn(id)
end
local day = flat(db.usage or {})
REP = test():match("[^\\n]*catalog: [^\\n]*") or ""
SAME = day == flat(db.usage or {}) and ns.Count ~= nil
ns.Count("open") COUNTS = day ~= flat(db.usage or {})
""")
check("/mss test: a mount whose name the game hides is not called missing", "!%d" % L.eval("TARGET") not in L.eval("REP") and "catalog" in L.eval("REP"), L.eval("REP"))
check("...the window it opens is not counted as used, and the counting goes on afterwards", L.eval("SAME") and L.eval("COUNTS"), L.eval("flat(db.usage or {})"))

# ------------------------------------------------------------ Guild.lua: a damaged message
guild = {"__file__": str(here / "test_addon_guild.py"), "__name__": "guild"}
exec((here / "test_addon_guild.py").read_text(encoding="utf-8").split("sender = client")[0], guild)
e = guild["client"]("B")
parts.append(e)
e.L.execute("""
G.Save({ true, true }) receive("1:S:117:0:0:0:0:") WAS = G.Count(117) tick(2)
receive("1:S:117:117,117:200:1,2:0:") receive("1:S:118:0:0:0:0:")
NOW = G.Count(117) .. " " .. G.Count(118)
receive("1:S:117:0:0:0:0:") AGAIN = G.Count(117)
""")
check("a guild message that cannot be read does not silence the next one; the limit of one a second holds", (e.L.eval("WAS"), e.L.eval("NOW"), e.L.eval("AGAIN")) == (1, "0 1", 0),
      [e.L.eval(x) for x in ("WAS", "NOW", "AGAIN")])

for e in parts[1:]:
    wrong = [x for x in e.chat().split("\n") if "ошибка:" in x] + ((e.L.guard.errors() if e.L.guard else []) or [])
    if wrong:
        check("no errors on the way", False, wrong)
first.finish()
