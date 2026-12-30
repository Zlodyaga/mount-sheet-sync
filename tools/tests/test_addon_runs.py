"""Mount Sheet Sync 3.0.7: how long a run takes, from the player's own runs (Runs.lua) — start on entering, end at the
last mount boss, /reload and a short exit keep the run, long runs and runs the player turned off are not averaged.

    python3 test_addon_runs.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check

L.execute("""
local db = MountSheetSyncDB
db.journal = { instances = { { id = 758, name = "Цитадель Ледяной Короны", raid = true, map = 631 },
                             { id = 759, name = "Ульдуар", raid = true, map = 603 } },
               encounters = { { id = 1101, j = 1624, name = "Лорд Ребрад", i = 758 },
                              { id = 1106, j = 1636, name = "Король-лич", i = 758 },
                              { id = 1143, j = 1649, name = "Йогг-Сарон", i = 759 } } }
local s = MountSheetSyncSheet
s.mounts = {
  { kind = "raid", mount = "Непобедимый", boss = "Король-лич", names = { "король-лич" }, n = 10, p = 0.01, id = 9001, je = 1636 },
  { kind = "raid", mount = "Голова Мимирона", boss = "Йогг-Сарон", names = { "йогг-сарон" }, n = 4, p = 0.01, id = 9002, je = 1649 },
}
s.generated = time()
function Enter(map) MOCK.inst = { name = "x", type = "raid", diff = 6, max = 25, id = map }; Fire("PLAYER_ENTERING_WORLD") end
function Leave() MOCK.inst = { name = "Даларан", type = "none", diff = 0, max = 0, id = 1 }; Fire("ZONE_CHANGED_NEW_AREA") end
function Kill(id) Fire("ENCOUNTER_END", id, "Босс", MOCK.inst.diff > 0 and MOCK.inst.diff or 6, 25, 1) end
""")

def runs(i):
    r = ns.Runs(i)
    return len(r) if r else 0


g.Enter(631)
check("entering ICC (a mount boss there): a run starts", g.MountSheetSyncDB.runOpen is not None and g.MountSheetSyncDB.runOpen.inst == 758)
g.Advance(300)
g.Kill(1101)
check("a boss without a mount: the run goes on, nothing kept", g.MountSheetSyncDB.runOpen is not None and runs(758) == 0)
g.Advance(300)
g.Enter(631)   # /reload inside
check("/reload inside: the same run", g.MountSheetSyncDB.runOpen is not None and g.MountSheetSyncDB.runOpen.kills == 0 and g.MountSheetSyncDB.runOpen.left is None)
g.Advance(300)
g.Kill(1106)
check("the last mount boss killed: the run is kept — 15 min", g.MountSheetSyncDB.runOpen is None and runs(758) == 1 and ns.Runs(758)[1].secs == 900,
      runs(758) and ns.Runs(758) and ns.Runs(758)[1].secs)
avg, n = ns.RunAverage(758)
check("…average 15 min from 1 run, in the row tooltip", avg == 900 and n == 1 and "~15 мин на заход (по 1)" == str(ns.RunTip(758)), (avg, n, ns.RunTip(758)))

# entering and leaving without kills: nothing
g.Enter(631)
g.Advance(120)
g.Leave()
g.Advance(700)
g.Leave()
check("in and out without a mount boss: not a run", runs(758) == 1 and g.MountSheetSyncDB.runOpen is None)

# a short exit and back: the same run; Ulduar's end at Yogg
g.Enter(603)
t0 = g.MountSheetSyncDB.runOpen.start
g.Advance(600)
g.Leave()
g.Advance(300)
g.Enter(603)
check("out and back within 10 min: the same run", g.MountSheetSyncDB.runOpen.start == t0)
g.Advance(600)
g.Kill(1143)
check("Ulduar: 20 min to Yogg-Saron", runs(759) == 1 and ns.Runs(759)[1].secs == 1500, runs(759) and ns.Runs(759)[1].secs)

# a long run (3 h): kept, not averaged until turned back on
g.Enter(631)
g.Advance(3 * 3600)
g.Kill(1106)
check("a 3 h run is kept and marked long", runs(758) == 2 and ns.Runs(758)[2].long is True)
check("…not in the average", ns.RunAverage(758)[0] == 900)
ns.SetRunCounted(758, 2, True)
check("…turned back on by the player: averaged", ns.RunAverage(758)[0] == (900 + 3 * 3600) / 2)
ns.SetRunCounted(758, 1, False)
check("a run turned off: not averaged", ns.RunAverage(758)[0] == 3 * 3600)
ns.DeleteRun(758, 2)
check("delete: gone; the turned-off one alone gives no average", runs(758) == 1 and ns.RunAverage(758) is None and ns.RunTip(758) is None)
ns.SetRunCounted(758, 1, True)

# by difficulty: a row's own difficulties (item.d) average only their runs; a run of unknown difficulty fits any
L.execute('MOCK.inst = { name = "x", type = "raid", diff = 3, max = 10, id = 631 }; Fire("PLAYER_ENTERING_WORLD")')
g.Advance(600)
g.Kill(1106)
check("a 10-player run: kept with its difficulty", runs(758) == 2 and ns.Runs(758)[2].diff == 3, runs(758))
check("…all runs: 12.5 min", ns.RunAverage(758)[0] == 750)
check("…the row's 25 heroic: only its run", ns.RunAverage(758, L.table(6))[0] == 900 and str(ns.RunTip(758, L.table(6))) == "~15 мин на заход (по 1)")
check("…the row's 10 normal: only its run", ns.RunAverage(758, L.table(3, 5))[0] == 600)
check("…no runs of the row's difficulty: nothing", ns.RunAverage(758, L.table(16)) is None and ns.RunTip(758, L.table(16)) is None)
ns.Runs(758)[2].diff = None
check("…unknown difficulty: fits any row", ns.RunAverage(758, L.table(16))[0] == 600)
ns.DeleteRun(758, 2)

# a mount boss kill after leaving: not counted; a run left with a kill keeps the time up to that kill
g.Enter(631)
g.Advance(400)
g.Kill(1101)
g.Leave()
g.Advance(700)
g.Leave()
check("left after a boss without a mount: not a run", runs(758) == 1)

# the Attempts tab: the «Мин.» column and sorting by chance per minute
rows = list(ns.GetAttemptsList().values())
check("two rows in the counter", len(rows) == 2)
check("secret instance info: left alone", (L.execute("MOCK.inst = { name = SECRET, type = SECRET, diff = SECRET, max = 0, id = SECRET }; Fire('PLAYER_ENTERING_WORLD'); return true")) is True)
L.execute("""
MOCK.inst = { name = "x", type = "raid", diff = 6, max = 25, id = 631 }
for i = 1, 25 do Fire("PLAYER_ENTERING_WORLD"); Advance(60); Fire("ENCOUNTER_END", 1106, "Король-лич", 6, 25, 1); Advance(700); MOCK.inst = { name = "Д", type = "none", diff = 0, max = 0, id = 1 }; Fire("ZONE_CHANGED_NEW_AREA"); MOCK.inst = { name = "x", type = "raid", diff = 6, max = 25, id = 631 } end
""")
check("…25 more runs: 20 kept", runs(758) == 20, runs(758))
# the line on entering (3.0.8): the instance's mounts on this difficulty, once per entering
def notes():
    return env.chat().count("Здесь маунт")
L.execute("MountSheetSyncDB.enterSeen = nil")
g.Leave()
before = notes()
g.Enter(631)
last = env.chat().split(chr(10))[-1]
check("entering ICC: «Здесь маунт: …» with the boss, chance and the next attempt", notes() == before + 1
      and "Здесь маунт: Непобедимый (Король-лич, 1%) - попытка 11" in last, last)
check("…Ulduar's mount is not in it", "Голова Мимирона" not in last)
g.Leave()
g.Advance(120)
g.Enter(631)
check("back within 10 min (/reload, exit and back): not again", notes() == before + 1)
g.Leave()
g.Advance(700)
L.execute("MSS_NS.GetAttemptsList()[1].raw.d = { 16 }; MSS_NS.GetAttemptsList()[2].raw.d = { 16 }")
g.Enter(631)
check("a row of another difficulty (mythic only, entered 25 heroic): nothing", notes() == before + 1)
L.execute("MSS_NS.GetAttemptsList()[1].raw.d = nil; MSS_NS.GetAttemptsList()[2].raw.d = nil")
g.Leave()
g.Advance(700)
L.execute("MountSheetSyncDB.enterNote = false")
g.Enter(631)
check("the tick off: nothing", notes() == before + 1)
L.execute("MountSheetSyncDB.enterNote = nil; MountSheetSyncDB.quiet = true")
g.Leave()
g.Advance(700)
g.Enter(631)
check("«no chat messages»: nothing", notes() == before + 1)
L.execute("MountSheetSyncDB.quiet = nil")
g.Leave()
g.Advance(700)
g.Enter(631)
check("…on again: the line", notes() == before + 2)
g.Leave()

# 3.0.9: right after entering the game does not know the difficulty yet (GetInstanceInfo gives 0) — 3.0.8 kept that 0,
# and such runs fitted no row: «Мин.» stayed empty while the tooltip (all runs) had a time
g.Advance(700)
L.execute("MSS_NS.Runs(758)[1].diff = 0")
check("3.0.9: a run kept with difficulty 0 (3.0.8) counts for any row", ns.RunAverage(758, L.table(6)) is not None)
L.execute('MOCK.inst = { name = "x", type = "raid", diff = 0, max = 25, id = 631 }; Fire("PLAYER_ENTERING_WORLD")')
run = g.MountSheetSyncDB.runOpen
check("…entering with difficulty 0: the run starts without one, no line yet", run is not None and run.diff is None and notes() == before + 2,
      (run and run.diff, notes() - before))
L.execute("MOCK.inst.diff = 6; RunTimers()")
check("…a moment later the game knows it: into the run, and the line (25 heroic: the Lich King's mount)",
      g.MountSheetSyncDB.runOpen.diff == 6 and notes() == before + 3 and "Непобедимый" in env.chat().split(chr(10))[-1],
      (g.MountSheetSyncDB.runOpen.diff, notes() - before))
g.Leave()
g.Advance(700)
L.execute('MOCK.inst = { name = "x", type = "raid", diff = 0, max = 25, id = 631 }; Fire("PLAYER_ENTERING_WORLD")')
L.execute('Fire("ENCOUNTER_END", 1101, "Лорд Ребрад", 5, 10, 1)')
check("…or the first boss fight tells it (ENCOUNTER_END)", g.MountSheetSyncDB.runOpen.diff == 5, g.MountSheetSyncDB.runOpen.diff)
g.Leave()

# 3.2.0-alpha3: the game gives bosses of a few instances only (Dragon Soul, Karazhan, old dungeons have none): the run is
# recognised by the row itself, by the fight number or the name
g.Advance(700)
L.execute("""
local j, s = MountSheetSyncDB.journal, MountSheetSyncSheet
j.instances[3] = { id = 187, name = "Душа Дракона", raid = true, map = 967 }
j.instances[4] = { id = 76, name = "Зул'Гуруб", map = 859 }
MountSheetSyncDB.journal = { instances = j.instances, encounters = j.encounters }
s.mounts[3] = { kind = "raid", mount = "Эксперимент 12-Б", boss = "Ультраксион", names = { "ультраксион" }, e = { 1297 }, n = 1, p = 0.01, id = 9003, je = 331, im = 967 }
s.mounts[4] = { kind = "dungeon", mount = "Тигр", boss = "Верховная жрица Килнара", names = { "верховная жрица килнара" }, n = 1, p = 0.01, id = 9004, im = 859 }
s.generated = s.generated + 1
""")
g.Enter(967)
g.Advance(780)
L.execute('Fire("ENCOUNTER_END", 1292, "Морхок", 6, 25, 1)')
check("no bosses in the journal: another boss does not end the run", runs(187) == 0 and g.MountSheetSyncDB.runOpen is not None)
L.execute('Fire("ENCOUNTER_END", 1297, "Ultraxion", 6, 25, 1)')
check("…the mount boss by its fight number does — 13 min", runs(187) == 1 and ns.Runs(187)[1].secs == 780, runs(187))
g.Leave()
g.Advance(700)
L.execute('MOCK.inst = { name = "x", type = "party", diff = 2, max = 5, id = 859 }; Fire("PLAYER_ENTERING_WORLD")')
g.Advance(240)
L.execute('Fire("ENCOUNTER_END", 1180, "Верховная жрица Килнара", 2, 5, 1)')
check("…and by name, a dungeon row without any number", runs(76) == 1 and ns.Runs(76)[1].secs == 240, runs(76))
g.Leave()

# leaving and coming back on another difficulty is another run, known at once or a moment later
g.Advance(700)
g.Enter(967)
g.Advance(300)
g.Leave()
g.Advance(60)
L.execute('MOCK.inst = { name = "x", type = "raid", diff = 5, max = 10, id = 967 }; Fire("PLAYER_ENTERING_WORLD")')
run = g.MountSheetSyncDB.runOpen
check("back on another difficulty: a new run", run.diff == 5 and run.start == g.MOCK.now, (run.diff, g.MOCK.now - run.start))
g.Advance(100)
g.Leave()
at = g.MOCK.now
L.execute('MOCK.inst = { name = "x", type = "raid", diff = 0, max = 10, id = 967 }; Fire("PLAYER_ENTERING_WORLD"); MOCK.inst.diff = 3; RunTimers()')
run = g.MountSheetSyncDB.runOpen
check("…also when the game tells it later, from the entry", run.diff == 3 and run.start == at, (run.diff, run.start - at))
g.Leave()

# an estimate is for the plan only: «Мин.» stays with own runs
check("the plan's estimate: by the fight, by the map, none for current raids", (ns.RunGuess(L.table_from({"je": 331})), ns.RunGuess(L.table_from({"im": 2289})),
      ns.RunGuess(L.table_from({"je": 2740, "im": 2913}))) == (780, 600, None))
# a difficulty without the mount is not a run for it
L.execute("""
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.je == 1636 or m.id == 363 then m.d = { 6 } end end
MSS_NS.OnChange() Advance(3600)
function try(diff, known)
  MountSheetSyncDB.runs["758"] = nil
  MOCK.inst = { name = "x", type = "raid", diff = known and diff or 0, max = 10, id = 631 }
  Fire("PLAYER_ENTERING_WORLD") Advance(300)
  local before = #(MSS_NS.Runs(758) or {})
  Fire("ENCOUNTER_END", 1106, "Король-лич", diff, 10, 1)
  local got = #(MSS_NS.Runs(758) or {}) - before
  MOCK.inst = { name = "x", type = "none", diff = 0, max = 0, id = 1 }
  Fire("ZONE_CHANGED_NEW_AREA") Advance(700) Fire("ZONE_CHANGED_NEW_AREA")
  return got
end
""")
check("a difficulty the mount does not drop on: no run, known at once or from the fight", (g["try"](3, True), g["try"](3, False)) == (0, 0))
check("…the right one: a run", (g["try"](6, True), g["try"](6, False)) == (1, 1))
check("…never in the average", ns.RunAverage(759, L.table(14)) is None or ns.Runs(759) is not None)
env.finish()
