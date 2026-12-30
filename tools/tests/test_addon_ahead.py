"""3.3.0: the lists of all characters are built before the window is opened - one character a frame, out of combat, window closed.

    python3 test_addon_ahead.py
"""
from addon_env import start

env = start(with_sheet=False, before="""
MountSheetSyncDB.chars = {}
for i, name in ipairs({ "Эйра", "Элтара", "Торвин", "Мирна", "Каэлия" }) do
  MountSheetSyncDB.chars[name .. "-Ревущий фьорд"] = { name = name, realm = "Ревущий фьорд", classFile = "MAGE", level = 80,
    guid = i == 1 and MOCK.guid or "Player-1602-0000000" .. i, faction = "Horde", seen = MOCK.now }
end
FIGHT, BUILT = false, 0
function InCombatLockdown() return FIGHT end
local real = MSS_NS.BuildRemaining
MSS_NS.BuildRemaining = function(...)
  if BROKEN then error("broken on purpose") end
  BUILT = BUILT + 1
  return real(...)
end
""")
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
ns = MSS_NS
function frames(n)
  local out = {}
  for i = 1, n do
    local was = BUILT
    RunTimers()
    out[i] = BUILT - was
  end
  return out
end
-- What the lists say, to compare the ones built ahead with the ones built in one go.
function said()
  local out = {}
  for _, c in ipairs(ns.GetAllRemaining()) do
    local s = {}
    for _, e in ipairs(c.r.items) do s[#s + 1] = tostring(e.done) .. ":" .. tostring(e.by and e.by.id) .. ":" .. tostring(e.againAt) end
    out[#out + 1] = c.name .. "/" .. c.r.left .. "/" .. c.r.total .. "/" .. table.concat(s, ",")
  end
  for _, r in ipairs(ns.GetSummary()) do out[#out + 1] = tostring(r.item.boss) .. "=" .. table.concat(r.names, ",") .. "/" .. tostring(r.idle) end
  return table.concat(out, ";")
end
function kill(boss, id) Fire("ENCOUNTER_END", id, boss, 16, 20, 1) end
""")


def frames(n):
    return list(g.frames(n).values())


n = L.eval("#MountSheetSyncSheet.chars")
seen = frames(40)
check("after the login the lists are built by themselves, one character a frame", n == 5 and max(seen) == 1 and g.BUILT >= n, (seen, g.BUILT))
L.execute("BUILT = 0 ns.GetAllRemaining() ns.GetSummary()")
check("…and nothing is left to build when they are asked for", g.BUILT == 0, g.BUILT)
L.execute("BUILT = 0 ns.UI.Toggle()")
check("…the first opening of the window takes them ready", g.BUILT <= 1 and L.eval("ns.UI.state.frame:IsShown() and true or false"), g.BUILT)
L.execute("BUILT = 0 kill('Тюремщик', 2537)")
seen = frames(6)
check("the open window builds them itself, at once", max(seen) >= n and sum(seen) <= n + 1, seen)

L.execute("ns.UI.Toggle() RunTimers() BUILT = 0 kill('Лихувим, главный зодчий', 2539)")
check("the window is closed: a kill builds nothing at the same moment", g.BUILT == 0)
seen = frames(20)
check("…but a character a frame later on", max(seen) == 1 and sum(seen) == n, seen)
L.execute("BUILT = 0 AHEAD = said() KEPT = BUILT ns.rev = ns.rev + 1 PLAIN = said()")
check("the lists are the same as built in one go", g.KEPT == 0 and g.AHEAD == g.PLAIN and g.BUILT == n and len(g.AHEAD) > 1000)

# a change in the middle: what was built before it is thrown away
L.execute("ns.Changed()")
frames(3)
L.execute("kill('Хейлондрус', 2529) BUILT = 0")
seen = frames(20)
L.execute("BUILT = 0 AHEAD = said() KEPT = BUILT ns.rev = ns.rev + 1 PLAIN = said()")
check("a kill in the middle: started again, the lists know of it", sum(seen) == n and max(seen) == 1 and g.KEPT == 0 and g.AHEAD == g.PLAIN, seen)

# the window opened in the middle: everything at once, nothing twice
L.execute("ns.Changed()")
frames(3)
L.execute("BUILT = 0 ns.UI.Toggle() OPENED = BUILT")
frames(10)
L.execute("ROSTER = #ns.RosterList() ns.UI.Toggle()")
check("the window opened in the middle does not wait and doubles nobody", g.OPENED >= n and g.ROSTER == n, (g.OPENED, g.ROSTER))

L.execute("FIGHT = true ns.Changed() BUILT = 0")
seen = frames(12)
check("nothing in combat", sum(seen) == 0, seen)
L.execute("FIGHT = false")
seen = frames(20)
check("…and after it as usual", sum(seen) == n and max(seen) == 1, seen)
L.execute("ns.Changed()")
frames(3)
L.execute("FIGHT = true BUILT = 0")
check("combat in the middle stops it", sum(frames(5)) == 0)
L.execute("FIGHT = false")
frames(20)

# a broken list must not stop the next ones
L.execute("CHAT = {} BROKEN = true ns.Changed()")
frames(5)
L.execute("BROKEN = nil BUILT = 0 SAID = table.concat(CHAT, '|') CHAT = {} ns.Changed()")
seen = frames(20)
check("an error is said once, the next change builds again", "broken on purpose" in g.SAID and sum(seen) == n, (g.SAID, seen))
L.execute("BUILT = 0 ns.ListsAhead()")
check("nothing changed: nothing to build", sum(frames(6)) == 0)

# rares: only the records that can be of a rare are looked at, and the last kill still wins
L.execute("""
local rare
for _, it in ipairs(MountSheetSyncSheet.chars[1].items) do
  if it.kind == "rare" and not it.group and it.every == "daily" and it.names and it.names[1] then rare = it break end
end
local db, key = ns.GetDB(), MOCK.guid
local function rec(id, kind, ago) return { id = id, boss = rare.names[1], kind = kind, time = time() - ago, charKey = key, weekEnd = ns.WeekEnd() } end
db.kills = { rec("a", "world", 500000), rec("b", "party", 10), rec("c", "world", 60), rec("d", "raid", 5), rec("e", "mount", 1) }
ns.Journal.Attach(db)
ns.rev = ns.rev + 1
for _, c in ipairs(ns.GetAllRemaining()) do
  for _, e in ipairs(c.r.items) do
    if c.current and e.item == rare then RARE = tostring(e.by and e.by.id) .. "|" .. tostring(e.done) end
  end
end
""")
check("a rare is closed by its own last kill, not by a raid boss of the same name", g.RARE == "c|true", g.RARE)
env.finish()
