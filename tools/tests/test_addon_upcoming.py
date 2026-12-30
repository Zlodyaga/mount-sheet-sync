"""3.3.0: mounts of the next game patch are in the catalog already (soon) and stay out of every list until this game has them.

  python3 test_addon_upcoming.py
"""
from addon_env import start

env = start(with_sheet=False)
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
soon = {}
for _, m in ipairs(s.CATALOG.items) do if m.soon then soon[#soon+1] = m end end
function find(rows, id) for _, m in ipairs(rows or {}) do if (m.item or m).id == id then return m end end end
function shown()   -- how many of them the player can see anywhere
  local n = 0
  for _, m in ipairs(soon) do
    for _, one in ipairs(s.GetAllRemaining()) do n = n + (find(one.r.items, m.id) and 1 or 0) + (find(one.r.off, m.id) and 1 or 0) end
    for _, row in ipairs(s.GetSummary()) do n = n + (row.mount == m.mount and 1 or 0) end
    n = n + (find(s.GetAttemptsList(), m.id) and 1 or 0) + (find(MountSheetSyncSheet.mounts, m.id) and 1 or 0)
  end
  return n
end
""")
check("the catalog has rows that wait for the next patch", L.eval("#soon >= 2"), L.eval("#soon"))
check("every one of them has a farming tip and a point of its entrance",
      L.eval("(function() for _, m in ipairs(soon) do local at; for id in pairs(s.ENTRANCES) do at = at or id == 1327 or id == 1329 end "
             "if not (s.FARM_TIPS.ru[m.id] and s.FARM_TIPS.de[m.id]) or not at then return false end end return true end)()"))
check("without the companion: nowhere while the game does not know the mount", L.eval("shown() == 0"), L.eval("shown()"))
L.execute("before = #MountSheetSyncSheet.chars[1].items")
L.execute("""
local me = s.GetPlayer()
for _, m in ipairs(soon) do
  s.Journal.Add({id="early-"..m.id, kind=m.kind, char=me.name, charKey=me.key, guid=me.guid, time=time(), weekEnd=s.WeekEnd(), boss=m.boss, difficultyID=16})
end
""")
check("a kill of its boss is only logged", L.eval("shown() == 0"))
L.execute("db.kills = {} for _, m in ipairs(soon) do MOCK.mounts[m.id] = { m.mount, 900000 + m.id } end s.BuildStandalone() s.Changed()")
check("the patch is out: in the lists of every character", L.eval("#MountSheetSyncSheet.chars[1].items == before + #soon") and L.eval(
    "(function() for _, one in ipairs(s.GetAllRemaining()) do for _, m in ipairs(soon) do if not find(one.r.items, m.id) then return false end end end return true end)()"))
L.execute("""
local me, m = s.GetPlayer(), soon[1]
s.Journal.Add({id="kill-"..m.id, kind=m.kind, char=me.name, charKey=me.key, guid=me.guid, time=time(), weekEnd=s.WeekEnd(), boss=m.boss, difficultyID=16})
s.Changed()
""")
check("...and its boss counts as killed", L.eval("find(s.GetAllRemaining()[1].r.items, soon[1].id).done == true"))

# with the companion the rows come from the table; a character it does not have gets the built-in rows
first, env = env, start(with_sheet=True)
env.checks[:0] = first.checks
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
extra = function()
  for _, ch in ipairs(MountSheetSyncSheet.chars) do
    if ch.extra then for _, list in ipairs({ch.items, ch.off}) do for _, m in ipairs(list) do if m.soon then return true end end end end
  end
  return false
end
""")
check("with the companion: not on a character the table does not have", L.eval("extra() == false"))
env.finish()
