"""«Настройки > Оптимизация» (3.2.3, UI.Load.lua): выбор меняет только показ, полоса заполняется от выбора, черта — от замера.

    python3 test_addon_perfmode.py
"""
from addon_env import start

env = start()
L, check, g = env.L, env.check, env.g
L.execute(r"""
s, db = MSS_NS, MountSheetSyncDB
C_LFGList={GetAvailableCategories=function() return {} end,GetAvailableActivities=function() return {} end}
IsInGuild,GetNormalizedRealmName=function() return false end,function() return "R" end
fight = false
function InCombatLockdown() return fight end
CLOCK = 0
function debugprofilestop() CLOCK = CLOCK + 2 return CLOCK end      -- every measured piece takes 2 ms
waits = {}
local after = C_Timer.After
C_Timer.After = function(sec, fn) waits[#waits+1] = sec return after(sec, fn) end
function wait_of(fn) waits = {} fn() local w = waits[1] for _ = 1, 5 do RunTimers() end return w end
function turn(n) for _ = 1, n or 40 do RunTimers() end end
s.UI.Toggle() s.UI.SelectTab(1)
s.ToggleSettings() turn()
f = MountSheetSyncSettingsFrame
f.ShowPage(4)
v = f.load
function click(b) b:GetScript("OnClick")(b) end
function widths() local out = 0 for _, p in ipairs(v.parts) do if p:IsShown() then out = out + p:GetWidth() end end return out end
""")
ev = L.eval
state = lambda: (ev("s.UI.Load.Current()"), bool(ev("v.custom:IsShown()")))
soon = lambda: ev("wait_of(s.UI.RefreshSoon)")
now = lambda: ev("wait_of(s.UI.RequestRefresh)")
check("until something is chosen: “Normal”, nothing in the saved variables", state() == (2, False) and ev("db.load == nil"), state())
check("before a measurement: the bar is there, the mark and a verdict are not", ev("widths()") > 0 and not ev("v.line:IsShown()")
      and "после замера" in str(ev("v.verdict:GetText()")), ev("v.verdict:GetText()"))
check("normal: the groups once a second, a new record at once, in combat too",
      (soon(), now()) == (1, 0) and ev("(function() fight=true local w=wait_of(s.UI.RequestRefresh) fight=false return w end)()") == 0)

L.execute("W2 = widths() click(v.presets[1]) W1 = widths()")
check("“Save resources”: the bar gets shorter", state() == (1, False) and ev("W1 < W2 / 2"), (ev("W1"), ev("W2")))
check("…the groups every 3 seconds, a new record at once out of combat", (soon(), now()) == (3, 0))
L.execute("fight = true")
check("…in combat the window waits 3 seconds", now() == 3)
L.execute("waits = {} for _ = 1, 9 do s.UI.RequestRefresh() end burst = #waits turn(5)")
check("…nine changes in a row are one redraw", ev("burst") == 1)
L.execute("""s.UI.RequestRefresh() s.UI.RefreshSoon() fight = false waits = {} DRAWN = 0
real = s.UI.Refresh s.UI.Refresh = function(...) DRAWN = DRAWN + 1 return real(...) end
click(v.presets[3]) FIRST = waits[1] turn(9) s.UI.Refresh = real W3 = widths()""")
check("a new choice does not wait for what was put off before it: redrawn at once, and once", ev("FIRST == 0 and DRAWN == 1"), (ev("FIRST"), ev("DRAWN")))
check("“No limits”: the groups 4 times a second, the bar is the longest and stays inside", state() == (3, False) and soon() == 0.25 and ev("W3 > W2 and W3 <= 420"), ev("W3"))

L.execute("click(v.rows.fight[1])")
check("one function by hand: “Your own”, only the differences are kept", state() == (None, True) and ev("db.load.fight == 3 and db.load.group == 0.25"))
L.execute("click(v.rows.fight[2]) click(v.rows.group[2]) click(v.rows.ready[1])")
check("…put back by hand: “Normal” again, nothing kept", state() == (2, False) and ev("db.load == nil"))

# the measurement
L.execute("""
KILLS, TAB, REV = #db.kills, db.tab, s.rev
click(v.measure)
BUSY = v.state:GetText()
turn()
""")
check("while measuring it says so", "Замеряем" in str(ev("BUSY")), ev("BUSY"))
check("measured: the median of each piece, the time, nothing recorded, the tab the player was on", ev("""db.loadCost and db.loadCost.group == 2
      and db.loadCost.fight == 2 and db.loadCost.tip == 2 and #db.kills == KILLS and db.tab == TAB and s.UI.state.frame.selectedTab == 1
      and s.UI.state.demo == nil and s.UI.state.frame:IsShown()"""), ev("db.loadCost and db.loadCost.fight"))
check("…the mark appears, and there is room to spare", ev("v.line:IsShown() and v.limit:IsShown()") and "Запас" in str(ev("v.verdict:GetText()")), ev("v.verdict:GetText()"))
L.execute("""
local function at(k) db.loadCost = {group=4*k, fight=10*k, tip=.4*k, at=time()} click(v.presets[2]) return select(4, v.line:GetPoint(1)) end
FAST, SLOW = at(1), at(6)
SLOWTEXT = v.verdict:GetText()
at(1.8) NEARTEXT = v.verdict:GetText()
""")
check("a slower computer: the mark is further to the left, and “Normal” is past it", ev("SLOW < FAST / 3") and "Попробуй «Экономить»" in str(ev("SLOWTEXT")), (ev("FAST"), ev("SLOW"), ev("SLOWTEXT")))
check("…between them: close to the mark", "Близко" in str(ev("NEARTEXT")), ev("NEARTEXT"))
L.execute("""
DRAWN = 0
local list = CreateDataProvider
CreateDataProvider = function(t) if t and #t == 100 then DRAWN = DRAWN + 1 end return list(t) end
s.UI.GroupProbe.show(true, true, false) click(v.measure) turn() CreateDataProvider = list
GUILD, EVERY = s.UI.GroupProbe.state() s.UI.GroupProbe.show(false, false, false)
""")
check("measured on the search page with 100 groups, wherever the player was; the page is put back", ev("DRAWN == 16 and GUILD and EVERY"), (ev("DRAWN"), ev("GUILD"), ev("EVERY")))
L.execute("OLD = db.loadCost click(v.measure) RunTimers() f.ShowPage(1) turn() f.ShowPage(4)")
check("another section during the measurement: it stops, the earlier one stays", ev("db.loadCost == OLD and s.UI.state.demo == nil and not s.UI.Load.Measuring()") and "Замерено" in str(ev("v.state:GetText()")), ev("v.state:GetText()"))
L.execute("click(v.measure) RunTimers() s.UI.Tour() T1 = s.UI.state.demo == nil s.UI.SelectTab(3) turn() T2 = s.UI.state.frame.selectedTab == 3 and db.loadCost == OLD and not s.UI.Load.Measuring() s.UI.SelectTab(1)")
check("the tour does not start over it; another tab opened by the player stops it and stays open", ev("T1 and T2"), (ev("T1"), ev("T2")))
L.execute("click(v.measure) RunTimers() fight = true turn() A = db.loadCost == OLD and not s.UI.Load.Measuring() click(v.measure) B = v.state:GetText() fight = false")
check("combat stops it too, and in combat it does not start", ev("A") and "В бою" in str(ev("B")), ev("B"))
L.execute("f.ShowPage(1) f.ShowPage(4)")
check("…back in the section later: the earlier measurement, not the old refusal", "Замерено" in str(ev("v.state:GetText()")), ev("v.state:GetText()"))
L.execute("click(v.measure) RunTimers() local n = 0 for _, r in ipairs(ALL_REGIONS) do if r._type == 'FontString' and r:IsShown() and r:GetText() == s.UI.private.L.speed_measuring and r._parent._parent == s.UI.state.groupParent then n = n + 1 COVER = r._parent end end ONE = n == 1 and COVER:IsShown() turn() GONE = not COVER:IsShown()")
check("the made-up groups are covered while it runs", ev("ONE and GONE"), (ev("ONE"), ev("GONE")))
L.execute(r"""
BAD = {}
local good = db.loadCost
for i, c in ipairs({ {group=2}, {group=-200,fight=70,tip=1,at=1}, {group=2,fight=2,tip=2,at="yesterday"}, {group=0/0,fight=2,tip=2,at=1}, "x" }) do
  db.loadCost = c
  local ok, err = pcall(click, v.presets[2])
  if not ok or v.line:IsShown() or widths() > 420 or not s.BugReport():find("measured never") then BAD[#BAD+1] = i..tostring(err) end
end
db.loadCost = good
for i, c in ipairs({ {group="old"}, {fight="fast"}, {group=0}, {ready="no"}, {tip=5}, "x", 7 }) do
  db.load = c
  if s.UI.Load.Current() ~= 2 or not pcall(s.ToggleSettings) or not pcall(s.ToggleSettings) then BAD[#BAD+1] = "load"..i end
end
db.load = nil f.ShowPage(4)
BAD = table.concat(BAD, " ")
""")
check("spoiled saved variables: “Normal” and no measurement instead of an error", ev("BAD") == "", ev("BAD"))
L.execute("s.UI.Toggle() WEEKLY = 0 local w = s.UI.Weekly s.UI.Weekly = function(...) WEEKLY = WEEKLY + 1 return w(...) end click(v.measure) turn() s.UI.Weekly = w")
check("with the window closed: measured without the weekly recap, and it is closed again", ev("db.loadCost ~= OLD and WEEKLY == 0 and not s.UI.state.frame:IsShown()"))
check("the bug report says what is chosen and measured", "optimization: normal, measured group 2" in str(ev("s.BugReport()")))

# what is recorded does not depend on the choice
L.execute(r"""
function kill(load, id)
  db.load = load
  fight = true
  local n = #db.kills
  Fire("ENCOUNTER_END", id, "Boss "..id, 16, 25, 1)
  fight = false
  return #db.kills - n
end
kn, kl, kf = kill(nil, 990001), kill({group=3,fight=3,tip="off"}, 990002), kill({group=.25,ready=true}, 990003)
db.load = nil
""")
check("a kill is recorded the same way at every choice", ev("kn == kl and kl == kf and kn > 0"), (ev("kn"), ev("kl"), ev("kf")))

# the window made before it is opened
env2 = start()
env2.L.execute("s = MSS_NS s.PrepareWindow() for _ = 1, 9 do RunTimers() end A = s.UI.state.frame == nil MountSheetSyncDB.load = {ready=true} s.PrepareWindow() for _ = 1, 9 do RunTimers() end f = s.UI.state.frame B = f ~= nil and not f:IsShown() s.UI.Toggle() C = s.UI.state.frame == f and f:IsShown()")
env3 = start()
env3.L.execute("s = MSS_NS s.PrepareWindow() MountSheetSyncDB.load = {ready=true} for _ = 1, 9 do RunTimers() end")
check("switched on right after login: from the next login, as its tooltip says", env3.L.eval("s.UI.state.frame == nil"))
check("the window after login: only if chosen, hidden, and the same one opens", env2.L.eval("A and B and C"), [env2.L.eval(x) for x in "ABC"])

# the mount journal at login: in portions, the same result
env2.L.execute(r"""
IDS = {} for i = 1, 1000 do IDS[i] = i end
C_MountJournal.GetMountIDs = function() return IDS end
C_MountJournal.GetMountInfoByID = function(id) return "Mount "..id, id, 1, false, true, 0, false, false, nil, false, id % 3 == 0, id end
WHOLE = s.ScanCollection()
local job, n = coroutine.create(s.ScanCollection), 0
repeat local ok, got = coroutine.resume(job, coroutine.yield) n = n + 1 PART = got until coroutine.status(job) == "dead"
FRAMES = n
""")
env2.L.execute(r"""
MountSheetSyncDB.collection = nil
local job = coroutine.create(s.ScanCollection)
coroutine.resume(job, coroutine.yield)
local real = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id) if id == 1 then return "Mount 1", 1, 1, false, true, 0, false, false, nil, false, true, 1 end return real(id) end
s.CollectionAdd(1, "Mount 1")
repeat coroutine.resume(job, coroutine.yield) until coroutine.status(job) == "dead"
NEW = MountSheetSyncDB.collection.collected
""")
check("a mount learned while the very first reading is under way is not lost", env2.L.eval("NEW == WHOLE + 1"), env2.L.eval("NEW"))
check("the mount journal is read in portions with the same result", env2.L.eval("WHOLE == PART and FRAMES > 3 and #MountSheetSyncDB.collection.mounts == 1000"), env2.L.eval("FRAMES"))
env.finish()
