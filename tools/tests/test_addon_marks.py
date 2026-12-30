"""3.3.0: marks made by hand together with «not farming», «Hide» and characters taken off the list (a bug hunt with Codex).

    python3 test_addon_marks.py
"""
from addon_env import start

env = start(with_sheet=False)
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
me = s.GetPlayer()
KEY = me.name.."-"..me.realm
T = time()
function pick(test) for _, m in ipairs(s.CATALOG.items) do if m.id and not m.ach and not m.faction and m.src ~= "reward" and test(m) then return m end end end
world = pick(function(m) return m.kind=="world" end)
daily = pick(function(m) return s.DungeonCycle(m)=="daily" end)
raid = pick(function(m) return m.kind=="raid" and not m.sep end)
raid2 = pick(function(m) return m.kind=="raid" and not m.sep and m.boss~=raid.boss end)
function fresh(mode)
  db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week, db.hideKinds, db.attemptEdits = {}, nil, nil, nil, nil, nil, nil
  db.mode = mode MountSheetSyncSheet = nil s.programSheet = nil
  db.chars = {[KEY]={name=me.name, realm=me.realm, guid=me.key, seen=T, since=T-100}, ["Другой-Мир"]={name="Другой", realm="Мир", guid="Player-2", seen=T, since=T-100}}
end
function login(l) MountSheetSyncSheet=l s.programSheet=nil s.StartMode() s.rev=(s.rev or 0)+1 end
function add(m) return s.AddManual(m.boss) and 1 or 0 end
function copy(m, y) local c={} for k,v in pairs(m) do c[k]=v end c.y=y return c end

fresh("local") login()
A = add(world) s.SetListed(KEY, false) A = A .. add(world) .. add(raid) .. add(raid)
s.SetListed(KEY, true) A = A .. add(world)
fresh("local") login()
D = add(daily) .. add(daily) s.AddPlan(daily, "row", false) s.rev=s.rev+1 D = D .. add(daily)
Advance(86400*1) D = D .. (s.WeekEnd() and add(daily) or 1)
""")
check("a character taken off the list: the second mark of a boss in a week is refused as before", L.eval("A") == "10100", L.eval("A"))
check("a heroic dungeon switched off: refused on the same day, accepted on the next one", L.eval("D") == "1001", L.eval("D"))
L.execute("""
function sheet(items, off, theirs)
  return {generated=T-60, resetAt=(s.WeekEnd() or T)-7*86400, seen={}, mounts={}, chars={
    {name=me.name, keys={s.Norm(me.name)}, items=items, off=off or {}}, {name="Другой", keys={s.Norm("Другой")}, items=theirs or {}, off={}}}}
end
fresh("program") login(sheet({raid2}, {copy(raid, true)}))
Y = s.GetRemaining().state .. add(raid) .. add(raid2)
fresh("program") login(sheet({copy(raid, true), raid2}))
db.hideKinds = {raid=true} s.rev=s.rev+1
H = #s.GetRemaining().marked .. add(raid) .. add(raid2)
db.hideKinds = nil
""")
check("killed, says the companion's list, and switched off: a mark by hand is refused", L.eval("Y") == "ok01", L.eval("Y"))
check("…the same when its kind is hidden on Left", L.eval("H") == "001", L.eval("H"))
L.execute("""
local m
for _, x in ipairs(s.CATALOG.mounts) do if x.id==raid.id then m=copy(x) m.n=0 end end
fresh("program")
local l = sheet({raid}, {}, {copy(raid)}) l.mounts={m} login(l)
function left() for _, x in ipairs(s.GetAttemptsList(m.id)) do if x.id==m.id then return x.left end end return "-" end
C = left()
s.AddPlan(raid, "row", false) s.rev=s.rev+1 C = C .. left()
s.AddPlan(raid, "row", true) s.rev=s.rev+1 C = C .. left()
s.SetListed("Другой-Мир", false) C = C .. left()
s.SetListed("Другой-Мир", true) C = C .. left()
""")
check("«characters» on Attempts goes by what is farmed now and by the characters shown, not by the companion's old list", L.eval("C") == "21212", L.eval("C"))
L.execute("""
fresh("local") login()
local function m() for _, x in ipairs(MountSheetSyncSheet.mounts) do if x.id==world.id then return x end end end
db.kills = {} add(world) local rec = db.kills[#db.kills]
E = m().n
Advance(5) s.LocalEdit(m(), 20) Advance(5)
s.Journal.Forget(rec) E = E .. "|" .. m().n
fresh("local") login() add(world) rec = db.kills[#db.kills] s.Journal.Forget(rec) E = E .. "|" .. m().n
""")
check("the number corrected after a mark by hand stays when the mark is taken back; without a correction the attempt goes", L.eval("E") == "1|20|0", L.eval("E"))
L.execute("""
local a, b = copy(raid), copy(raid) a.mount, b.mount = "Аа", "Бб" a.id, b.id = 900001, 900002
O = ""
for _, way in ipairs({{a,b},{b,a}}) do
  fresh("program") login(sheet(way, {}, {way[2], way[1]}))
  for _, r in ipairs(s.GetSummary()) do O = O .. r.item.mount end
end
""")
check("two mounts of one boss: the order in the grid does not jump", L.eval("O") == "АаБбАаБб", L.eval("O"))
L.execute("""
fresh("local") login()
function count(id) for _, m in ipairs(s.GetAttemptsList()) do if m.id==id then return m.n end end end
W = ""
for _, k in ipairs({{69,484,"party",24}, {264,581,"party",24}, {264,581,"party",1}, {415,1203,"raid",33}}) do
  local row = pick(function(m) return m.id==k[1] end)
  MOCK.inst = {name="Место", type=k[3], diff=k[4], max=5, id=1}
  Fire("ENCOUNTER_END", row.e and row.e[1] or k[2], row.boss, k[4], 5, 1) for i=1,20 do RunTimers() end
  W = W .. count(k[1]) .. (function() for _, it in ipairs(s.GetRemaining().items) do if it.item.id==k[1] and it.item.boss==row.boss then return it.done and "-" or "=" end end return "?" end)() .. " "
end
""")
check("Timewalking: the game's loot table has the mount, so the kill is an attempt, and its own row on «Left» is not ticked", L.eval("W") == "1= 1= 1= 1= ", L.eval("W"))
env.finish()
