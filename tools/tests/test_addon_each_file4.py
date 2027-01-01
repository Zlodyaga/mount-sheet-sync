"""Mount Sheet Sync 3.3.0: the branches no check had run - every /mss command, the right-click menus, the plan and the group window
for other characters, the messages of «Left», the weekly report (31.12.2026).

    python3 test_addon_each_file4.py
"""
from addon_env import start

env = start()
check, parts = env.check, [env]


def fresh(**kw):
    e = start(**kw)
    parts.append(e)
    e.L.execute(HELP)
    return e.L


HELP = """
ns, db, UI, S = MSS_NS, MountSheetSyncDB, MSS_NS.UI, MSS_NS.UI.state
FROM = #CHAT
function Say(line)   -- what /mss <line> answers
  FROM, RELOADED = #CHAT, false
  SlashCmdList.MOUNTSHEETSYNC(line)
  RunTimers()
  local out = {}
  for i = FROM + 1, #CHAT do out[#out + 1] = CHAT[i] end
  return table.concat(out, "\\n")
end
function Has(text, key) return text:find(ns.L[key]:match("^[^%%]+"), 1, true) ~= nil end
function Row(test)   -- the shown row whose element answers the test
  for _, r in ipairs(ALL_REGIONS) do local el = rawget(r, "elem") if el and r._shown and r._scripts.OnClick and test(el) then return r end end
end
function Menu(test)   -- its right-click menu
  local r = Row(test)
  if not r then return nil end
  MENUS = {}
  r._scripts.OnClick(r, "RightButton")
  return MENUS[1] and MENUS[1].items
end
function Pick(items, key) for _, m in ipairs(items or {}) do if m.text == ns.L[key] then return m end end end
"""

# ------------------------------------------------------------ /mss: every command answers and does what it says
env.L.execute(HELP)
L = env.L
L.execute("""
OUT = {}
OUT.mode = Has(Say("mode"), "mode_program") and Has(Say("mode Local"), "mode_program") and db.mode == "program" and not RELOADED
Say("mode local") OUT.modeSet = db.mode == "local" and RELOADED
Say("mode program") OUT.modeBack = db.mode == "program" and RELOADED
OUT.list0 = Has(Say("list"), "log_empty")
OUT.add0 = Has(Say("add"), "manual_need_boss")
Say("add Ша Злости") OUT.add = #db.kills == 1 and db.kills[1].boss == "Ша Злости"
Say("add Ша Злости") OUT.add2 = #db.kills == 1
for i = 1, 14 do db.kills[#db.kills + 1] = { id = "k" .. i, char = "Эйра", kind = "raid", boss = "Босс " .. i, time = time() - 86400 * 20 + i, weekEnd = 1 } end
local function lines(text) local n = 0 for _ in text:gmatch("\\n") do n = n + 1 end return n end
OUT.list = lines(Say("list")) .. " " .. lines(Say("list 3")) .. " " .. lines(Say("list 999")) .. " " .. lines(Say("list -4")) .. " " .. lines(Say("list x"))
OUT.scan = Has(Say("scan"), "scan_start")
OUT.quiet = Has(Say("quiet"), "quiet_on") and db.quiet == true and Has(Say("help"), "help_quiet_off")
OUT.loud = Has(Say("quiet"), "quiet_off") and db.quiet == nil and Has(Say("help"), "help_quiet_on")
OUT.tip = Say("tip"):find("on", 1, true) ~= nil and ns.tipDebug == true and Say("tip"):find("off", 1, true) ~= nil and ns.tipDebug == false
OUT.sync = Has(Say("sync"), "sync_reload") and RELOADED
OUT.clear = Say("clear"):find("14", 1, true) ~= nil and #db.kills == 1
OUT.chars = Has(Say("chars"), "chars_title") and MountSheetSyncRoster:IsShown()
OUT.word = Has(Say("what"), "help_version")
OUT.rarity = Has(Say("rarity"), "rarity_none") or Say("rarity") ~= ""
local kills = #db.kills
Say("drop") OUT.drop = #db.kills == kills and next(db.drops or {}) == nil
""")
for key, what in (
    ("mode", "/mss mode without a known word only tells the mode"),
    ("modeSet", "/mss mode local: kept, and the interface reloads"),
    ("modeBack", "/mss mode program: back"),
    ("list0", "/mss list: the log is empty"),
    ("add0", "/mss add without a name asks for it"),
    ("add", "/mss add writes a mark"),
    ("add2", "...once a week"),
    ("scan", "/mss scan answers"),
    ("quiet", "/mss quiet: off, and the help offers to turn it on"),
    ("loud", "...and on again"),
    ("tip", "/mss tip: on and off"),
    ("sync", "/mss sync reloads"),
    ("clear", "/mss clear: the old records, not this week's"),
    ("chars", "/mss chars: the characters in the chat and the window with ticks"),
    ("word", "an unknown word: the help"),
    ("rarity", "/mss rarity without Rarity answers"),
    ("drop", "/mss drop writes nothing"),
):
    check(what, L.eval("OUT.%s" % key) is True, L.eval("tostring(OUT.%s)" % key) + "\n" + env.chat()[-300:])
check("/mss list: ten, as many as asked, all of them, never less than one", L.eval("OUT.list") == "10 3 15 1 10", L.eval("OUT.list"))

# ------------------------------------------------------------ the right-click menus
MOUNTS = """
ME = ns.GetPlayer()
db.collection = { ids = {}, names = {}, mounts = {}, collected = 0 }
for _, m in ipairs(ns.GetAttemptsList()) do if m.kind == "raid" and m.id and m.id ~= 247 then A = m break end end
function Kill(m, ago) db.kills[#db.kills + 1] = { id = "k" .. #db.kills, char = ME.name, charKey = ME.key, kind = m.kind == "raid" and "raid" or "party", boss = m.boss, journalEncounterID = m.je,
  encounterID = m.e and m.e[1], difficultyID = m.d and m.d[1], time = time() - (ago or 60), weekEnd = ns.WeekEnd() } ns.rev = ns.rev + 1 end
OWNED = {}
do
  local get = C_MountJournal.GetMountInfoByID
  C_MountJournal.GetMountInfoByID = function(id)
    if OWNED[id] then return OWNED[id], 1, 1, false, true, 1, false, false, nil, false, true, id end
    return get(id)
  end
end
function Learn(m) OWNED[m.id] = m.name or m.mount Fire("NEW_MOUNT_ADDED", m.id) RunTimers() end
"""
L = fresh(with_sheet=False)
L.execute(MOUNTS + """
Kill(A.raw) Learn(A)
UI.Toggle() UI.SelectTab(5) RunTimers()
local function drop(el) return el.drop end
local function state() for _, d in ipairs(ns.GetDrops()) do if d.id == A.id then return tostring(d.bought or false) .. ":" .. tostring(ns.History.Summary().drops) end end end
FELL = state()
local m = Menu(drop) TITLE = m[1].text == A.name and m[2].text == ns.L.menu_bought
m[2].cb() RunTimers() BOUGHT = state()
m = Menu(drop) BACK = m[2].text == ns.L.menu_fell
m[2].cb() RunTimers() AGAIN = state()
""")
check("Dropped, right click: 'acquired' and back, the count of History with it",
      L.eval("FELL .. ' ' .. BOUGHT .. ' ' .. AGAIN") == "false:1 true:0 false:1" and L.eval("TITLE and BACK"), L.eval("FELL .. ' ' .. BOUGHT .. ' ' .. AGAIN"))

# the runs behind a row of Attempts: the number, a run counted or not, a run deleted
L = fresh(with_sheet=False)
L.execute(MOUNTS + """
ns.ItemInstance = function(m) return m.kind == "raid" and 758 or nil end   -- the guide of the mock has no raids
UI.Toggle() UI.SelectTab(3) RunTimers()
local function first(el) return el.attempt and el.attempt.kind == "raid" end
A = Row(first).elem.attempt
local inst = 758
db.runs = { [tostring(inst)] = {
  { start = time() - 90000, secs = 600, char = "Эйра", owner = ME.key, kills = 1 },
  { start = time() - 9000, secs = 1200, char = "Эйра", owner = ME.key, kills = 1 },
  { start = time() - 900, secs = 9000, char = "Эйра", owner = ME.key, kills = 1, long = true } } }
ns.runsRev = (ns.runsRev or 0) + 1
local function mine(el) return el.attempt and el.attempt.id == A.id end
local function avg() return math.floor((ns.RunAverage(inst) or 0) + 0.5) end
local m = Menu(mine)
OUT = { avg() }
OUT[#OUT + 1] = #m[3].items
NAMES = m[3].items[1].text .. " / " .. m[3].items[3].text
local long, short = m[3].items[1].items, m[3].items[3].items
OUT[#OUT + 1] = tostring(long[1].on())
long[1].cb() OUT[#OUT + 1] = avg()
OUT[#OUT + 1] = tostring(long[1].on())
long[1].cb() OUT[#OUT + 1] = avg()
short[1].cb() OUT[#OUT + 1] = avg()
short[2].cb() OUT[#OUT + 1] = #ns.Runs(inst) .. "/" .. avg()
m = Menu(mine) m[2].cb() RunTimers()
OUT = table.concat(OUT, " ")
""")
check("Attempts, right click: the runs, newest first; a long one counts only when ticked; one is deleted",
      L.eval("OUT") == "900 3 false 3600 true 900 1200 2/1200", L.eval("OUT") + " " + L.eval("NAMES"))
check("...a long run says so", L.eval("NAMES:find(ns.L.runs_long, 1, true) ~= nil and not NAMES:match('/.*$'):find(ns.L.runs_long, 1, true)"), L.eval("NAMES"))

# ------------------------------------------------------------ the plan and the group window for a character that is not played now
WORLD = """
Enum = { UIMapType = { Continent = 2 } }
C_Map = { GetBestMapForUnit = function() return 85 end, GetPlayerMapPosition = function() end,
  GetMapInfo = function(id) return { mapID = id, mapType = 3, name = "Zone" .. id } end, GetMapChildrenInfo = function() return {} end }
db.journal = { instances = { { map = 1712, id = 946, name = "Antorus" }, { map = 603, id = 759, name = "Ulduar" }, { map = 2217, id = 1180, name = "Nyalotha" } }, encounters = {} }
ALT = db.chars["Элтара-Ревущий фьорд"].guid
db.chars["Элтара-Ревущий фьорд"].level, db.chars["Эйра-Ревущий фьорд"].level = 90, 90
ns.rev = ns.rev + 1
"""
L = fresh(with_sheet=False)
L.execute(WORLD + """
db.plan = { min = 0, all = true }
UI.Toggle() UI.SelectTab(6)
db.plan.out = true
function Look(been, stats)   -- the stops of the other character behind a story; who is named as not having been there yet
  local c = ns.CharInfo(ALT)
  c.been, c.stats = been, stats
  ns.rev = ns.rev + 1
  UI.StartPlan(true)
  for i = 1, 40 do RunTimers() end
  local got, out = {}, {}
  for _, el in ipairs(S.planView.list) do
    local t = el.stop
    if t and not t.current and (t.inst == 946 or t.inst == 1180) then got[t.inst] = (got[t.inst] or 0) + 1 end
    if el.closed and el.tip[1]:find("Элтара", 1, true) then out[el.instance] = (out[el.instance] or 0) + 1 end
  end
  return (got[946] or 0) .. " " .. (got[1180] or 0) .. ", " .. (out[946] or 0) .. " " .. (out[1180] or 0)
end
OUT = { Look(), Look(nil, { [12118] = 5 }), Look(nil, { [11957] = 1 }), Look({ [1180] = true }) }
""")
check("plan: the other character has never been to Antorus and Ny'alotha: no stops, both are named as left out",
      L.eval("OUT[1]") == "0 0, 2 1", L.eval("OUT[1]"))
check("...kills in the Raid Finder prove nothing: it carries there anybody", L.eval("OUT[2]") == "0 0, 2 1", L.eval("OUT[2]"))
check("...a kill on normal: the three difficulties of Antorus are there, Ny'alotha is not", L.eval("OUT[3]") == "3 0, 0 1", L.eval("OUT[3]"))
check("...a visit to Ny'alotha the addon saw: the other way round", L.eval("OUT[4]") == "0 1, 2 0", L.eval("OUT[4]"))
L.execute("""
local function stop(out) return function(el) return el.stop and el.stop.key and el.stop.current and (el.out or false) == out end end
db.plan.min = 30 UI.StartPlan(true) for i = 1, 40 do RunTimers() end
local r = Row(stop(false)) KEY = r.elem.stop.key
local m = Menu(function(el) return el.stop and el.stop.key == KEY end)
Pick(m, "plan_skip").cb() for i = 1, 40 do RunTimers() end
SKIPPED = db.plan.skip[KEY] ~= nil and db.plan.out == true
m = Menu(function(el) return el.stop and el.stop.key == KEY end)
OFFER = m and Pick(m, "plan_pin_back") ~= nil and Pick(m, "plan_unskip") ~= nil and Pick(m, "plan_pin") == nil
Pick(m, "plan_pin_back").cb() for i = 1, 40 do RunTimers() end
BACK = db.plan.pin[KEY] == true and db.plan.skip[KEY] == nil
r = Row(function(el) return el.stop and el.stop.key == KEY end)
PINNED = r ~= nil and r.elem.stop.pin == true and not r.elem.out
""")
check("plan: skipped today, then 'pin and take back' from the same menu", L.eval("SKIPPED and OFFER and BACK and PINNED"),
      L.eval("tostring(SKIPPED)..tostring(OFFER)..tostring(BACK)..tostring(PINNED)"))

L = fresh(with_sheet=False)
L.execute(WORLD + """
GetAchievementInfo = function(id) return id, "Glory " .. id, 0, false end
local function goals(other)
  for _, c in ipairs(ns.GetAllRemaining()) do if (c.current or false) ~= other then return ns.GroupGoals(c, true) end end
end
local ulduar, both = 0, nil
for _, t in ipairs(goals(false)) do if t.section == 1 and t.m.ach and t.map == 603 then ulduar, both = ulduar + 1, t.also end end
ONE = ulduar .. " " .. tostring(both ~= nil)
db.guildOld = true
local function antorus() local n = 0 for _, t in ipairs(goals(true)) do if t.map == 1712 then n = n + 1 end end return n end
db.personalAccess = nil local unknown = antorus()
db.personalAccess = { [ALT] = { [946] = true } }
SEEN = unknown .. " " .. tostring(antorus() > 0)
""")
check("group: Glory of the Ulduar Raider gives two mounts: one card with both", L.eval("ONE") == "1 true", L.eval("ONE"))
check("group: old raids behind the story only for a character that is known to be let in", L.eval("SEEN") == "0 true", L.eval("SEEN"))

# ------------------------------------------------------------ what «Left» says when there is nothing to list
L = fresh(with_sheet=False)
L.execute("""
KEY = "Эйра-Ревущий фьорд"
UnitLevel = nil
db.collection = { ids = {}, names = {}, mounts = {}, collected = 0 }
UI.Toggle() UI.SelectTab(1) UI.SelectChar(nil)
function Rows() local list = {} for _, r in ipairs(ALL_REGIONS) do local el = rawget(r, "elem") if el and r._shown and el.text then list[#list + 1] = el end end return list end
function Says()   -- which of the messages are among the rows
  ns.BuildStandalone() ns.rev = ns.rev + 1 UI.Refresh() RunTimers()
  local out = {}
  for _, el in ipairs(Rows()) do
    for _, k in ipairs({ "left_allearly", "left_alloff", "left_norows", "left_alldone", "left_shown_done", "all_empty" }) do
      if el.text:find(ns.L[k]:match("^[^%%]+"), 1, true) then out[#out + 1] = k end
    end
  end
  return #out > 0 and table.concat(out, " ") or "-"
end
function Level(n) db.chars[KEY].level = n ns.rev = ns.rev + 1 end
function Done(char, key)   -- every raid, dungeon and world boss of the list is killed this week
  for _, e in ipairs(ns.GetRemaining().items) do
    local m = e.item
    for _, d in ipairs(e.done and {} or m.sep and { 14, 15, 16 } or { m.d and m.d[1] or 0 }) do
      db.kills[#db.kills + 1] = { id = "d" .. #db.kills, char = char, charKey = key, kind = m.kind == "dungeon" and "party" or m.kind, boss = m.boss, encounterID = m.e and m.e[1],
        journalEncounterID = m.je, difficultyID = d > 0 and d or nil, instanceMapID = m.im, time = time() - 5, weekEnd = ns.WeekEnd() }
    end
  end
  for _, e in ipairs(ns.GetRemaining().items) do   -- a row for "any boss" has no boss of its own
    if not e.done and not e.repeatable and (e.item.kind == "raid" or e.item.kind == "dungeon") then ns.AddPlan(e.item, "row", false, nil, true) end
  end
end
OUT = {}
OUT[1] = Says()
Level(10) OUT[2] = Says()
ns.ToggleHidden("rare")
for _, e in ipairs(ns.GetRemaining().items) do if e.item.src ~= "reward" then ns.AddPlan(e.item, "row", false, nil, true) end end   -- Timewalking: open from level 10
OUT[3] = Says()
Level(90) Done("Эйра", ns.GetPlayer().key) OUT[4] = Says()
Advance(8 * 86400) MOCK.untilReset = 86400 OUT[5] = Says()
-- nothing is missing any more
for _, m in ipairs(ns.CATALOG.items) do if m.id then db.collection.ids[#db.collection.ids + 1] = m.id end end
OUT[6] = Says() .. "/"
ns.ToggleHidden("rare") OUT[6] = OUT[6] .. Says()
UI.SelectChar(ns.UI.private.ALL_CHARS) OUT[7] = Says()
OUT = table.concat(OUT, ", ")
""")
check("Left: too early for everything also with a row switched off, all shown done, nothing to do at all - each in its own words",
      L.eval("OUT") == "-, -, left_allearly, left_shown_done, -, -/left_norows, all_empty", L.eval("OUT"))

# ------------------------------------------------------------ the weekly report with several mounts
L = fresh(with_sheet=False)
L.execute(MOUNTS + """
db.history = nil db.kills = {} db.drops = {}
ns.History.Init(db)
local list = {}
for _, m in ipairs(ns.GetAttemptsList()) do   -- the same chance for all: then the fewest attempts are the luckiest
  if m.id and m.id ~= 247 and #list < 7 and (not list[1] or m.p == list[1].p) then list[#list + 1] = m end
end
local owner = { key = ME.key, name = ME.name }
for i, m in ipairs(list) do
  ns.History.Drop(db, m.id, time() - i * 60, ME.key, ME.name)
  db.drops[tostring(m.id)] = { time = time() - i * 60, char = ME.name, owner = ME.key, n = i * 10 }
end
WEEK = ns.WeekEnd()
Advance(4 * 86400) MOCK.untilReset = 7 * 86400 - 86400
ns.rev = ns.rev + 1
UI.Toggle() RunTimers()
UI.Weekly(false) RunTimers()
local shown, texts = S.weekly:IsShown(), {}
for _, r in ipairs(ALL_REGIONS) do if r._type == "FontString" and r._shown and type(r._text) == "string" then texts[r._text] = true end end
local names = 0
for i, m in ipairs(list) do if texts[m.name] then names = names + 1 end end
OUT = tostring(shown) .. " " .. names .. " " .. tostring(texts[ns.L.hist_fast] or false) .. " " .. tostring(texts[ns.L.hist_long] or false)
FAST, LONG = nil, nil
for t in pairs(texts) do   -- the name alone is among the seven names too
  if t:find(list[1].name, 1, true) and t:find("10", 1, true) then FAST = t end
  if t:find(list[7].name, 1, true) and t:find("70", 1, true) then LONG = t end
end
S.weekly.copy._scripts.OnClick(S.weekly.copy) RunTimers()
TEXT = S.weekly.box:GetText()
local all = true for _, m in ipairs(list) do all = all and TEXT:find(m.name, 1, true) ~= nil end
COPY = all and TEXT:find(" 7 ", 1, true) ~= nil and FAST ~= nil and LONG ~= nil
""")
check("the weekly report with seven mounts: all of them by name, the luckiest and the longest", L.eval("OUT") == "true 7 true true" and L.eval("COPY"), L.eval("OUT"))

# ------------------------------------------------------------ a plan too big to weigh every pair: still complete, the pinned ones in it
L = fresh(with_sheet=False)
L.execute("""
local function road(a, b) return a and a.char ~= b.char and 330 or (a and a.zone or 0) == b.zone and 60 or 360 end
function Big(limit, every)
  local rows = {}
  for i = 1, 900 do rows[i] = { index = i, char = math.floor((i - 1) / 45), current = i <= 45 or nil, zone = math.floor((i - 1) / 5), seconds = 300 + i % 7 * 60, drops = { [i % 40 + 1] = .01 }, pin = every and i % every == 0 or nil } end
  local r = ns.Plan(rows, road, limit)
  local seen, closed, last, twice, pins = {}, {}, nil, 0, 0
  for _, t in ipairs(r.order) do
    if seen[t] or t.char ~= last and closed[t.char] then twice = twice + 1 end
    if last and t.char ~= last then closed[last] = true end
    seen[t], last = true, t.char
    if t.pin then pins = pins + 1 end
  end
  return #r.order .. " " .. twice .. " " .. pins .. " " .. tostring(limit == nil or r.seconds <= limit) .. " " .. tostring(r.over)
end
ALL, SOME = Big(nil), Big(200000, 90)
""")

check("a plan of 900 stops: all of them, each once, each character once", L.eval("ALL") == "900 0 0 true nil", L.eval("ALL"))
check("...with ten pinned and a limit: they are in it, within the time", L.eval("SOME:match(' 0 10 true nil$') ~= nil and tonumber(SOME:match('^%d+')) > 300"), L.eval("SOME"))

# ------------------------------------------------------------ the way inside a zone: a portal gives no "zone changed" event
L = fresh(with_sheet=False)
L.execute("""
Enum = Enum or {} Enum.UIMapType = { Continent = 2, Zone = 3 } Enum.SuperTrackingMapPinType = { AreaPOI = 1 }
HERE, PIN, WAY = 85, nil, nil
local info = { [75] = { mapID = 75, name = "Caverns", parentMapID = 71, mapType = 5 }, [71] = { mapID = 71, name = "Tanaris", parentMapID = 12, mapType = 3 },
  [85] = { mapID = 85, name = "Orgrimmar", parentMapID = 12, mapType = 3 }, [12] = { mapID = 12, name = "Kalimdor", parentMapID = 946, mapType = 2 } }
C_Map = { GetMapInfo = function(id) return info[id] end, GetBestMapForUnit = function() return HERE end,
  GetMapChildrenInfo = function() return { { mapID = 71, mapType = 3 }, { mapID = 75, mapType = 5 } } end,
  CanSetUserWaypointOnMap = function(map) return map ~= SHUT end, SetUserWaypoint = function(p) WAY = p end, GetUserWaypoint = function() return WAY end,
  GetMapRectOnMap = function() return nil end }
C_EncounterJournal = { GetDungeonEntrancesForMap = function(map) return map == 75 and { { journalInstanceID = 187, areaPoiID = 99, position = { x = 0.6, y = 0.4 }, name = "Dragon Soul" } } or {} end }
UiMapPoint = { CreateFromCoordinates = function(map, x, y) return { uiMapID = map, position = { x = x, y = y } } end }
C_SuperTrack = { SetSuperTrackedUserWaypoint = function() end, SetSuperTrackedMapPin = function(_, id) PIN = id end, GetSuperTrackedMapPin = function() return 1, PIN end,
  IsSuperTrackingAnything = function() return true end, IsSuperTrackingUserWaypoint = function() return true end }
SOUL = { instance = 187, placeName = "Dragon Soul" }
FROM = #CHAT
UI.private.ShowRoute(SOUL)
local first = WAY and WAY.uiMapID == 71 and not PIN
Advance(2) RunTimers()
local still = not PIN
HERE = 75 Advance(2) RunTimers()
OUT = tostring(first) .. " " .. tostring(still) .. " " .. tostring(PIN)
PIN = nil Advance(4) RunTimers() OUT = OUT .. " " .. tostring(PIN)
-- the player puts a pin of its own elsewhere before getting there: it is not taken away
HERE, WAY = 85, nil UI.private.ShowRoute(SOUL)
WAY = { uiMapID = 71, position = { x = 0.1, y = 0.1 } } HERE = 75 Advance(2) RunTimers()
OUT = OUT .. " " .. tostring(PIN)
-- no pin can stand on the zone's map: said, nothing waits
HERE, WAY, SHUT, FROM = 85, nil, 71, #CHAT UI.private.ShowRoute(SOUL)
OUT = OUT .. " " .. tostring(WAY) .. " " .. tostring(Has(CHAT[#CHAT], "route_none"))
HERE, SHUT = 75, nil Advance(2) RunTimers()
OUT = OUT .. " " .. tostring(PIN)
""")
check("a raid inside a zone: first the cave's mouth, then - with no event from the game - the raid itself; the player's own pin wins; no pin possible - said",
      L.eval("OUT") == "true true 99 nil nil nil true nil", L.eval("OUT"))

# ------------------------------------------------------------ kills from Rarity: asked first, from the settings
L = fresh(with_sheet=False)
L.execute("""
ASKED, IMPORTED = nil, 0
StaticPopup_ShowCustomGenericConfirmation = function(d) ASKED = d end
local rarity = ns.RarityImport
ns.RarityImport = function(yes, quiet) if yes then IMPORTED = IMPORTED + 1 return 3 end return NEW end
NEW = nil UI.ConfirmRarity() local none = ASKED
NEW = 0 UI.ConfirmRarity() none = none or ASKED
NEW = 3 UI.ConfirmRarity()
OUT = tostring(none) .. " " .. tostring(ASKED ~= nil and (ASKED.text .. ""):find("3", 1, true) ~= nil) .. " " .. IMPORTED
ASKED.callback() OUT = OUT .. " " .. IMPORTED
-- a client without that function: the older window with the same question
ASKED, StaticPopup_ShowCustomGenericConfirmation, StaticPopupDialogs = nil, nil, {}
StaticPopup_Show = function(which) ASKED = StaticPopupDialogs[which] end
UI.ConfirmRarity() ASKED.OnAccept() OUT = OUT .. " " .. IMPORTED
ns.RarityImport = rarity
""")
check("Rarity: nothing new - no question; three new ones - asked, taken over only after a yes, in both kinds of the game's window",
      L.eval("OUT") == "nil true 0 1 2", L.eval("OUT"))

# ------------------------------------------------------------ the line at login names what is left of the count
L = fresh(with_sheet=False)
L.execute("""
UnitLevel = nil
db.chars["Эйра-Ревущий фьорд"].level = 90
db.collection = { ids = {}, names = {}, mounts = {}, collected = 0 }
ns.BuildStandalone() ns.rev = ns.rev + 1
function Note() local n = #CHAT ns.LoginNote() return CHAT[n + 1] or "-" end
function Off(kind) for _, e in ipairs(ns.GetRemaining().items) do if e.item.kind == kind and e.item.src ~= "reward" then ns.AddPlan(e.item, "row", false, nil, true) end end ns.BuildStandalone() ns.rev = ns.rev + 1 end
OUT = { Note() }
Off("raid") Off("dungeon") OUT[2] = Note()
ns.ToggleHidden("world") ns.rev = ns.rev + 1 OUT[3] = Note()
local r = ns.GetRemaining()
for _, e in ipairs(r.items) do if ns.InCount(e) and not e.done then FIRST = FIRST or e.item.boss end end
for _, e in ipairs(r.items) do e.done = e.done or ns.InCount(e) end r.left = 0
local get = ns.GetRemaining ns.GetRemaining = function() return r end OUT[4] = Note() ns.GetRemaining = get
""")
out = [str(L.eval("OUT[%d]" % i)) for i in range(1, 5)]
check("at login: the first raid's name; only world bosses and rares left - the boss itself, never an achievement or a 100% rare; all done - said so",
      "например, Каражан." in out[0] and "например, Ша Злости." in out[1] and "например, %s." % L.eval("FIRST") in out[2] and "Исхак" in out[2] and "всё убито" in out[3], out)

# ------------------------------------------------------------ a bank character of level 1-9: Timewalking is not for it either
L = fresh(with_sheet=False)
L.execute("""
UnitLevel = nil
db.collection = { ids = {}, names = {}, mounts = {}, collected = 0 }
function At(level)
  db.chars["Эйра-Ревущий фьорд"].level = level ns.BuildStandalone() ns.rev = ns.rev + 1
  local r, row, early = ns.GetRemaining(), "-", false
  for _, e in ipairs(r.items) do if e.item.id == 781 then row = ns.LevelText(e.item) end end
  for _, e in ipairs(r.early) do early = early or e.item.id == 781 end
  local n = #CHAT ns.LoginNote()
  return r.total .. " " .. row .. " " .. tostring(early) .. " " .. (#CHAT - n)
end
OUT = At(9) .. " / " .. At(10):gsub("^%d+ ", "")
""")
check("Timewalking is open from level 10: a character of level 9 has nothing left and hears nothing at login", L.eval("OUT") == "0 - true 0 / Уровень: от 10-го. false 1", L.eval("OUT"))

for e in parts:
    check("no errors", not e.L.guard.errors() and "ошибка:" not in e.chat(), (e.L.guard.errors(), e.chat()[-300:]))
env.finish()
