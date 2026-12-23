"""MSS-04: the journal caches are never stale. Match.KillsWhere keeps one selection per journal state (the table, its
length, its last record) and ns.BossHint one answer per name (SameStamp). That is safe while the journal only grows
at the end or is replaced by a new table; every way the addon changes it is run here, and after each one every
cached selection must equal a fresh pass over the journal and the boss hint must show the new count.

    python3 test_addon_cache.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check

L.execute("""
local ns = MSS_NS
local M = ns.Match
local sheet = MountSheetSyncSheet
sheet.mounts = { { id = 999051, mount = "Маунт кеша", boss = "Босс кеша", p = 0.01, n = 10, kind = "world",
                   sheet = "Мировые боссы", names = { "босс кеша" } } }
sheet._byMount, sheet._hasRare = nil, nil
sheet.generated = MOCK.now - 3600
MOCK.mounts[999051] = { "Маунт кеша", 999051, "Источник" }
local realInfo = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id)
  local r = { realInfo(id) }
  if id == 999051 then r[11] = false end
  return unpack(r, 1, 13)
end
local kills = MountSheetSyncDB.kills
for i = #kills, 1, -1 do kills[i] = nil end

local ch = { keys = { M.Norm(MOCK.name) } }
-- every cached selection against a fresh pass; "" when all equal, else the first slot that differs
function CacheDiff()
  local k = MountSheetSyncDB.kills
  local probes = { { "after", tonumber(sheet.generated) }, { "coin", true }, { "reset", ns.WeekEnd() }, { "by", ch }, { "rare", ch } }
  for _, pr in ipairs(probes) do
    local slot, key = pr[1], pr[2]
    local got = M.KillsWhere(k, slot, key)
    local want = {}
    for _, rec in ipairs(k) do
      if M.KILL_KEEP[slot](rec, key) then want[#want + 1] = rec end
    end
    if #got ~= #want then return slot .. ": " .. #got .. " cached, " .. #want .. " fresh" end
    for i = 1, #want do
      if got[i] ~= want[i] then return slot .. ": record " .. i .. " differs" end
    end
  end
  return ""
end
function HintN()
  local h = ns.BossHint("Босс кеша")
  return h[1] and h[1].n or -1
end
function WorldKill(name)
  MOCK.inst = { name = "", type = "none", diff = 0, max = 0, id = 0 }
  Fire("ENCOUNTER_END", 0, name, 0, 1, 1); RunTimers()
  Advance(200)
end
""")

steps = []
def step(name):
    steps.append((name, L.eval("CacheDiff()"), L.eval("HintN()")))

# warm both caches first, so every step below has to invalidate them
L.eval("HintN()"); step("empty journal")
L.execute('WorldKill("Босс кеша")'); step("kill (AddRecord appends)")
L.execute('Fire("CURRENCY_DISPLAY_UPDATE", 697, 0, -1); RunTimers(); Advance(5)'); step("bonus roll (rec.coined in place + a coin record)")
L.execute('ns = MSS_NS; ns.AddManual("Босс кеша"); RunTimers(); Advance(5)'); step("manual mark")
L.execute('WorldKill("Другой босс")'); step("kill of another boss")
L.execute('MSS_NS.ResetWeek(); RunTimers(); Advance(5)'); step("week reset record")
# the journal over 450: AddRecord + Prune replace the table (records the program has not seen all stay, MSS-02)
L.execute("""
local k = MountSheetSyncDB.kills
for i = 1, 460 - #k do
  k[#k + 1] = { id = "F" .. i, boss = "Мелкий босс " .. i, char = MOCK.name, charKey = MSS_NS.GetPlayer().key, kind = "party",
                difficultyID = 23, time = MOCK.now - 1000 + i, weekEnd = MSS_NS.WeekEnd() }
end
""")
step("460 records added directly (same table)")
# a world boss gives one attempt a week per character: the next two kills are of others
L.execute('MOCK.guid = "Player-1602-0ABCDEF2"; WorldKill("Босс кеша")'); step("kill over 450 (Prune: a new table)")
L.execute('MSS_NS.ClearLog(); RunTimers()'); step("journal cleared")
L.execute('MOCK.guid = "Player-1602-0ABCDEF3"; WorldKill("Босс кеша")'); step("kill after clearing")

bad = [(n, d) for n, d, _ in steps if d != ""]
check("every cached KillsWhere selection equals a fresh pass after each journal change (%d steps)" % len(steps), not bad, bad)
hints = [h for _, _, h in steps]
print("hint counts by step:", list(zip([n for n, _, _ in steps], hints)))
check("the boss hint follows the journal: +1 for the kill, +1 for the bonus roll, +1 for the manual mark",
      hints[0] == 10 and hints[1] == 11 and hints[2] == 12 and hints[3] == 13, hints[:4])
check("…another boss, the reset and records of other bosses change nothing; clearing the log keeps this week (3.2.0)",
      hints[4] == hints[5] == hints[6] == 13 and hints[8] == 14 and hints[9] == 15, hints)
check("…and the kill past 450 adds one: the prune keeps records the program has not seen (MSS-02; before 3.0.14 it cut "
      "the oldest 61 with this boss's three, 13 > 11)", hints[7] == 14, hints[7])

env.finish()
