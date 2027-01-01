"""Speed of the addon's lists: 400 journal records of this week, then 20+ characters — the list rebuilt, the caches, the
«Все персонажи» grid and the left panel. Moved out of test_addon_left.py (16.11.2026).

    python3 test_addon_speed.py
"""
import time

from addon_env import start
from window_helpers import Window

env = start(guard=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
w = Window(env)

L.execute("""
local kills = MountSheetSyncDB.kills
local weekEnd = MSS_NS.WeekEnd()
for i = #kills + 1, 400 do
  kills[i] = { id = "X" .. i, boss = "Босс номер " .. i, char = "Эйра", charKey = MOCK.guid, kind = (i % 2 == 0) and "raid" or "party",
               difficultyID = 16, weekEnd = weekEnd, time = MOCK.now - i }
end
""")
build = L.eval("""function(ns) return function()
  return ns.BuildRemaining(MountSheetSyncSheet, ns.GetPlayer(), ns.WeekEnd(), MountSheetSyncDB.kills) end end""")(ns)
build()   # names prepared once, like after the first refresh in the game
t0 = time.perf_counter()
for _ in range(20):
    build()
ms = (time.perf_counter() - t0) / 20 * 1000
check("list rebuilt with 400 records of this week: %.1f ms" % ms, ms < 10)
t0 = time.perf_counter()
for _ in range(200):
    ns.GetRemaining()
ms = (time.perf_counter() - t0) / 200 * 1000
check("unchanged journal: cached list, %.3f ms" % ms, ms < 0.5)

# 3.0: many characters (the sheet's characters copied up to 20+), 400 records — the left panel and «Все персонажи»
L.execute("""
local chars = MountSheetSyncSheet.chars
local n = #chars
for k = 1, 5 do
  for i = 1, n do
    local c = chars[i]
    chars[#chars + 1] = { name = c.name .. " " .. k, keys = { "copy " .. k .. " " .. i }, items = c.items }
  end
end
""")
check("speed test sheet has 20+ characters", len(g.MountSheetSyncSheet.chars) >= 20, len(g.MountSheetSyncSheet.chars))
rebuild_all = L.eval("""function(ns) return function()
  MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1   -- new list: caches are dropped
  ns.GetSummary()
  ns.GetAttemptsList()
  return ns.GetAllRemaining() end end""")(ns)
rebuild_all()
t0 = time.perf_counter()
for _ in range(10):
    rebuild_all()
ms = (time.perf_counter() - t0) / 10 * 1000
check("all %d characters + summary + attempts rebuilt: %.1f ms" % (len(g.MountSheetSyncSheet.chars), ms), ms < 40)
t0 = time.perf_counter()
for _ in range(200):
    ns.GetSummary()
    ns.GetAllRemaining()
ms = (time.perf_counter() - t0) / 200 * 1000
check("unchanged: cached characters and summary, %.3f ms" % ms, ms < 0.5)
w.win.Show(w.win)
w.click_all()
check("«Все персонажи» with 20+ characters: the bar under the columns", w.win.gridSlider._shown and w.win.gridSlider._max == len(g.MountSheetSyncSheet.chars) - 7,
      (w.win.gridSlider._shown, w.win.gridSlider._max))
check("left panel lists them all (the ScrollBox scrolls)", len(w.char_rows()) == len(g.MountSheetSyncSheet.chars) + 1, len(w.char_rows()))

# 3.0.13: «Попытки» with 90 rares on every character and 400 records of many characters (the player's data: ~40 ms in
# the imitation, a hitch on entering a dungeon). Rebuilt once a minute while rares are in the list.
L.execute("""
local sheet = MountSheetSyncSheet
sheet.mounts = {}
for i = 1, 90 do
  local boss = "Редкий зверь " .. i
  sheet.mounts[i] = { kind = "rare", mount = "Маунт рара " .. i, boss = boss, names = { string.lower(boss) }, p = 0.01, n = i, d = {} }
end
for _, ch in ipairs(sheet.chars) do
  local items = {}
  for _, it in ipairs(ch.items or {}) do items[#items + 1] = it end
  for i = 1, 90 do
    items[#items + 1] = { kind = "rare", mount = "Маунт рара " .. i, boss = "Редкий зверь " .. i, names = { "редкий зверь " .. i }, every = "daily", d = {} }
  end
  ch.items = items
end
sheet._byMount, sheet._hasRare = nil, nil
local kills, who = MountSheetSyncDB.kills, { "Эйра", "Элтара", "Эллин", "Каэлия", "Мирна" }
for i = 1, 400 do
  kills[i] = { id = "R" .. i, boss = (i % 20 == 0) and ("Редкий зверь " .. (i / 20 + 1)) or ("Босс номер " .. i), char = who[i % 5 + 1],
               realm = "Ревущий фьорд", kind = (i % 20 == 0) and "world" or ((i % 2 == 0) and "raid" or "party"), difficultyID = 16,
               weekEnd = MSS_NS.WeekEnd(), time = MOCK.now - 7200 + i }
end
kills[401] = { id = "R401", boss = "Редкий зверь 1", char = "Эйра", realm = "Ревущий фьорд", kind = "world", time = MOCK.now - 60,
               weekEnd = MSS_NS.WeekEnd() }
""")
attempts = L.eval("function(ns) return function() ns.rev = ns.rev + 1; return ns.GetAttemptsList() end end")(ns)
attempts()
t0 = time.perf_counter()
for _ in range(10):
    rows = attempts()
ms = (time.perf_counter() - t0) / 10 * 1000
check("«Попытки» with 90 rares x %d characters and 400 records rebuilt (the journal has changed): %.1f ms" % (len(g.MountSheetSyncSheet.chars), ms),
      ms < 15)
first = [rows[i] for i in range(1, len(rows) + 1) if rows[i].name == "Маунт рара 1"]
check("…and still counted right: rare 1 killed today by Эйра — one character fewer left",
      len(first) == 1 and first[0].left == len(g.MountSheetSyncSheet.chars) - 1,
      [(r.name, r.left, r.n) for r in first])

# 3.0.13: the same data in «Осталось» and «Все персонажи» — each rare row looked through the whole journal for every
# character (the player's data: 17.5 ms > 5 ms for 6 characters with 402 rare rows)
left = L.eval("""function(ns) return function()
  MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
  local all = ns.GetAllRemaining()
  ns.GetSummary()
  for _, c in ipairs(all) do
    if c.name == "Эйра" then
      for _, e in ipairs(c.r.items or {}) do
        if e.item.mount == "Маунт рара 1" then return e.done == true end
      end
    end
  end
  return "no row"
end end""")(ns)
left()
t0 = time.perf_counter()
for _ in range(10):
    done = left()
ms = (time.perf_counter() - t0) / 10 * 1000
check("«Осталось» of all %d characters + «Все персонажи», 90 rares each, 400 records: %.1f ms" % (len(g.MountSheetSyncSheet.chars), ms),
      ms < 25)
check("…and rare 1, killed by Эйра a minute ago, is done in her list", done is True, done)

# 3.3.0: the program has not run for a month, and the journal holds 1200 kills it has not seen. Each click on a character asked every
# row about every one of them; now the answer is kept until the journal or the lists change. Counted in Lua steps, not in milliseconds.
late = start(guard=False, before="""
local sheet, cat = MountSheetSyncSheet, MSS_NS.CATALOG
sheet.mounts, sheet.known, sheet.seen, sheet.generated = cat.mounts, cat.known, {}, MOCK.now - 30 * 86400
for i = 1, 1200 do
  local m = cat.mounts[i % #cat.mounts + 1]
  MountSheetSyncDB.kills[i] = { id = "L" .. i, boss = m.boss, char = "Элтара", charKey = "Player-1602-0E1715", kind = m.kind, difficultyID = 16,
    time = MOCK.now - (1300 - i) * 1800, weekEnd = 1 }
end
""")
check("the rows of the program's list", late.L.eval("#MountSheetSyncSheet.mounts") > 100, late.L.eval("#MountSheetSyncSheet.mounts"))
late.L.execute("""
n, data, db = MSS_NS, MountSheetSyncSheet, MountSheetSyncDB
function Steps(f) local k = 0 debug.sethook(function() k = k + 1 end, "", 100) f() debug.sethook() return k end
function Count() SUM = 0 for _, m in ipairs(data.mounts) do SUM = SUM + n.CountNow(m, data, db.kills, n.Match.KnownIds(data)) end end
n.rev = n.rev + 1
FIRST, WAS = Steps(Count), SUM
AGAIN, SAME = Steps(Count), SUM
""")
check("the kills the program has not seen are looked through once, not at every click (%d > %d hundreds of steps)" % (late.L.eval("FIRST"), late.L.eval("AGAIN")),
      late.L.eval("AGAIN * 5 < FIRST") and late.L.eval("WAS == SAME and WAS > 300"), late.L.eval("WAS"))
late.L.execute("""
local m
for _, x in ipairs(data.mounts) do if x.kind == "world" then m = x break end end
function Now() return n.CountNow(m, data, db.kills, n.Match.KnownIds(data)) end
db.kills[#db.kills + 1] = { id = "L0", boss = m.boss, char = "Эйра", charKey = MOCK.guid, kind = "world", difficultyID = 0, time = MOCK.now, weekEnd = n.WeekEnd() }
BEFORE = Now()
n.mobs = db.kills[#db.kills]
n.AnotherMob(MOCK.guid, m.boss, MOCK.now + 1)
AFTER = Now()
""")
check("…and looked through again when a record has grown in place", late.L.eval("AFTER") == late.L.eval("BEFORE") + 1, (late.L.eval("BEFORE"), late.L.eval("AFTER")))
late.L.execute("""
local hers, id, row = {}, nil, nil
for _, c in ipairs(data.chars) do for _, it in ipairs(c.name == "Эйра" and c.items or {}) do hers[it.mount] = it end end
for _, x in ipairs(n.GetAttemptsList()) do
  if not row and x.kind == "raid" and x.left > 1 and x.diff == "Mythic" and hers[x.raw.mount] then id, row = x.id, hers[x.raw.mount] end
end
function Left() for _, x in ipairs(n.GetAttemptsList()) do if x.id == id then return x.left end end end
ALL = Left()
db.kills[#db.kills + 1] = { id = "L9", boss = row.boss, encounterID = row.e and row.e[1], char = "Эйра", charKey = MOCK.guid, realm = MOCK.realm, kind = "raid", difficultyID = 16, time = MOCK.now, weekEnd = n.WeekEnd() }
KILLED = Left()
MOCK.now, MOCK.untilReset = MOCK.now + MOCK.untilReset + 600, 604800 - 600
NEXT = Left()
""")
check("a new week, and nobody has killed anything yet: the boss is open to all again",
      late.L.eval("KILLED == ALL - 1 and NEXT == ALL"), [late.L.eval(x) for x in ("ALL", "KILLED", "NEXT")])
env.checks += late.checks
env.finish()
