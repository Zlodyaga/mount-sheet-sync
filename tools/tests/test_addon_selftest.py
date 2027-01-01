"""/mss test of 3.3.0: tooltips and menus of every tab, the plan's marks, the other windows, pictures, maps, time - and that
each of them is named when it breaks. The group finder part is in test_addon_finder.py.

    python3 test_addon_selftest.py
"""
import os
from addon_env import start

env = start(with_sheet=False, before="""
MountSheetSyncDB.chars = {}
for i, name in ipairs({ "Эйра", "Элтара", "Торвин" }) do
  MountSheetSyncDB.chars[name .. "-Ревущий фьорд"] = { name = name, realm = "Ревущий фьорд", classFile = "MAGE", level = 80,
    guid = i == 1 and MOCK.guid or "Player-1602-0000000" .. i, faction = "Horde", seen = MOCK.now }
end
C_DateAndTime.GetSecondsUntilDailyReset = function() return 40000 - (MOCK.now % 86400) % 40000 end
MOCK.types = { [420] = 254, [1434] = 436 }   -- a seahorse and one that flies and swims
""")
L, g, ns, check = env.L, env.g, env.ns, env.check
here = os.path.dirname(os.path.abspath(__file__))
L.execute(open(os.path.join(here, "selftest_widgets.lua"), encoding="utf-8").read())
L.execute("""
ns, S = MSS_NS, MSS_NS.UI.state
ns.ItemInstance = function(m) return m.im end
for _, m in ipairs(ns.CATALOG.items) do m.p = m.p or .01 end
db = ns.GetDB()
Fire("ENCOUNTER_END", 2537, "Тюремщик", 16, 20, 1)
GetNormalizedRealmName = function() return "Fjord" end
ns.AddManual("Рагнарос")
local ended = ns.WeekEnd() - 604800
db.history.weeks[ended] = { x = { name = "Эйра", kills = 5, drops = 0, runs = 1, secs = 900 } }
db.history.shown = nil
db.runs = { ["1"] = { { start = ns.WeekEnd() - 604800 - 90000, secs = 900, char = "Эйра" } } }
db.plan = { min = 60, all = true, pin = {}, skip = {} }
ns.ShowCheck = function(text) REPORT = text end
for i = 1, 20 do RunTimers() end
function test()
  REPORT, MENUS_OPENED = nil, 0
  SlashCmdList["MOUNTSHEETSYNC"]("test")
  for i = 1, 200 do Advance(.1) RunTimers() if REPORT then break end end
  return REPORT or "no report"
end
function flat(t) local out = {} for k, v in pairs(t) do out[#out + 1] = tostring(k) .. "=" .. (type(v) == "table" and "{" .. flat(v) .. "}" or tostring(v)) end table.sort(out) return table.concat(out, ",") end
BEFORE = flat(db.plan) .. #db.kills
""")
report = g.test()
lines = report.split("\n\n")[0].split("\n")


def line(start):
    return next((x[5:] for x in lines if x[5:].startswith(start)), "")


def good(start):
    return any(x.startswith("[OK] " + start) for x in lines)


ours = [x for x in lines if x.startswith("[!!]") and not x.startswith(("[!!] finder", "[!!] refused"))]
check("a clean run: nothing of ours is broken", not ours, ours or report[:400])
views = ["left", "all", "attempts", "log", "plan", "group", "guild", "help"]
counts = {v: int((line("tooltips %s: " % v).split(": ")[1:] or ["0"])[0].split(";")[0]) for v in views}
check("the tooltips of every tab are tried", all(good("tooltips %s:" % v) for v in views) and counts["left"] > 100 and counts["plan"] >= 5, counts)
check("the menus too: a row and a character, the grid, attempts, a record, the plan",
      [line("menus %s:" % v) for v in ("left", "all", "attempts", "log", "plan")] == ["menus left: 2 opened", "menus all: 1 opened", "menus attempts: 1 opened", "menus log: 1 opened", "menus plan: 1 opened"],
      [x for x in lines if "menus" in x])
check("pin and skip in the plan work", good("plan marks: pin works, skip works"), line("plan marks"))
check("all pages of the settings", [good("settings %d:" % i) for i in range(1, 7)] == [True] * 5 + [False], [x for x in lines if "settings" in x])
check("the other windows", all(good("window %s:" % w) for w in ("characters", "attempts", "last week", "drop")), [x for x in lines if "window" in x])
check("pictures, maps, the catalogue, the time", good("pictures: all 12") and good("maps:") and line("maps:").endswith("none") and good("catalog:") and good("speed: lists"),
      [line("pictures"), line("maps"), line("catalog"), line("speed")])
check("which mounts fly, run and swim: the addon knows the type of every one", good("mount kinds: flying ") and line("mount kinds").endswith("aquatic 2; unknown to the addon: none"), line("mount kinds"))
pictures = sorted(f[:-4] for f in os.listdir(os.path.join(here, "..", "..", "Media")) if f.endswith(".tga"))
code = open(os.path.join(here, "..", "..", "SelfTest.lua"), encoding="utf-8").read()
listed = sorted(code.split("local MEDIA={")[1].split("}")[0].replace('"', "").split(","))
check("…every picture of the folder is asked for", listed == pictures, (listed, pictures))
check("the load as the game counts it, taken before the test", "[OK] load: since the game was started: 0.012 ms a frame on average, the longest 41 ms; frames over 5 ms: 9, over 10 ms: 3, over 50 ms: 0" in report,
      [x for x in report.split("\n") if "load" in x])
L.execute("""
AFTER = flat(db.plan) .. #db.kills
WINDOWS_LEFT = 0
for _, name in ipairs({ "MountSheetSyncSettingsFrame", "MountSheetSyncRoster", "MountSheetSyncAttemptsFrame", "MountSheetSyncWeekly", "MountSheetSyncAlertFrame" }) do
  if _G[name] and _G[name]:IsShown() then WINDOWS_LEFT = WINDOWS_LEFT + 1 end
end
""")
check("everything is as it was: marks, records, last week not shown yet, windows and menus closed",
      g.AFTER == g.BEFORE and g.WINDOWS_LEFT == 0 and L.eval("db.history.shown == nil and Menu.GetManager():GetOpenMenu() == nil and not S.frame:IsShown() and not S.testing"),
      (g.BEFORE, g.AFTER, g.WINDOWS_LEFT))

# the settings open on their third page stay so
L.execute("ns.ToggleSettings() MountSheetSyncSettingsFrame.ShowPage(3)")
g.test()
check("open settings stay open, on their page", L.eval("MountSheetSyncSettingsFrame:IsShown() and S.settingsPage == 3"))
L.execute("ns.ToggleSettings()")

check("the evening's clock is tried on a copy: minutes, paused, minutes again", "[OK] plan clock: 60, 60 paused, 60" in report and L.eval("db.plan.finish==nil and db.plan.rest==nil") and g.MSS_NS.PlanClock() is None,
      [x for x in lines if "plan" in x])
check("one achievement goes into the game's list and out again, nothing stays there", "[OK] track: " in report and "tracked and taken off again" in report
      and L.eval("next(TRACKED) == nil") or "[--] track: no achievement left" in report, [x for x in lines if "track" in x])
# the search: what the player typed stays, the test tries its own words
L.execute("""
ns.UI.Toggle() ns.UI.SelectTab(1) S.search:SetText("дракон") S.search.tell() RunTimers()
LOOKED = test()
LOOK_LEFT, LOOK_ROWS = S.search:GetText(), ns.UI.private.Query()
S.search.empty() S.frame:Hide()
""")
looks = [x for x in g.LOOKED.split("\n") if x.startswith(("[OK] search ", "[!!] search ", "[--] search ")) and "by title" not in x and "answer" not in x]
check("the search is tried on its three tabs, the player's own words come back", len(looks) == 3 and all(x.startswith("[OK]") for x in looks)
      and g.LOOK_LEFT == "дракон" and g.LOOK_ROWS == "дракон", (looks, g.LOOK_LEFT, g.LOOK_ROWS))

# broken on purpose
L.execute("""
LOST, NO_MAP, NO_MOUNT, TIP_HEIGHT = "Pin.tga", ns.ENTRANCES[249].map, 363, 5000
MOCK.types[99999] = 999
table.insert(ns.CATALOG.items, { id = 99999, soon = true })   -- of a patch to come: a type the addon has not seen
local mark = ns.UI.PlanMark
ns.UI.PlanMark = function(name, key, on) if name == "pin" then return ns.UI.StartPlan(true) end return mark(name, key, on) end
local roster = ns.UI.ShowRoster
ns.UI.ShowRoster = function() error("roster broke") end
BROKEN = test()
ns.UI.PlanMark, ns.UI.ShowRoster, LOST, NO_MAP, NO_MOUNT, TIP_HEIGHT = mark, roster, nil, nil, nil, nil
table.remove(ns.CATALOG.items)
""")
broken = g.BROKEN
for want in ("[!!] tooltips left: ", "one is higher than the screen (5000)", "[!!] plan marks: pin is lost, skip works", "[!!] window characters: error",
             "roster broke", "[!!] pictures: Pin missing: close the game and start it again", "unknown to the game: 122", "not in the game: !363",
             "unknown to the addon: 99999 (type 999)"):
    check("broken: «%s» is said" % want, want in broken, [x for x in broken.split("\n") if x.startswith("[!!]")][:12])
check("…and the marks are still the player's own", L.eval("flat(db.plan) .. #db.kills") == g.BEFORE)
# an entrance of a patch to come: neither the place nor its map is in the game yet, and nothing is wrong with that
L.execute("""
NO_MAP = 2587
local real = EJ_GetInstanceInfo
EJ_GetInstanceInfo = function(id) if id ~= 1327 and id ~= 1329 then return real and real(id) or "Place" end end
SOON = test()
EJ_GetInstanceInfo, NO_MAP = real, nil
ns.BUILD = "3.3.0-alpha9" NAMED = test() ns.BUILD = ns.VERSION
""")
soon = [x for x in g.SOON.split("\n") if "maps:" in x]
check("the map of a place that comes with a later patch is no problem", len(soon) == 1 and soon[0].startswith("[OK] maps:") and soon[0].endswith("none; of a later patch: 2587"), soon)
check("a test build names itself, at the top and in the report", g.NAMED.startswith("Mount Sheet Sync 3.3.0-alpha9 live test") and "Addon: 3.3.0-alpha9, language" in g.NAMED,
      [x for x in g.NAMED.split("\n") if "live test" in x or x.startswith("Addon:")])
# closed in the middle: the copy of the marks is put back
L.execute("""
REPORT = nil
SlashCmdList["MOUNTSHEETSYNC"]("test")
for i = 1, 200 do Advance(.1) RunTimers() if flat(db.plan) .. #db.kills ~= BEFORE then MIDDLE = true S.frame:Hide() break end end
for i = 1, 5 do Advance(.1) RunTimers() end
""")
check("closed in the middle of the plan's marks: a report, the marks are put back",
      g.MIDDLE is True and "stopped: the window was closed" in g.REPORT and L.eval("flat(db.plan) .. #db.kills") == g.BEFORE, g.MIDDLE)
L.execute("""
REPORT, MIDDLE = nil, nil
SlashCmdList["MOUNTSHEETSYNC"]("test")
for i = 1, 200 do Advance(.1) RunTimers() if flat(db.plan) .. #db.kills ~= BEFORE then MIDDLE = true break end end
Fire("PLAYER_LOGOUT")
""")
check("/reload in the middle: the player's marks are saved, not the copy", g.MIDDLE is True and L.eval("flat(db.plan) .. #db.kills") == g.BEFORE)
env.finish()
