"""History accounting and retention on the real Lua 5.1 modules."""
from time import perf_counter
from addon_env import start

env = start()
L, ns = env.L, env.ns
L.globals().N = ns
L.execute("""
db=MountSheetSyncDB
H=N.History
assert(N.FormatChance(1,.99^500)=="0,7%")
local before=H.Summary().kills
Fire("BOSS_KILL",123,"Test")
Fire("ENCOUNTER_END",123,"Test",6,25,1)
assert(H.Summary().kills==before+1)
N.AddManual("Test")
assert(H.Summary().kills==before+2)
local r={id="edit",boss="A",char="B",kind="attempts",time=time(),n=800}
assert(N.Journal.Add(r) and not N.Journal.Add(r))
db.kills={}
H.Init(db)
assert(H.Summary().kills==before+2)
db.runs={["1"]={{start=time(),secs=9000,long=true,char="A"}}}
local run=db.runs["1"][1]
H.Run(db,run,1)
assert(H.Summary().runs==0)
N.SetRunCounted(1,1,true)
N.SetRunCounted(1,1,true)
assert(H.Summary().secs==9000 and H.Summary().runs==1)
N.DeleteRun(1,1)
assert(H.Summary().secs==0 and H.Summary().runs==0)
db.drops={}
for i=1,2 do
  H.Drop(db,425,time(),"a","A")
  db.drops["425"]={time=time(),owner="a",char="A",n=500}
end
assert(H.Summary().drops==1 and H.Summary().fast.n==500)
db.history=nil
for i=1,2000 do db.kills[i]={kind="raid",char="A",charKey="a",time=time()-i} end
""")
start_time = perf_counter()
L.execute("""
H.Init(db)
local s=H.Summary()
assert(s.kills==2000 and s==H.Summary() and s.current==1)
""")
print("2000 records incl. migration and summary: %.2f ms" % ((perf_counter()-start_time)*1000))
L.execute("""
local w=N.WeekEnd()
N.WeekEnd=function() return w+604800*54 end
H.Init(db)
assert(not next(db.history.weeks) and H.Summary().kills==2000)
""")
print("History checks passed")
