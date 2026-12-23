"""Cost of the addon's window in the WoW imitation: not a test, prints numbers only.

    python3 tools/tests/perf_window.py

1. one LFG_LIST_SEARCH_RESULT_UPDATED while "Group" shows the answer of a search (100 groups);
2. the same lists asked again after a minute has passed (seven characters with rares);
3. the first opening of the window, step by step.
The imitation has no drawing: in the game everything is several times dearer. Compare before / after, not with the game.
"""
from addon_env import start

env = start(with_sheet=False, guard=False)
L, g, ns = env.L, env.g, env.ns
L.execute(r'''
UI, S = MSS_NS.UI, MSS_NS.UI.state
local db = MSS_NS.GetDB()
for i = 1, 5 do
  db.chars["Player-1602-0000000" .. i] = { name = "Персонаж" .. i, realm = "Ревущий фьорд", classFile = "MAGE", guid = "Player-1602-0000000" .. i, faction = "Horde" }
end
local weekEnd = MSS_NS.WeekEnd()
for i = 1, 400 do
  db.kills[#db.kills + 1] = { id = "P" .. i, boss = "Босс номер " .. i, char = "Персонаж" .. (i % 5 + 1), charKey = "Player-1602-0000000" .. (i % 5 + 1),
    kind = i % 2 == 0 and "raid" or "party", difficultyID = 16, weekEnd = weekEnd, time = MOCK.now - 400 + i }
end
READS = 0
C_LFGList = {
  GetAvailableCategories = function() return { 3 } end,
  GetLfgCategoryInfo = function() return { name = "Raids" } end,
  GetAvailableActivities = function() return IDS end,
  GetActivityInfoTable = function(id) return ACTS[id] end,
  Search = function() end,
  GetFilteredSearchResults = function() return #RESULTS, RESULTS end,
  GetSearchResultInfo = function(id)
    READS = READS + 1
    return { isDelisted = false, activityIDs = { IDS[id % #IDS + 1] }, name = "Группа", leaderName = "Лидер", numMembers = 5, age = 300 }
  end,
  GetApplicationInfo = function(id) return id, "none" end,
}
IDS, ACTS, RESULTS = {}, {}, {}
local seen = {}
for _, m in ipairs(MSS_NS.CATALOG.items) do
  if m.kind == "raid" and m.im and not seen[m.im] then
    seen[m.im] = true
    for _, d in ipairs({ 3, 4, 5, 6, 14, 15, 16 }) do
      local id = 1000 + #IDS + 1
      IDS[#IDS + 1] = id
      ACTS[id] = { mapID = m.im, difficultyID = d, maxNumPlayers = 30, fullName = "Рейд", categoryID = 3 }
    end
  end
end
for i = 1, 100 do RESULTS[i] = i end
-- raid achievements not done yet: goals of the "Group" tab
function GetAchievementInfo(id) return id, "Достижение", 10, false end
function GetAchievementNumCriteria() return 0 end
local list = {}
for _, m in ipairs(MSS_NS.CATALOG.items) do
  if m.kind == "raid" and m.im and MSS_NS.ItemInstance(m) then list[#list + 1] = { id = MSS_NS.ItemInstance(m), map = m.im, name = m.place, currentRaid = false } end
end
db.journal = { instances = list }
''')
measure = L.eval(r'''function(fn, n)
  local best, kb
  for _ = 1, n or 1 do
    collectgarbage("collect") collectgarbage("stop")
    local m, t = collectgarbage("count"), os.clock()
    fn()
    t = (os.clock() - t) * 1000
    m = collectgarbage("count") - m
    collectgarbage("restart")
    if not best or t < best then best, kb = t, m end
  end
  return best, kb
end''')


def show(name, code, n=1):
    ms, kb = measure(L.eval(code), n)
    print("%-52s %7.2f ms %8.0f KB" % (name, ms, kb))


print("3. first opening of the window (tab: %s)" % (ns.GetDB().tab or "left"))
L.execute(r'''
STEPS = {}
for _, w in ipairs({ { UI, "StartPlan" }, { MSS_NS, "GetAllRemaining" }, { MSS_NS, "GetRemaining" }, { UI, "Refresh" }, { UI, "Weekly" }, { UI, "Welcome" } }) do
  local real = w[1][w[2]]
  w[1][w[2]] = function(...)
    if CLOCKED then return real(...) end
    CLOCKED = w[2] ~= "Refresh"   -- what Refresh calls is shown too, the rest only by itself
    local t = os.clock()
    local out = real(...)
    CLOCKED = nil
    STEPS[#STEPS + 1] = { w[2], (os.clock() - t) * 1000 }
    return out
  end
end
''')
show("UI.Toggle(), everything", "function() UI.Toggle() end")
print("   of it: " + ", ".join("%s %.2f ms" % (L.eval("STEPS[%d][1]" % i), L.eval("STEPS[%d][2]" % i)) for i in range(1, L.eval("#STEPS") + 1)))
show("closed and opened again, same minute", "function() UI.Toggle() UI.Toggle() end", 3)
L.execute("RunTimers()")

print("2. a minute has passed")
show("GetAllRemaining, same minute", "function() MSS_NS.GetAllRemaining() end", 3)
show("GetAllRemaining, next minute", "function() Advance(61) MSS_NS.GetAllRemaining() end", 5)
print("   characters: %d" % L.eval("#MSS_NS.GetAllRemaining()"))

print("1. 'Group' with 100 groups")
L.execute(r'''
UI.SelectTab(7) RunTimers()
fire = function(e, ...) S.group:GetScript("OnEvent")(S.group, e, ...) end
for _, b in ipairs(ALL_REGIONS) do
  if b._type == "Button" and b._shown and b._text == UI.private.L.gr_refresh and b._scripts.OnClick then b._scripts.OnClick(b) break end
end
fire("LFG_LIST_SEARCH_RESULTS_RECEIVED") RunTimers()
READS = 0
''')
show("one LFG_LIST_SEARCH_RESULT_UPDATED", 'function() fire("LFG_LIST_SEARCH_RESULT_UPDATED", 5) RunTimers() end', 5)
print("   GetSearchResultInfo calls for one event: %d" % (L.eval("READS") / 5))
