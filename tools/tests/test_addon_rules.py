"""What is one attempt and one character (3.2.3): a second kill of a world boss in the same week, a rare before and after
the daily reset, a bonus roll next to a kill found in the saved instances, a mount learned without a kill, a renamed character.

    python3 test_addon_rules.py
"""
from addon_env import start

env = start(with_sheet=False)
L, g, check = env.L, env.g, env.check
ev = L.eval
L.execute(r"""
s, db = MSS_NS, MountSheetSyncDB
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAILY end
DAILY = 40000
MOCK.inst = { name = "Пандария", type = "none", diff = 0, max = 0, id = 870 }
for i = 1, 5 do RunTimers() end
function kill(boss) local id = boss == "Галеон" and 1563 or 1564 Fire("ENCOUNTER_END", id, boss, 0, 40, 1) Fire("BOSS_KILL", id, boss) RunTimers() end
function count(boss) local n = 0 for _, r in ipairs(db.kills) do if r.boss == boss then n = n + 1 end end return n end
function wait(sec) Advance(sec) DAILY = DAILY - sec if DAILY <= 0 then DAILY = DAILY + 86400 end end
kill("Ша Злости")
""")
check("a world boss: one record of the two events", ev("count('Ша Злости')") == 1)
L.execute("wait(1200) kill('Ша Злости')")
check("the same boss again this week: its loot is once a week, not one more attempt", ev("count('Ша Злости')") == 1)
L.execute("wait(60) kill('Галеон')")
check("another boss counts", ev("count('Галеон')") == 1)
L.execute("me = MOCK.guid MOCK.name, MOCK.guid = 'Элтара', 'Player-1602-0ABCDEF2' wait(1200) kill('Ша Злости')")
check("another character: its own attempt", ev("count('Ша Злости')") == 2)
L.execute("MOCK.name, MOCK.guid = 'Эйра', me wait(604800) kill('Ша Злости')")
check("next week: an attempt again", ev("count('Ша Злости')") == 3)

# the coin goes to the boss just killed, not to one the scan of the saved instances has added after it
L.execute(r"""
wait(20)
db.kills[#db.kills + 1] = { id = "W-x-1", boss = "Налак", kind = "world", difficultyID = 0, char = MOCK.name, charKey = MOCK.guid, time = time(), weekEnd = s.WeekEnd() }
wait(20)
Fire("CURRENCY_DISPLAY_UPDATE", 697, 9, -1)
""")
check("a bonus roll is of the boss just killed, not of one found in the saved instances", ev("db.kills[#db.kills].coin and db.kills[#db.kills].boss") == "Ша Злости",
      ev("db.kills[#db.kills].boss"))

# the boss's name was hidden, so only the scan knows it; a rare was looted before it
L.execute(r"""
wait(1000)
for i, id in ipairs({ "D-x-1", "W-x-2" }) do
  db.kills[#db.kills + 1] = { id = id, boss = i == 1 and "Рар" or "Ундаста", kind = "world", difficultyID = 0, char = MOCK.name, charKey = MOCK.guid, time = time(), weekEnd = s.WeekEnd() }
  wait(20)
end
Fire("CURRENCY_DISPLAY_UPDATE", 697, 8, -1)
""")
check("...a rare looted before a boss known only from the saved instances does not take its roll", ev("db.kills[#db.kills].boss") == "Ундаста", ev("db.kills[#db.kills].boss"))

# a rare two minutes before the daily reset and two minutes after it
L.execute(r"""
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.kind == "rare" and type(m.npcs) == "table" and m.npcs[1] then rare = m break end end
npc = rare.npcs[1]
function loot(i)
  GetNumLootItems = function() return 1 end
  GetLootSourceInfo = function() return "Creature-0-1-870-" .. i .. "-" .. npc .. "-00000000" .. i, 1 end
  Fire("LOOT_READY") Fire("LOOT_OPENED")
end
DAILY = 120
loot(1) A = count(rare.boss)
wait(60) loot(2) B = count(rare.boss)
wait(180) loot(3) C = count(rare.boss)
""")
check("a rare: one attempt, another corpse in a minute is the same kill", ev("A") == 1 and ev("B") == 1, (ev("A"), ev("B")))
check("...after the daily reset it is a new attempt", ev("C") == 2, ev("C"))

# learned with no attempt at all: bought or given (the mounts of the covenants cannot be: test_addon_shadowlands.py)
L.execute(r"""
local list = s.GetAttemptsList()
for _, e in ipairs(list) do if (e.n or 0) == 0 and e.id and not s.COVENANT_MOUNTS[e.id] then none = e break end end
for _, e in ipairs(list) do if (e.n or 0) > 0 and e.id then some = e break end end
for _, e in ipairs({ none, some }) do MOCK.mounts[e.id] = { e.name, e.id, "x" } end
Fire("NEW_MOUNT_ADDED", none.id) RunTimers()
Fire("NEW_MOUNT_ADDED", some.id) RunTimers()
D, E = db.drops and db.drops[tostring(none.id)], db.drops and db.drops[tostring(some.id)]
""")
check("a mount learned with no attempt: collected, but not \"dropped\"", ev("D") is None and ev("db.kills[#db.kills].kind") == "mount")
check("...with attempts: dropped", ev("E and E.n") == ev("some.n"), ev("some.n"))

# renamed: the same GUID
L.execute(r"""
n0 = 0 for _ in pairs(db.chars) do n0 = n0 + 1 end
old = s.RememberCharacter()
db.standalone.skipped = db.standalone.skipped or {}
db.standalone.skipped[old] = true
MOCK.name = "Эйрина"
new = s.RememberCharacter()
n1 = 0 for _ in pairs(db.chars) do n1 = n1 + 1 end
""")
check("a renamed character stays one, with its choice", ev("n0 == n1 and new ~= old and db.chars[old] == nil and db.chars[new].name == 'Эйрина' "
      "and db.standalone.skipped[new] and not db.standalone.skipped[old]"), (ev("n0"), ev("n1")))
L.execute("SETTINGS = 0 s.ToggleSettings = function() SETTINGS = SETTINGS + 1 end SlashCmdList.MOUNTSHEETSYNC('Настройки') SlashCmdList.MOUNTSHEETSYNC(' НАСТРОЙКИ ')")
check("Russian commands with capitals", ev("SETTINGS") == 2, ev("SETTINGS"))
env.finish()
