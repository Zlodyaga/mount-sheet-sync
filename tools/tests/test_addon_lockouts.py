"""3.3.0: the game's list of lockouts must not turn one kill into two attempts: the raid was switched to another difficulty after
the kill (one lockout, the boss is listed under the new difficulty), the list came in the second of the reset.

  python3 test_addon_lockouts.py
"""
from addon_env import start

env = start(with_sheet=False, before="""
C_DateAndTime.GetSecondsUntilDailyReset = function() return MOCK.daily or 40000 end
""")
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
rows = {}
for _, m in ipairs(s.CATALOG.items) do if m.place == "Firelands" then rows[#rows+1] = m end end
bird, lord = rows[1], rows[2]
for _, m in ipairs(s.CATALOG.items) do
  if m.kind == "dungeon" and m.d and m.e and m.im and not heroic then for _, d in ipairs(m.d) do if d == 2 then heroic = m end end end
  if m.kind == "world" and m.e and not world then world = m end
end
SAVED, BOSSES = {}, {}       -- what the game has saved for the character
function GetNumSavedInstances() return #SAVED end
function GetSavedInstanceInfo(i)
  local v = SAVED[i]
  return v.name, 100 + i, v.reset or MOCK.untilReset, v.diff, v.locked ~= false, v.extended or false, 1, v.raid ~= false, 10, "D" .. v.diff,
    #v.bosses, 1, false, v.map
end
function GetSavedInstanceEncounterInfo(i, j) local b = SAVED[i].bosses[j]; return b[1], 1, b[2], false end
function GetNumSavedWorldBosses() return #BOSSES end
function GetSavedWorldBossInfo(i) return BOSSES[i][1], 1, BOSSES[i][2] end
function firelands(diff, dead1, dead2, more)
  local v = { name = "Огненные Просторы", diff = diff, map = 720, bosses = { { bird.boss, dead1 }, { lord.boss, dead2 } } }
  for k, x in pairs(more or {}) do v[k] = x end
  return v
end
function inside(diff) MOCK.inst = { name = "Огненные Просторы", type = "raid", diff = diff, max = 10, id = 720 } end
function scan() Fire("UPDATE_INSTANCE_INFO") Advance(2) RunTimers() end
function kill(m, diff) Advance(120) Fire("ENCOUNTER_END", m.e[1], m.boss, diff, 10, 1) end
function tries(m) for _, r in ipairs(s.GetAttemptsList()) do if r.id == m.id then return r.n end end end
function done(m) for _, e in ipairs(s.GetRemaining().items) do if e.item.id == m.id then return e.done == true end end end
function fresh() db.kills = {} db.week = nil s.Journal.Attach(db) SAVED, BOSSES = {}, {} CHAT = {} s.scanned = true db.standalone.attempts = {} db.standalone.seen = {} s.BuildStandalone() s.Changed() end
Fire("PLAYER_LOGIN") Advance(20) RunTimers()
""")
check("the catalog has two bosses of one raid, a heroic dungeon and a world boss", L.eval("#rows >= 2 and bird.id ~= lord.id and heroic ~= nil and world ~= nil"))

# one lockout, its difficulty changed after the first boss
for old, new, what in ((3, 5, "normal > heroic"), (6, 4, "heroic > normal"), (3, 4, "10 > 25 players of one lockout")):
    L.execute("""
    fresh() inside(%d) kill(bird, %d) SAVED = { firelands(%d, true, false) } scan()
    inside(%d) kill(lord, %d) SAVED = { firelands(%d, true, true) } scan() scan()
    """ % (old, old, old, new, new, new))
    check("the raid switched, %s: one attempt for each boss" % what, L.eval("tries(bird)") == 1 and L.eval("tries(lord)") == 1 and L.eval("#db.kills") == 2,
          (L.eval("tries(bird)"), L.eval("tries(lord)"), L.eval("#db.kills")))
check("...the chat does not call the old kill found", "Найдено в сохранениях" not in env.chat(), env.chat())
L.execute("ID = db.kills[1].id db.kills = {} s.Journal.Attach(db) scan()")
check("...the records gone from the log: the old kill comes back under its own number, not as a new one",
      L.eval("tries(bird)") == 1 and L.eval("(function() for _, k in ipairs(db.kills) do if k.id == ID then return true end end end)()") is True, L.eval("tries(bird)"))
L.execute("fresh() inside(5) SAVED = { firelands(5, true, false) } scan() kill(lord, 3) SAVED = { firelands(3, true, true) } scan()")
check("a kill found in the lockouts, then switched: still one", L.eval("tries(bird)") == 1 and L.eval("tries(lord)") == 1, (L.eval("tries(bird)"), L.eval("tries(lord)")))

# two lockouts of one raid: both are attempts
L.execute("fresh() inside(3) kill(bird, 3) SAVED = { firelands(3, true, false), firelands(4, true, false) } scan()")
check("10 and 25 players saved apart: two attempts", L.eval("tries(bird)") == 2, L.eval("tries(bird)"))
L.execute("fresh() inside(3) kill(bird, 3) SAVED = { firelands(3, true, false, { locked = false, extended = true }), firelands(6, true, false) } scan()")
check("...the first one prolonged: it is still in the list", L.eval("tries(bird)") == 2, L.eval("tries(bird)"))
L.execute("fresh() inside(14) kill(bird, 14) SAVED = { firelands(16, true, false) } scan()")
check("the difficulties of new raids are saved apart: two kills", L.eval("#db.kills") == 2, L.eval("#db.kills"))

# an old raid has one lockout for all its difficulties: a boss dies there once a week, whatever the mount drops on
L.execute('''
for _, i in ipairs(s.CATALOG.items) do if i.id == 253 then ten = i elseif i.id == 250 then many = i elseif i.id == 363 then lich = i end end
function dies(m, diff) fresh() MOCK.inst = { name = m.place, type = "raid", diff = diff, max = 10, id = m.im } kill(m, diff) s.Changed() end
''')
for mount, other, diff, what in (("ten", "many", 3, "Sartharion with 10 players: the drake of 25 is gone too"), ("many", "ten", 4, "...with 25: the drake of 10")):
    L.execute("dies(%s, %d)" % (mount, diff))
    check(what, L.eval("done(%s)" % mount) is True and L.eval("done(%s)" % other) is True, (L.eval("done(%s)" % mount), L.eval("done(%s)" % other)))
for diff in (3, 4, 5, 6):
    L.execute("dies(lich, %d)" % diff)
    check("the Lich King dead on difficulty %d: no Invincible till the reset" % diff,
          L.eval("done(lich)") is True, L.eval("done(lich)"))
L.execute("dies(lich, 15)")
check("...a difficulty the raid does not have closes what it always did", L.eval("done(lich)") is True, L.eval("done(lich)"))

# the same boss under the name of another language, on another difficulty of the one lockout
L.execute('''
for _, n in ipairs(lord.names) do if n:find("^[%a \']+$") then foreign = n end end
fresh() inside(3) kill(lord, 3) SAVED = { { name = "Firelands", diff = 4, map = 720, bosses = { { foreign, true } } } } scan()
''')
check("the raid switched, and the language of the game too: still one kill", L.eval("#db.kills") == 1 and L.eval("tries(lord)") == 1, (L.eval("foreign"), L.eval("#db.kills"), L.eval("tries(lord)")))
L.execute('''fresh() inside(14) kill(lord, 14) SAVED = { { name = "Firelands", diff = 15, map = 720, bosses = { { foreign, true } } } } scan()''')
check("...in a raid with a lockout of its own for each difficulty: two", L.eval("#db.kills") == 2, L.eval("#db.kills"))
for diff in (3, 6):
    L.execute('''fresh() s.AddManual(lich.boss) SAVED = { { name = lich.place, diff = %d, map = 631, bosses = { { lich.boss, true } } } } scan()''' % diff)
    check("marked by hand, then found in the lockout of difficulty %d: one kill of this week" % diff, L.eval("s.CountThisWeek()") == 1, L.eval("s.CountThisWeek()"))

# the list came in the second of the reset: last week's lockouts are not this week's kills
L.execute("""
fresh() SAVED = { firelands(5, true, true, { reset = 1 }) } BOSSES = { { world.boss, 1 } }
MOCK.untilReset = 604799 scan()
""")
check("last week's lockouts seen a second after the reset: nothing new", L.eval("#db.kills") == 0 and L.eval("tries(bird)") == 0 and L.eval("done(bird)") is False,
      (L.eval("#db.kills"), L.eval("tries(bird)"), L.eval("done(bird)")))
L.execute("MOCK.untilReset = 300 SAVED = { firelands(5, true, false) } BOSSES = { { world.boss, 300 } } scan()")
check("five minutes before the reset this week's lockouts still count", L.eval("tries(bird)") == 1 and L.eval("tries(world)") == 1, (L.eval("tries(bird)"), L.eval("tries(world)")))
L.execute("""
MOCK.untilReset = 300000 fresh()
function dungeon(reset) SAVED = { { name = heroic.place, raid = false, diff = 2, map = heroic.im, reset = reset, bosses = { { heroic.boss, true } } } } end
MOCK.daily = 86399 dungeon(1) scan()
""")
check("a heroic dungeon of yesterday seen a second after the daily reset: nothing new", L.eval("#db.kills") == 0, L.eval("#db.kills"))
L.execute("MOCK.daily = 86000 dungeon(86000) scan()")
check("...today's counts", L.eval("tries(heroic)") == 1, L.eval("tries(heroic)"))
L.execute("fresh() MOCK.daily = 200 dungeon(200) scan()")
check("...also in the last minutes of the day", L.eval("tries(heroic)") == 1, L.eval("tries(heroic)"))
env.finish()
