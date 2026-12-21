"""Exercise the same Lua files and window as a live login."""
from addon_env import start
from window_helpers import Window

env = start(with_sheet=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
function find(rows, id)
  for _, row in ipairs(rows) do if (row.item or row).id == id then return row end end
end
data = MountSheetSyncSheet
me = s.GetPlayer()
""")
check("auto without companion", ns.standalone and ns.GetRemaining().state == "ok")
check("all character sheets", len(ns.GetAllRemaining()) == 2 and len(g.data.mounts) > 100)
check("rewards", len(ns.GetAchievementRows()) > 60)
w = Window(env)
check("window", w.win._shown and len(w.shown_rows()) > 0)
L.execute("""
item = find(data.mounts, 473)
s.Journal.Add({id="kill", kind="world", char=me.name, charKey=me.key, time=time(),
  weekEnd=s.WeekEnd(), boss=item.boss, difficultyID=0})
""")
check("weekly kill", L.eval("find(s.GetRemaining().items, 473).done"))
check("attempt folded once", L.eval("data.seen.kill and db.standalone.attempts[473] == 1"))
check("program still needs record", ns.JournalState()[1] == 1)
L.execute("s.BuildStandalone(); db.kills[1].time=time()-50*86400; s.Journal.Attach(db); assert(#db.kills==1); s.programSheet={seen={kill=true}}; s.Journal.Attach(db); s.BuildStandalone()")
check("after pruning", L.eval("not MountSheetSyncSheet.seen.kill and db.standalone.attempts[473] == 1"))
L.execute("""
for _, m in ipairs(s.CATALOG.mounts) do if m.stats then stat=m break end end
c = db.chars[me.name .. "-" .. me.realm]
c.stats = {[stat.stats[1]]=17}
s.BuildStandalone()
c.stats[stat.stats[1]]=23
s.BuildStandalone()
""")
check("statistics once", L.eval("db.standalone.attempts[stat.id] == 17"))
L.execute("""
r = find(s.GetRemaining().items,168).item
s.AddPlan(r, "row", false)
db.notFarmed = {}
s.BuildStandalone()
""")
check("persistent off", L.eval("find(s.GetRemaining().off,168) ~= nil"))
L.execute("""
db.collection = {ids={286,473}}
c.faction="Alliance"
table.insert(s.CATALOG.items,{id=99999,kind="raid",faction="Horde",mount="Test",boss="Test"})
s.BuildStandalone()
""")
check("faction and twin", L.eval("not find(s.GetRemaining().items,99999) and not find(s.GetRemaining().items,287)"))
check("collection and drops", L.eval("not find(MountSheetSyncSheet.mounts,473) and find(MountSheetSyncSheet.had,473) ~= nil"))
L.execute("""
db.drops = {["473"]={time=123, char=me.name, n=5}}
s.SetAttempts(item, 21)
assert(find(s.GetDrops(),473).time==123)
for _, m in ipairs(MountSheetSyncSheet.mounts) do
  if m.id==247 and m.kind=="raid" then s.SetAttempts(m,11) end
end
s.BuildStandalone()
assert(db.standalone.attempts[247]==11 and db.standalone.attempts["247/dungeon"]==0)
item.n=7
MountSheetSyncSheet={generated=time(), chars={}, mounts={item}, seen={}, known=data.known}
s.StartMode()
""")
check("comparison", L.eval("not s.standalone and s.differences[1].ours==21 and s.differences[1].theirs==7"))
L.execute("s.ResolveCount(true)")
check("absolute edit sent", L.eval("db.kills[#db.kills].n==21 and next(db.attemptEdits)~=nil"))
L.execute('db.mode="local"; s.StartMode()')
check("pending edit retained", L.eval("db.standalone.attempts[473]==21"))
L.execute("""
db.mode="auto"
MountSheetSyncSheet={generated=time(), chars={}, mounts={item}, seen={}}
db.attemptEdits=nil
s.StartMode()
s.ResolveCount(false)
db.mode="local"
s.StartMode()
""")
check("choose companion value", L.eval("db.standalone.attempts[473]==7"))
check("unknown alt marked", L.eval("s.GetAllRemaining()[2].name:find('(?)',1,true) ~= nil"))
L.execute("""
s.AddPlan(r,"row",false)
Advance(61*86400)
s.Journal.Attach(db)
db.mode="program"
MountSheetSyncSheet={generated=time(), chars={{name=me.name,keys={s.Norm(me.name)},items={r}}},
  mounts={},seen={}}
s.StartMode()
""")
check("expired plan reissued", L.eval("db.kills[1] and db.kills[1].kind=='plan' and db.kills[1].time==time()"))
env.finish()
