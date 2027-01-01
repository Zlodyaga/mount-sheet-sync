"""3.3.0: the player joins a group whose raid is half done and accepts its lockout. The bosses that were dead already are closed for
the week, but they are not attempts: the player has not killed them.

  python3 test_addon_foreign.py
"""
from addon_env import start

env = start(with_sheet=False, before="function RespondInstanceLock() end")
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
rows = {}
for _, m in ipairs(s.CATALOG.items) do if m.place == "Firelands" then rows[#rows+1] = m end end
bird, lord = rows[1], rows[2]
SAVED, PROMPT = {}, nil      -- what the game has saved for the character; the question it asks
function GetNumSavedInstances() return #SAVED end
function GetSavedInstanceInfo(i)
  local v = SAVED[i]
  return v.name, 100 + i, MOCK.untilReset, v.diff, true, v.extended or false, 1, true, 10, "Героический", #v.bosses, 1, false, v.map
end
function GetSavedInstanceEncounterInfo(i, j) local b = SAVED[i].bosses[j]; return b[1], 1, b[2], false end
function GetInstanceLockTimeRemaining()
  local dead = 0
  for _, b in ipairs(PROMPT or {}) do dead = dead + (b[2] and 1 or 0) end
  return 60, false, #(PROMPT or {}), dead
end
function GetInstanceLockTimeRemainingEncounter(i) return PROMPT[i][1], "", PROMPT[i][2], false end
function inside(map, diff, kind) MOCK.inst = { name = "Огненные Просторы", type = kind or "raid", diff = diff, max = 10, id = map } end
function ask(map, diff, event) fresh() inside(map, diff) PROMPT = { { bird.boss, true }, { lord.boss, false } } Fire(event or "INSTANCE_LOCK_START") end
function own(diff) SAVED = { { name = "Огненные Просторы", diff = diff or 5, map = 720, bosses = { { bird.boss, true }, { lord.boss, false } } } } end
function outside() MOCK.inst = { name = "Восточные королевства", type = "none", diff = 0, max = 0, id = 0 } end
function scan() Fire("UPDATE_INSTANCE_INFO") Advance(2) RunTimers() end
function tries(m) for _, r in ipairs(s.GetAttemptsList()) do if r.id == m.id then return r.n end end end
function row(m) for _, e in ipairs(s.GetRemaining().items) do if e.item.id == m.id then return e end end end
function kills() local n = 0 for _, k in ipairs(db.kills) do n = n + 1 end return n end
function history() local n = 0 for _, v in pairs(db.history and db.history.weeks or {}) do for _, c in pairs(v.chars or v) do if type(c) == "table" then n = n + (c.kills or 0) end end end return n end
function fresh() db.kills = {} db.week = nil s.Journal.Attach(db) SAVED = {} PROMPT = nil CHAT = {} s.scanned = true db.standalone.attempts = {} db.standalone.seen = {} s.BuildStandalone() s.Changed() end
Fire("PLAYER_LOGIN") Advance(20) RunTimers()
fresh()
""")
check("the catalog has two bosses of one raid", L.eval("#rows >= 2 and bird.id ~= lord.id"), L.eval("#rows"))

# a group's lockout accepted
L.execute("""
inside(720, 5)
PROMPT = { { bird.boss, true }, { lord.boss, false } }
Fire("INSTANCE_LOCK_START")
before = s.CountThisWeek()
SAVED = { { name = "Огненные Просторы", diff = 5, map = 720, bosses = PROMPT } }
PROMPT = nil
Fire("INSTANCE_LOCK_STOP") scan()
""")
check("the dead boss is closed for the week", L.eval("row(bird).done == true and row(lord).done ~= true"))
check("...but it is not an attempt", L.eval("tries(bird)") == 0, L.eval("tries(bird)"))
check("...and not a kill of the character", L.eval("s.CountThisWeek() == before and history() == 0"), L.eval("history()"))
check("the chat says so once", env.chat().count("сохранении группы") == 1 and "Найдено в сохранениях" not in env.chat(), env.chat())
check("the log says who killed it", "до входа" in L.eval("s.Describe(db.kills[1])"), L.eval("s.Describe(db.kills[1])"))
check("the record carries the word every version of the program knows", L.eval("db.kills[1].again == true and db.kills[1].kind == 'raid'"))
L.execute("Advance(60) Fire('ENCOUNTER_END', lord.e[1], lord.boss, 5, 10, 1) SAVED[1].bosses[2][2] = true Advance(6) RunTimers() scan()")
check("the boss killed together afterwards is an attempt", L.eval("tries(lord)") == 1 and L.eval("tries(bird)") == 0 and L.eval("kills()") == 2,
      (L.eval("tries(lord)"), L.eval("tries(bird)"), L.eval("kills()")))
L.execute("s.ClearLog() outside() scan()")
check("the log cleared: the record comes back as it was", L.eval("tries(bird)") == 0 and L.eval("row(bird).done == true"), L.eval("tries(bird)"))

# declined: the player is put outside, later an own raid of the same size
L.execute("""
fresh() inside(720, 5)
PROMPT = { { bird.boss, true }, { lord.boss, false } }
Fire("INSTANCE_LOCK_START") PROMPT = nil Fire("INSTANCE_LOCK_STOP")
outside() scan() inside(720, 5)
SAVED = { { name = "Огненные Просторы", diff = 5, map = 720, bosses = { { bird.boss, true }, { lord.boss, false } } } }
scan()
""")
check("declined: an own kill found in the lockouts is an attempt", L.eval("tries(bird)") == 1, L.eval("tries(bird)"))

L.execute("""
fresh() inside(720, 3)
PROMPT = { { bird.boss, true } }
Fire("INSTANCE_LOCK_WARNING")
SAVED = { { name = "Огненные Просторы", diff = 5, map = 720, bosses = PROMPT } }
scan()
""")
check("normal and heroic of one size are one lockout", L.eval("tries(bird)") == 0 and L.eval("row(bird).done == true"))
L.execute("""
fresh() inside(720, 4)
PROMPT = { { bird.boss, true } }
Fire("INSTANCE_LOCK_START")
SAVED = { { name = "Огненные Просторы", diff = 5, map = 720, bosses = PROMPT } }
scan()
""")
check("...another size is the same lockout: not the character's own either", L.eval("tries(bird)") == 0, L.eval("tries(bird)"))
L.execute("""
fresh() inside(720, 4)
PROMPT = { { bird.boss, true } }
Fire("INSTANCE_LOCK_START") MountSheetSyncDB.lock.size = 4
SAVED = { { name = "Огненные Просторы", diff = 4, map = 720, bosses = PROMPT } }
scan()
""")
check("...accepted in the version before, which took the sizes apart: the same", L.eval("tries(bird)") == 0, L.eval("tries(bird)"))
L.execute("""
fresh() inside(720, 5)
PROMPT = { { bird.boss, false }, { lord.boss, false } }
Fire("INSTANCE_LOCK_START")
SAVED = { { name = "Огненные Просторы", diff = 5, map = 720, bosses = { { bird.boss, true }, { lord.boss, false } } } }
scan()
""")
check("a lockout with everybody alive changes nothing", L.eval("tries(bird)") == 1, L.eval("tries(bird)"))
L.execute("""
fresh() outside()
SAVED = { { name = "Огненные Просторы", diff = 5, map = 720, bosses = { { bird.boss, true } } } }
scan()
""")
check("a kill the addon has missed (no question asked) is an attempt as before", L.eval("tries(bird)") == 1)
# the answer is told apart from leaving
L.execute("ask(720, 5) RespondInstanceLock(true) PROMPT = nil Fire('INSTANCE_LOCK_STOP') outside() own() scan()")
check("accepted and left before the scan: still not an attempt", L.eval("tries(bird)") == 0 and L.eval("row(bird).done == true"), L.eval("tries(bird)"))
check("...it is kept in the saved file: a reload before the scan changes nothing", L.eval("MountSheetSyncDB.lock.yes == true and MountSheetSyncDB.lock.key == s.GetPlayer().key"))
L.execute("ask(720, 5) RespondInstanceLock(false) PROMPT = nil Fire('INSTANCE_LOCK_STOP') own() scan()")
check("declined, the own raid found at once: an attempt", L.eval("tries(bird)") == 1 and L.eval("db.lock == nil"), L.eval("tries(bird)"))
L.execute("ask(720, 5) Advance(60) PROMPT = nil Fire('INSTANCE_LOCK_STOP') outside() own() scan()")
check("no answer until the time is up: the game saves the character itself", L.eval("tries(bird)") == 0, L.eval("tries(bird)"))
L.execute("ask(720, 5) Advance(20) PROMPT = nil Fire('INSTANCE_LOCK_STOP') outside() scan() own() scan()")
check("gone without an answer: nothing was accepted", L.eval("tries(bird)") == 1, L.eval("tries(bird)"))
L.execute("ask(720, 5, 'INSTANCE_LOCK_WARNING') RespondInstanceLock(true) PROMPT = nil Fire('INSTANCE_LOCK_STOP') outside() scan() own() scan()")
check("a mere warning confirmed is not a lockout yet", L.eval("tries(bird)") == 1, L.eval("tries(bird)"))
L.execute("ask(720, 5) RespondInstanceLock(true) PROMPT = nil Fire('INSTANCE_LOCK_STOP') outside() own() scan() Advance(MOCK.untilReset + 60) MOCK.untilReset = 604800 - 60 s.BuildStandalone() s.Changed() scan()")
check("a week later the same bosses are his own", L.eval("tries(bird)") == 1 and L.eval("db.lock == nil"), L.eval("tries(bird)"))
L.execute("""
ask(720, 5) RespondInstanceLock(true) PROMPT = nil Fire('INSTANCE_LOCK_STOP') outside()
local name, guid = MOCK.name, MOCK.guid
MOCK.name, MOCK.guid = "Элтара", "Player-1602-0ABCDEF0" s.RememberCharacter() s.BuildStandalone() s.Changed() own() scan()
OTHER, KEPT = tries(bird), db.lock ~= nil
MOCK.name, MOCK.guid = name, guid s.BuildStandalone() s.Changed() scan()
""")
check("another character's raid meanwhile is not touched, the answer waits for its own character",
      L.eval("OTHER") == 1 and L.eval("KEPT") is True and L.eval("tries(bird)") == 1, (L.eval("OTHER"), L.eval("KEPT"), L.eval("tries(bird)")))
L.execute("""
fresh() inside(720, 2, "party") PROMPT = { { bird.boss, true } } Fire("INSTANCE_LOCK_START") RespondInstanceLock(true)
DAY = db.lock.till - time()
""")
check("a heroic dungeon's answer lasts until the daily reset", 0 < L.eval("DAY") <= 86400, L.eval("DAY"))
env.finish()
