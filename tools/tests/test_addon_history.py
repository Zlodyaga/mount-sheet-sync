"""History accounting and retention on the real Lua 5.1 modules."""
from time import perf_counter
from addon_env import start

env = start()
L, ns = env.L, env.ns
L.globals().N = ns
L.execute("""
db=MountSheetSyncDB
H=N.History
local function tip(n,p)
  local rows={{n=n,p=p,id=425,left=1,boss="A",name="B",kind="raid"}}
  return table.concat(N.UI.private.AttemptsView(rows,1).list[1].tip," ")
end
assert(tip(500,.01):find("0,7%% %(оценка по модели%)"))
assert(not tip(0,.01):find("модели"))
assert(tip(10000,.01):find("<0,1%%"))
assert(tip(1,.000001):find(">99,99%%"))
local before=H.Summary().kills
Fire("BOSS_KILL",123,"Test")
Fire("ENCOUNTER_END",123,"Test",6,25,1)
assert(H.Summary().kills==before+1)
N.AddManual("Test")
assert(H.Summary().kills==before+2)
local r={id="edit",boss="A",char="B",kind="attempts",time=time(),n=800}
assert(N.Journal.Add(r) and not N.Journal.Add(r))
N.ClearLog()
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
db.history=nil
H.Init(db)
H.Drop(db,1,db.history.start-10,"a","A")
assert(H.Summary().drops==1 and not H.Summary().avg)
H.Run(db,{start=time(),secs=1200,char="A",kills=1},1)
assert(H.Summary().runs==1 and not H.Summary().avg)
H.Drop(db,2,time(),"a","A")
assert(H.Summary().avg==1200)
db.history=nil
H.Init(db)
for i=1,2 do
  H.Drop(db,425,time(),"a","A")
  db.drops["425"]={time=time(),owner="a",char="A",n=500}
end
assert(H.Summary().drops==1 and H.Summary().fast.n==500)
local get=N.GetDrops
N.GetDrops=function() return {{id=1,time=0,name="Imported"}} end
H.Init(db)
assert(H.Summary().unknown==1 and H.Summary().recent==1)
N.GetDrops=get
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
assert(not H.Last(true))
N.WeekEnd=function() return w+604800*3 end
assert(H.Last(true)==w)
db.weeklyReport=false
assert(not H.Last(true) and H.Last(false)==w)
db.weeklyReport=nil
assert(H.Summary(w).kills==2000 and H.Summary(w).drops==1)
N.ToggleWindow()
local f=N.UI.state.weekly
assert(f and f:IsShown() and db.history.shown==w)
f.copy:MockClick()
assert(f.text:find("**",1,true) and not f.text:find("A",1,true))
f.names:MockClick()
assert(f.text:find("A",1,true))
f:Hide()
N.ToggleWindow()
N.ToggleWindow()
assert(not f:IsShown())
N.UI.Weekly(false)
assert(f:IsShown())
f:Hide()
H.Init(db)
assert(not H.Last(true) and H.Last(false)==w)
local L=N.UI.private.L
assert(H.Mounts(1,L)=="1 маунт" and H.Mounts(22,L)=="22 маунта")
assert(H.Mounts(11,L)=="11 маунтов" and H.Mounts(5,L)=="5 маунтов")
N.WeekEnd=function() return w+604800*54 end
H.Init(db)
assert(not next(db.history.weeks) and H.Summary().kills==2000)
assert(not H.Last(false) and H.Summary().drops==1)
""")
# a drop from before the owner was kept: one row per character, also in a history that already has two
twins = start()
twins.L.execute("""
local N=MSS_NS
local db,H=MountSheetSyncDB,N.History
db.chars={["A-R"]={name="A",guid="Player-1-A",classFile="MAGE"},["B-R"]={name="B",guid="Player-1-B"},["B-Q"]={name="B"}}
db.kills,db.runs={{kind="raid",time=time(),char="A"}},{}
db.drops={["397"]={time=time(),char="A",n=10},["781"]={time=time(),char="B",n=3}}
local function rows()
  local o={}
  for _,r in ipairs(H.Summary().chars) do o[#o+1]=r.name..":"..tostring(r.class)..":"..r.kills..":"..r.drops end
  return table.concat(o," ")
end
db.history=nil
H.Init(db)
assert(rows()=="A:MAGE:1:1 B:nil:0:1",rows())
assert(db.drops["397"].owner=="Player-1-A" and not db.drops["781"].owner)
-- the way 3.2.0 alphas had counted it
local w=next(db.history.weeks)
local own=db.history.weeks[w]["Player-1-A"]
own.drops=0
db.history.weeks[w].A={name="A",kills=0,secs=0,runs=0,drops=1}
db.history.total.A={name="A",kills=2,secs=0,runs=0,drops=0}
db.drops["397"].owner=nil
db.history.owned=nil
H.Init(db)
assert(rows()=="A:MAGE:3:1 B:nil:0:1",rows())
assert(not db.history.total.A and not db.history.weeks[w].A and db.drops["397"].owner=="Player-1-A")
H.Init(db)
assert(rows()=="A:MAGE:3:1 B:nil:0:1","a second login adds nothing")
-- only once: a namesake left alone later does not get the old rows
db.chars["B-Q"]=nil
H.Init(db)
assert(rows()=="A:MAGE:3:1 B:nil:0:1",rows())
-- the same mount again: taken back from the same row
H.Drop(db,397,time(),"Player-1-A","A")
assert(rows()=="A:MAGE:3:1 B:nil:0:1",rows())
""")
print("History checks passed")
