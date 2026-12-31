"""Dungeons do not wait for the week: normal ones can be repeated at once, heroic ones come back with the daily reset."""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
local ns = MSS_NS
ns.UI.Toggle()
local c = MountSheetSyncSheet.chars[1]
KEY = ns.GetPlayer().key
DAILY = 3600
C_DateAndTime = C_DateAndTime or {}
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAILY end
local function row(id,boss,diff,d,place)
  return {id=id,kind="dungeon",boss=boss,diff=diff,d=d,mount="Mount "..id,place=place,names={ns.Norm(boss)},p=.01}
end
NORMAL = row(69,"Baron","Normal",{1},"Stratholme")
HEROIC = row(185,"Anzu","Heroic",{2},"Sethekk Halls")
MYTHIC = row(995,"Harlan","Mythic",{23},"Freehold")
WALK = row(781,"Doomwalker","Timewalking",{24},"Anywhere")
MARKED = row(213,"Kael","Heroic",{2},"Terrace"); MARKED.y = true
c.items = {NORMAL,HEROIC,MYTHIC,WALK,MARKED}
c.off = {}
MountSheetSyncSheet.chars = {c}
for _,it in ipairs(c.items) do for _,d in ipairs(it.d) do MountSheetSyncSheet.known[#MountSheetSyncSheet.known+1]=d end end
function changed() MountSheetSyncSheet.generated=MountSheetSyncSheet.generated+1; ns.OnChange(); RunTimers() end
local count=0
function killed(item,ago)
  local k=MountSheetSyncDB.kills
  local p=ns.GetPlayer()
  count=count+1
  k[#k+1]={id="T-"..count,time=time()-ago,char=p.name,realm=p.realm,charKey=p.key,kind="party",boss=item.boss,
    instance=item.place,difficultyID=item.d[1],weekEnd=ns.WeekEnd()}
  changed()
end
function entry(item)
  for _,e in ipairs(ns.GetRemaining().items) do if e.item==item then return e end end
end
MountSheetSyncDB.kills={}
changed()
""")
entry, item = g.entry, lambda n: g[n]


def counts():
    r = ns.GetRemaining()
    return r.left, r.total



cycle = L.eval("function(row) return (MSS_NS.DungeonCycle(row)) end")
check("cycles: normal repeats, heroic daily, mythic and timewalking weekly",
      [cycle(item(n)) for n in ("NORMAL", "HEROIC", "MYTHIC", "WALK")] == ["repeat", "daily", None, None])
check("…a raid on normal or an achievement is neither", cycle(L.table_from({"kind": "raid", "diff": "Normal"})) is None
      and cycle(L.table_from({"kind": "dungeon", "diff": "Heroic", "src": "reward"})) is None)
check("the repeatable one is not in the week's number", counts() == (3, 4), counts())
g.killed(item("NORMAL"), 60)
e = entry(item("NORMAL"))
check("killed a minute ago: still in the list, no tick, the number is the same", e.repeatable and not e.done and counts() == (3, 4), counts())
g.killed(item("HEROIC"), 60)
e = entry(item("HEROIC"))
check("heroic killed today: done, comes back with the daily reset", e.done and ns.AgainIn(e) == 3600 and counts() == (2, 4), (e.done, e.againAt, counts()))
check("…the plan leaves it out, the repeatable one stays", not entry(item("NORMAL")).done)
g.DAILY = 86400 - 30   # the reset was half a minute ago: the kill is yesterday's
g.changed()
e = entry(item("HEROIC"))
check("after the daily reset it is to kill again, the same week", not e.done and e.againAt is None and counts() == (3, 4), counts())
g.killed(item("MYTHIC"), 60)
check("mythic: done for the week, no «again in»", entry(item("MYTHIC")).done and entry(item("MYTHIC")).againAt is None)
check("heroic marked in the sheet, day unknown: trust it for the week", entry(item("MARKED")) is None)
g.killed(item("MARKED"), 2 * 86400)
check("…with the day known: two days ago does not count", entry(item("MARKED")) is not None and not entry(item("MARKED")).done)

summary = {s["item"]["boss"]: s for s in ns.GetSummary().values()}
check("grid: the repeatable one in its own group", summary["Baron"].kind == "repeat" and summary["Anzu"].kind == "dungeon")
L.execute("""
local ns = MSS_NS
VIEW = ns.UI.private.GridView(ns.GetSummary(), ns.GetAllRemaining())
for _,e in ipairs(VIEW.list) do
  if e.gridItem==NORMAL then ROW=e end
  if e.text and not e.cols then LAST=e.text end
end
LEFT = ns.UI.private.RemainingView(ns.GetRemaining(), true)
for _,e in ipairs(LEFT.list) do if e.text and not e.cols then LEFTLAST=e.text end end
""")
check("…its row has no circles, the attempts instead, and the menu knows who farms it",
      g.ROW.names is None and g.ROW.farm is not None and "поп" in str(g.ROW["values"].status), str(g.ROW["values"].status))
check("…the section goes after the week's ones, in both lists", "Можно повторять" in g.LAST and "Можно повторять" in g.LEFTLAST, (g.LAST, g.LEFTLAST))
env.finish()
