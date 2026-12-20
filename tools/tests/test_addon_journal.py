"""MSS-02 (3.0.14): the kill journal never drops a record the program has not handled yet. Records whose ids are in
SheetData's seen (program 2.10.4+) keep the old rule (three weeks, the newest 400); the others live up to 45 days and
2000 records, and whatever is removed anyway is counted in db.journalLost and said once in chat.
Each case logs in with a prepared journal (the login prunes it) and checks what is left.

    python3 test_addon_journal.py
"""
import json, os, sys

from addon_env import start, HERE

STATUS = json.load(open(os.path.join(HERE, "status_left.json"), encoding="utf-8"))
DAY = 86400
ALL = []


def check(name, cond, extra=None):
    ALL.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:600]))


def login(groups, seen_prefixes=(), with_sheet=True, old_program_at=None):
    """groups: (prefix, count, age of the oldest in seconds, step in seconds); ids in seen_prefixes are «handled» (seen of
    program 2.10.4). old_program_at: an older program's list without seen, made that many seconds ago."""
    lua = ["local k = MountSheetSyncDB.kills", "local key = 'Эйра-Ревущий фьорд'"]
    seen = {}
    for prefix, count, oldest, step in groups:
        lua.append("for i = 1, %d do k[#k + 1] = { id = '%s' .. i, boss = 'Босс ' .. i, char = 'Эйра', charKey = key, kind = 'party', "
                   "difficultyID = 23, time = MOCK.now - %d + (i - 1) * %d, weekEnd = MOCK.now } end" % (count, prefix, oldest, step))
        if prefix in seen_prefixes:
            seen.update({"%s%d" % (prefix, i): True for i in range(1, count + 1)})
    status = dict(STATUS)
    if old_program_at is None:
        status["seen"] = seen
    else:
        status.pop("seen", None)
        lua.append("MountSheetSyncSheet.generated = MOCK.now - %d" % old_program_at)
    env = start(status, with_sheet=with_sheet, before="\n".join(lua))
    env.g.RunTimers()
    env.g.Advance(15)
    env.g.RunTimers()
    left = env.L.eval("""(function()
      local c = {}
      for _, r in ipairs(MountSheetSyncDB.kills) do local p = r.id:match('^%a+'); c[p] = (c[p] or 0) + 1 end
      local jl = MountSheetSyncDB.journalLost
      return c, jl and jl.n or 0, jl and jl.first or 0, jl and jl.last or 0
    end)()""")
    counts = {k: v for k, v in left[0].items()}
    lines = env.chat().split("\n")
    if any("ошибка" in ln for ln in lines):
        check("no Lua errors in chat", False, lines)
    chat = [ln for ln in lines if "Журнал убийств" in ln]
    return env, counts, left[1], chat


env, c, lost, chat = None, None, None, None
# handled records: the old rule, the newest 400, exactly at the boundaries
for n in (399, 400, 401, 450, 451, 900):
    env, c, lost, _ = login([("S", n, n * 60, 60)], seen_prefixes=("S",))
    check("handled: %d records at login > %d left, nothing counted lost" % (n, min(n, 400)), c.get("S", 0) == min(n, 400) and lost == 0, (c, lost))

# not handled yet (old program without seen, or the program not running): nothing goes up to 2000 / 45 days
for n in (401, 451, 900):
    env, c, lost, _ = login([("U", n, n * 60, 60)])
    check("not handled: %d records at login are all kept" % n, c.get("U", 0) == n and lost == 0, (c, lost))

# 20 characters x 25 kills since the program last ran, on top of 400 handled ones of last week
env, c, lost, _ = login([("S", 400, 8 * DAY, 60), ("U", 500, 2 * DAY, 60)], seen_prefixes=("S",))
check("400 handled + 500 not handled (20 alts x 25 kills): all 900 stay", c == {"S": 400, "U": 500} and lost == 0, (c, lost))

# age: 21 days ±1 s for handled records, 45 days ±1 s for the others
env, c, lost, _ = login([("A", 1, 21 * DAY, 0), ("B", 1, 21 * DAY + 1, 0)], seen_prefixes=("A", "B"))
check("handled: exactly 21 days old stays, a second older goes (not lost: the program has it)",
          c == {"A": 1} and lost == 0, (c, lost))
env, c, lost, chat = login([("A", 1, 21 * DAY + 1, 0), ("B", 1, 45 * DAY, 0), ("C", 1, 45 * DAY + 1, 0)])
check("not handled: 21 days + 1 s and exactly 45 days stay; 45 days + 1 s is removed and counted lost",
          c == {"A": 1, "B": 1} and lost == 1, (c, lost))
check("…and the chat says it once, with the number", len(chat) == 1 and "1" in chat[0], chat)
st = env.L.eval("{ MSS_NS.JournalState() }")
check("/mss check: 2 records, 2 not handled, the program's ids are there, the lost record counted",
          st[1] == 2 and st[2] == 2 and st[3] is True and st[4].n == 1, (st[1], st[2], st[3]))

# the cap: 2001 not handled > the oldest one is removed and counted
env, c, lost, _ = login([("U", 2001, 2001 * 60, 60)])
check("not handled: 2001 > 2000 kept, the oldest counted lost", c.get("U", 0) == 2000 and lost == 1, (c, lost))
oldest = env.L.eval("MountSheetSyncDB.kills[1].id")
check("…the one removed is the oldest", oldest == "U2", oldest)

# without the program (no SheetData.lua): the same keeping, the loss counted, but no chat warning
env, c, lost, chat = login([("C", 1, 45 * DAY + 1, 0), ("D", 3, 3600, 60)], with_sheet=False)
check("no program at all: an old record is counted lost but the chat stays quiet", c == {"D": 3} and lost == 1 and not chat, (c, lost, chat))

# an older program (no seen): records not newer than its list count as handled (the old rule), newer ones are kept
env, c, lost, _ = login([("H", 450, 10 * DAY, 60), ("U", 100, 3600, 30)], old_program_at=DAY)
check("older program: 450 records before its list > the newest 400, the 100 after it all stay",
      c == {"H": 400, "U": 100} and lost == 0, (c, lost))
st = env.L.eval("{ MSS_NS.JournalState() }")
check("…/mss check says there are no ids from the program", st[3] is False and st[2] == 100, (st[2], st[3]))

# inside a session: 460 new kills the program has not read — nothing is removed (before 3.0.14 the 451st cut 51)
env, c, lost, _ = login([("U", 440, 3 * DAY, 60)], old_program_at=4 * DAY)
env.L.execute("""
MOCK.inst = { name = "Подземелье", type = "party", diff = 23, max = 5, id = 1 }
for i = 1, 20 do Fire("ENCOUNTER_END", 900000 + i, "Новый босс " .. i, 23, 5, 1); RunTimers(); Advance(300) end
""")
n_now = env.L.eval("#MountSheetSyncDB.kills")
check("in the session: 440 + 20 kills past 450 and the AddRecord prune keeps all 460", n_now == 460, n_now)

print("\n%d/%d checks passed" % (sum(ALL), len(ALL)))
sys.exit(0 if all(ALL) else 1)
