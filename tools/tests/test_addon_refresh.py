"""3.2.3: work done only when something has changed. "Group" draws anew at most once a second however many listed groups
change; the lists live until a cooldown in them ends (they used to be rebuilt every minute for every character), and are
always equal to a list built from scratch.

    python3 test_addon_refresh.py
"""
from addon_env import start

env = start(guard=False)
L, ns, check = env.L, env.ns, env.check

L.execute(r"""
ns, UI, S = MSS_NS, MSS_NS.UI, MSS_NS.UI.state
-- timers that know the time: Frames(sec) runs the game for that long, 20 frames a second
local queue = {}
C_Timer.After = function(sec, fn) queue[#queue + 1] = { MOCK.gt + sec, fn } end
function Frames(sec, each)
  for _ = 1, math.floor(sec * 20 + 0.5) do
    MOCK.gt = MOCK.gt + 0.05
    if each then each() end
    local due = queue
    queue = {}
    for _, t in ipairs(due) do
      if t[1] <= MOCK.gt then t[2]() else queue[#queue + 1] = t end
    end
  end
end
DAILY = 5 * 3600                  -- the daily reset, MOCK.now based
RESET = MOCK.now + DAILY
C_DateAndTime.GetSecondsUntilDailyReset = function()
  if NODAILY then return nil end
  return (RESET - MOCK.now) % 86400 == 0 and 86400 or (RESET - MOCK.now) % 86400
end
C_DateAndTime.GetSecondsUntilWeeklyReset = function() return (RESET + 2 * 86400 - MOCK.now - 1) % 604800 + 1 end
C_MountJournal.GetMountInfoByID = function(id) return "Mount " .. id, 1, 1, false, true, 0, false, false, nil, false, false, id, false end

local sheet = MountSheetSyncSheet
sheet.seen = nil
sheet.mounts = {}
local cycles = { "daily", 8 * 3600, "weekly", 3600, 0 }
local function row(i)
  return { id = 900 + i, kind = "rare", mount = "Mount " .. i, boss = "Beast " .. i, names = { "beast " .. i }, every = cycles[i], d = {} }
end
for i = 1, 5 do
  local m = row(i)
  m.p, m.n = 0.01, i
  sheet.mounts[i] = m
end
local heroic = { id = 950, kind = "dungeon", mount = "Mount H", boss = "Keeper", names = { "keeper" }, diff = "Heroic", d = { 2 } }
sheet.mounts[6] = { id = 950, kind = "dungeon", mount = "Mount H", boss = "Keeper", names = { "keeper" }, diff = "Heroic", d = { 2 }, p = 0.01, n = 1 }
for _, ch in ipairs(sheet.chars) do
  ch.items = { heroic }
  for i = 1, 5 do ch.items[#ch.items + 1] = row(i) end
end
sheet._byMount, sheet._hasRare, sheet._known, sheet._mountRows = nil, nil, nil, nil
sheet.generated = MOCK.now - 30 * 86400
local n = 0
function Kill(boss, name, kind)
  n = n + 1
  local kills = MountSheetSyncDB.kills
  local mine = name == MOCK.name
  kills[#kills + 1] = { id = "K" .. n, boss = boss, char = name, realm = MOCK.realm, charKey = mine and MOCK.guid or "Player-1602-0E1715",
    kind = kind or "world", difficultyID = kind == "party" and 2 or 0, time = MOCK.now, weekEnd = ns.WeekEnd() }
end
for i = #MountSheetSyncDB.kills, 1, -1 do MountSheetSyncDB.kills[i] = nil end

-- everything a player can see of the lists, as text; cooldowns as the seconds left now
function Snapshot()
  local out = {}
  local function list(r)
    out[#out + 1] = tostring(r.left) .. "/" .. tostring(r.total) .. tostring(r.notReset) .. tostring(r.afterReset)
    for _, e in ipairs(r.items or {}) do
      out[#out + 1] = e.item.boss .. (e.done and " done" or " left") .. " " .. tostring(ns.AgainIn(e)) .. " " .. tostring(e.by and e.by.id)
    end
  end
  list(ns.GetRemaining())
  for _, c in ipairs(ns.GetAllRemaining()) do out[#out + 1] = c.name .. tostring(c.classFile) list(c.r) end
  for _, m in ipairs(ns.GetAttemptsList()) do out[#out + 1] = m.name .. " " .. m.n .. " " .. m.left end
  for i = 1, 5 do
    for _, h in ipairs(ns.BossHint("Beast " .. i)) do out[#out + 1] = tostring(h.name) .. tostring(h.n) .. " " .. tostring(h.left) end
  end
  for _, h in ipairs(ns.BossHint("Keeper")) do out[#out + 1] = tostring(h.name) .. tostring(h.n) .. " " .. tostring(h.left) end
  return table.concat(out, "\n")
end
function Same(why)
  local cached = Snapshot()
  ns.rev = ns.rev + 1   -- every cache is dropped
  local fresh = Snapshot()
  if cached ~= fresh then WRONG = WRONG or why .. "\n" .. cached .. "\n--- fresh\n" .. fresh end
  return cached == fresh
end
""")

# --- the lists -----------------------------------------------------------------------------------------------------
L.execute("""
Kill("Beast 1", "Эйра") Kill("Beast 2", "Элтара") Kill("Keeper", "Эйра", "party")
A, T = ns.GetAllRemaining(), ns.GetAttemptsList()
local e for _, v in ipairs(ns.GetRemaining().items) do if v.item.boss == "Beast 1" then e = v end end
FIRST = ns.AgainIn(e)
Advance(61)
""")
check("the character's kill is on cooldown until the daily reset", L.eval("FIRST") == 5 * 3600, L.eval("FIRST"))
check("a minute later the same tables: nothing is rebuilt", L.eval("rawequal(A, ns.GetAllRemaining()) and rawequal(T, ns.GetAttemptsList())"))
check("…but «again in» goes on", L.eval("""(function() for _, v in ipairs(ns.GetRemaining().items) do
  if v.item.boss == "Beast 1" then return FIRST - ns.AgainIn(v) end end end)()""") == 61)
check("…the last second of the cooldown: still done; the next: to kill again", L.eval("""(function()
  local function done() for _, v in ipairs(ns.GetRemaining().items) do if v.item.boss == "Beast 1" then return v.done end end end
  MOCK.now = RESET - 1
  local before = done()
  MOCK.now = RESET
  return before == true and done() == false end)()"""))
L.execute("""
Kill("Beast 4", "Эйра")
ns.GetRemaining()
MOCK.now = MOCK.now + 3600
OVER = Same("cooldown over")
MOCK.now = MOCK.now - 1800
BACK = Same("clock set back")
""")
check("a clock set back: the cooldown that was over is on again", L.eval("OVER and BACK"), L.eval("WRONG"))
L.execute("""
NODAILY = true
Kill("Beast 1", "Эйра")
Snapshot()
MOCK.now = MOCK.now + 60
NODAILY = false
KNOWN = Same("daily reset known at last")
""")
check("the game had not told the daily reset, then told it", L.eval("KNOWN"), L.eval("WRONG"))
L.execute("""
math.randomseed(7)
ALL, REUSED, STEPS = true, 0, 0
local last
for i = 1, 700 do
  MOCK.now = MOCK.now + math.random(20, 1900)
  if math.random(6) == 1 then Kill("Beast " .. math.random(5), math.random(2) == 1 and "Эйра" or "Элтара") end
  if math.random(20) == 1 then Kill("Keeper", "Эйра", "party") end
  -- the player's own way: each list asked twice, the second time after half a minute
  ns.GetAllRemaining() ns.GetRemaining() ns.GetAttemptsList()
  local all = ns.GetAllRemaining()
  MOCK.now = MOCK.now + 61
  STEPS = STEPS + 1
  if rawequal(all, ns.GetAllRemaining()) then REUSED = REUSED + 1 end
  ALL = Same("step " .. i) and ALL
end
DAYS = STEPS * 1021 / 86400
""")
check("%d steps over about %d days with kills of two characters: every cached list equals one built anew" % (L.eval("STEPS"), L.eval("DAYS")),
      L.eval("ALL"), L.eval("WRONG"))
check("…and nearly all of them were not built again a minute later (%d)" % L.eval("REUSED"), L.eval("REUSED") > 600, L.eval("REUSED"))
L.execute("""
local before = ns.GetAllRemaining()
UnitFactionGroup = function() return "Horde" end
ns.RememberCharacter()
CHANGED = not rawequal(before, ns.GetAllRemaining())
before = ns.GetAllRemaining()
ns.RememberCharacter()
KEPT = rawequal(before, ns.GetAllRemaining())
""")
check("the character's side becomes known: the lists are built again, once", L.eval("CHANGED and KEPT"), (L.eval("CHANGED"), L.eval("KEPT")))

# --- the open window ------------------------------------------------------------------------------------------------
L.execute(r"""
MOCK.now = RESET + 40 * 86400
Kill("Beast 1", "Эйра")
UI.Toggle() UI.SelectTab(1)
function Status()
  local out = {}
  S.listBox:ForEachFrame(function(b)
    if b.elem and b.elem.values and b.elem.done and tostring(b.elem.values.boss):find("Beast 1") then
      for _, c in ipairs(b.cells) do if c:IsShown() then out[#out + 1] = tostring(c:GetText()) end end
    end
  end)
  return table.concat(out, " ")
end
PROVIDERS = 0
local real = S.listBox.SetDataProvider
S.listBox.SetDataProvider = function(...) PROVIDERS = PROVIDERS + 1 return real(...) end
local tick = S.frame:GetScript("OnUpdate")
ONE, HEAD1 = Status(), S.summaryText:GetText()
MOCK.now = MOCK.now + 7200
tick(S.frame, 31)
TWO, HEAD2, SET = Status(), S.summaryText:GetText(), PROVIDERS
MOCK.now = MOCK.now + 23 * 3600
tick(S.frame, 31)
THREE = Status()
""")
check("an open window: «again in» and the time to the weekly reset go on without rebuilding the rows",
      L.eval("ONE ~= '' and ONE ~= TWO and HEAD1 ~= HEAD2 and SET == 0"), [L.eval(x) for x in ("ONE", "TWO", "HEAD1", "HEAD2", "SET")])
check("…the cooldown over: the rare is to kill again by itself", L.eval("THREE") == "", L.eval("THREE"))

L.execute("""
Kill("Beast 1", "Эйра")
UI.SelectTab(3)
local function rows()
  local out = {}
  S.listBox:ForEachFrame(function(b)
    if b.elem and b.elem.values and tostring(b.elem.values.boss):find("Beast 1") then
      for _, c in ipairs(b.cells) do if c:IsShown() then out[#out + 1] = tostring(c:GetText()) end end
    end
  end)
  return table.concat(out, " ")
end
A1 = rows()
MOCK.now = MOCK.now + 86400
S.frame:GetScript("OnUpdate")(S.frame, 31)
A2, TABKEY = rows(), MountSheetSyncDB.tab
""")
check("open «Attempts»: the number of characters left follows the cooldown too", L.eval("TABKEY == 'attempts' and A1 ~= '' and A1 ~= A2"),
      (L.eval("TABKEY"), L.eval("A1"), L.eval("A2")))

# --- "Group" ---------------------------------------------------------------------------------------------------------
L.execute(r"""
local acts = {}
C_LFGList = {
  GetAvailableCategories = function() return { 3 } end,
  GetLfgCategoryInfo = function() return { name = "Raids" } end,
  GetAvailableActivities = function() return { 5 } end,
  GetActivityInfoTable = function() return { mapID = 123, difficultyID = 16, maxNumPlayers = 30, fullName = "Raid", categoryID = 3 } end,
  Search = function() end,
  GetFilteredSearchResults = function() return 2, { 1, 2 } end,
  GetSearchResultInfo = function(id)
    READS = READS + 1
    return { isDelisted = GONE == id, activityIDs = { 5 }, name = "g" .. id, leaderName = "L", numMembers = 5, age = 60 }
  end,
  GetApplicationInfo = function(id) return id, "none" end,
}
READS = 0
for _, ch in ipairs(MountSheetSyncSheet.chars) do ch.items = { { kind = "world", id = 99, boss = "Raid", mount = "M", im = 123, d = { 16 }, names = { "raid" } } } end
ns.rev = ns.rev + 1
UI.SelectTab(7)
DRAWS = 0
local draw = UI.Group
UI.Group = function(...) DRAWS = DRAWS + 1 return draw(...) end
function Event(e, ...) if S.group:IsShown() then S.group:GetScript("OnEvent")(S.group, e, ...) end end
function Shown(text)
  for _, r in ipairs(ALL_REGIONS) do
    if r._type == "FontString" and r:IsShown() and r._text == text and r._parent:IsShown() then return true end
  end
  return false
end
for _, b in ipairs(ALL_REGIONS) do
  if b._type == "Button" and b._shown and b._text == UI.private.L.gr_refresh and b._scripts.OnClick then b._scripts.OnClick(b) break end
end
Event("LFG_LIST_SEARCH_RESULTS_RECEIVED")
Frames(0.1)
FOUND = Shown("g1") and Shown("g2")
Frames(3)
DRAWS, READS = 0, 0
local k = 0
Frames(1, function() k = k + 1 if k <= 19 then Event("LFG_LIST_SEARCH_RESULT_UPDATED", 1) else GONE = 2 Event("LFG_LIST_SEARCH_RESULT_UPDATED", 2) end end)
BURST = DRAWS
Frames(1.1)
AFTER, SEEN = DRAWS, Shown("g1") and not Shown("g2")
DRAWS = 0
Frames(10, function() Event("LFG_LIST_SEARCH_RESULT_UPDATED", 1) end)
LONG = DRAWS
Frames(2)
DRAWS = 0
Event("LFG_LIST_APPLICATION_STATUS_UPDATED", 1) Frames(0.05)
ANSWER = DRAWS
""")
check("the search answered: both groups are listed", L.eval("FOUND"))
check("20 changes in 20 frames: one or two redraws, and the last change is on the screen", L.eval("AFTER") in (1, 2) and L.eval("SEEN"),
      (L.eval("BURST"), L.eval("AFTER"), L.eval("SEEN")))
check("changes in every frame for 10 seconds: at most one redraw a second", 8 <= L.eval("LONG") <= 10, L.eval("LONG"))
check("the answer to an application is drawn at once", L.eval("ANSWER") == 1, L.eval("ANSWER"))
L.execute("""
UI.GroupProbe.show(true, false, false) UI.Refresh()
DRAWS = 0
for _ = 1, 5 do Event("LFG_LIST_SEARCH_RESULT_UPDATED", 1) Frames(1) end
GUILD = DRAWS
UI.GroupProbe.show(false, false, true) UI.Refresh()
DRAWS = 0
for _ = 1, 5 do Event("LFG_LIST_SEARCH_RESULT_UPDATED", 1) Frames(1) end
HELP = DRAWS
DRAWS = 0
Frames(1, function() Fire("GROUP_ROSTER_UPDATE") end) Frames(1.1)
ROSTER = DRAWS
UI.GroupProbe.show(false, false, false) UI.Refresh()
Event("LFG_LIST_SEARCH_RESULT_UPDATED", 1)
S.frame:Hide() DRAWS = 0
Frames(2)
CLOSED = DRAWS
""")
check("the pages «Guild» and «Help» show no groups: no redraw at all", L.eval("GUILD == 0 and HELP == 0"), (L.eval("GUILD"), L.eval("HELP")))
check("a raid forming (the roster changes every frame): not more than two redraws", 1 <= L.eval("ROSTER") <= 2, L.eval("ROSTER"))
check("the window closed before the redraw: nothing is drawn", L.eval("CLOSED") == 0, L.eval("CLOSED"))

# --- /mss perf ------------------------------------------------------------------------------------------------------
L.execute("""
debugprofilestop = function() CALLS = (CALLS or 0) + 1 return CALLS end
CHAT = {}
UI.Toggle() Frames(0.1) S.frame:Hide()
OFF = CALLS == nil and #CHAT == 0 and MountSheetSyncDB.perfLog == nil
SlashCmdList.MOUNTSHEETSYNC("perf")
UI.Toggle() Frames(0.1) UI.Toggle() ns.ToggleWindow() Frames(0.1) UI.Toggle()
LOG = MountSheetSyncDB.perfLog
SlashCmdList.MOUNTSHEETSYNC("perf")
QUIET = #CHAT
UI.Toggle() Frames(0.1) UI.Toggle()
SlashCmdList.MOUNTSHEETSYNC("perf") UI.Toggle() SlashCmdList.MOUNTSHEETSYNC("perf") Frames(0.1)
""")
check("/mss perf: off by default and measures nothing", L.eval("OFF"))
check("…on: one line for each opening, in the chat and in the saved file", L.eval("#LOG") == 2 and "open" in L.eval("LOG[1]") and "rows" in L.eval("LOG[1]"),
      L.eval("LOG and LOG[1]"))
check("…off again: silent, the log is gone", L.eval("#CHAT == QUIET + 2 and MountSheetSyncDB.perfLog == nil and MountSheetSyncDB.perf == nil"), env.chat())

env.finish()
