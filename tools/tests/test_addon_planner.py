"""MSS-08. Pure planner and the actual window in the Lua 5.1 mock."""
from itertools import permutations
from math import prod, isclose
from random import Random
from time import perf_counter
from addon_env import start

env = start()
L, ns, check = env.L, env.ns, env.check
L.execute("""
function road(a,b) return a and a.zone == b.zone and 0 or b.dist end
function plan(rows,limit) return MSS_NS.Plan(rows,road,limit) end
""")
def plan(rows, limit=None):
    return env.g.plan(L.table_from([
        dict(index=i, seconds=s, zone=z, dist=d, drops={m:p} if p else {})
        for i,(s,z,d,m,p) in enumerate(rows)], recursive=True), limit)


r = plan([(60,i,10,1,.01) for i in range(5)])
check("one distinct mount, five tries", isclose(r.expected,1-.99**5)
      and isclose(r.expected,r.chance) and round(100*r.chance,2)==4.90)
r = plan([(10,1,1,1,None),(None,2,1,2,.1)])
check("unknowns separate", len(r.unknownTime)==len(r.unknownChance)==1 and r.seconds==0)
for p, winner in [(.091,1),(.089,0)]:
    r = plan([(200,1,90,1,.1),(200,2,10,2,p)],300)
    check("comfort threshold "+str(p), r.order[1].index==winner)
r = plan([(60,z,100,i,.01) for i,z in enumerate([1,2,1,2])])
check("zones together", r.travel==200)
rng = Random(8)
for size in range(2,6):
    rows = [(rng.randint(50,150),i%2,rng.randint(10,110),i%3,rng.random()) for i in range(size)]
    for limit in [150,250,450]:
        best = 0
        for n in range(1,size+1):
            for path in permutations(rows,n):
                cost = sum(s+(d if not i or z!=path[i-1][1] else 0)
                           for i,(s,z,d,m,p) in enumerate(path))
                if cost <= limit:
                    best = max(best,sum(1-prod(1-p for _,_,_,k,p in path if k==m) for m in range(3)))
        r = plan(rows,limit)
        check("exhaustive %d / %d"%(size,limit), r.seconds<=limit and r.expected+1e-10>=.9*best
              and r.expected<=best+1e-10 and [t.index for t in r.order.values()]==
              [t.index for t in plan(rows,limit).order.values()])

# Exercise the window with the same two raid rows as the fixture. The second
# mount has only its mythic save left. Also inject an unavailable raid and rare.
L.execute("""
local ns = MSS_NS
ns.UI.Toggle()
local c = ns.GetAllRemaining()[1]
local a,b = c.r.items[1],c.r.items[2]
a.item.p,b.item.p = .1,.2
b.killed = {N=true,H=true}
ns.ItemInstance = function(it) return it.im==2450 and 67 or 68 end
ns.AccessCheck = function(i) if i==68 then return {open=false} end end
ns.RunAverage = function() return 300,1 end
c.r.items = {a,b,{item={im=123,kind="raid",boss="locked",mount="missing",p=.5}},
  {done=true,item=a.item},{again=123,item={kind="rare",boss="waiting",mount="wait",p=.5}},
  {item={kind="rare",boss="ready",mount="rare",p=.03}}}
C_Map = {}
C_Map.GetBestMapForUnit = function() error("secret") end
function openPlan()
  ns.UI.SelectTab(6)
  for i=1,10 do RunTimers() end
  return ns.UI.state.planView.list
end
""")
before = env.chat()
rows = env.g.openPlan()
check("one shared run, road included, no locked or waiting rows",len(rows)==5 and
      rows[3]["values"].chance=="28%" and rows[3]["values"].min=="~10" and
      rows[5]["values"].mount=="rare" and rows[3].route, len(rows))
check("quiet",env.chat()==before)
L.execute("noP = MSS_NS.GetAllRemaining()[1].r.items[6].item; noP.p = nil")
rows = env.g.openPlan()
check("no time and no chance: listed once", sum(1 for r in rows.values() if r["values"] and r["values"].mount=="rare")==1,
      [r["values"] and r["values"].mount for r in rows.values()])
L.execute("noP.p = .03")
check("refresh uses snapshot",L.eval("(function() local u=MSS_NS.UI local v=u.state.planView u.Refresh() return u.state.planView==v end)()"))
L.execute("""
Enum = {UIMapType={Continent=2}}
C_Map.GetBestMapForUnit = function() return 207 end
C_Map.GetPlayerMapPosition = function()
  return {GetXY=function() return .4738,.5205 end}
end
C_Map.GetMapInfo = function(id) return {mapID=id,mapType=2,name="Zone"} end
""")
rows = env.g.openPlan()
check("starting at entrance", rows[3]["values"].min=="~5,5" and "Zone" in rows[2].text)
L.execute("""
local ns = MSS_NS
local chars = ns.GetAllRemaining()
chars[#chars].r.items = {chars[1].r.items[1]}
function toggleEveryone()
  for _,b in ipairs(FRAMES) do
    if b._text == ns.L.plan_all and b._parent == ns.UI.state.planBar then
      b:MockClick()
      for i=1,10 do RunTimers() end
      return ns.UI.state.planView.list
    end
  end
end
""")
both = env.g.toggleEveryone()
check("alt travel and switch",both and any(t.plan and t["values"].min=="~11" for t in both.values()))
for code in ["deDE","enUS","esES","frFR","ptBR","ruRU"]:
    ns.SetLanguage(code)
    env.g.openPlan()
    width = 28+sum(t.GetWidth(t) for t in ns.UI.private.tabs.values())
    check(code+" tabs fit",width<=838,width)

local = start(with_sheet=False)
local.ns.UI.Toggle()
local.ns.UI.SelectTab(6)
for _ in range(50):
    local.g.RunTimers()
check("standalone",len(local.ns.UI.state.planView.list)>1)
local.L.execute("""
local ns = MSS_NS
for _,k in ipairs(ns.HIDE_KINDS) do ns.ToggleHidden(k) end
ns.UI.SelectTab(6)
for i=1,20 do RunTimers() end
""")
check("all kinds hidden",len(local.ns.UI.state.planView.list)==1)

L.execute("""
local t={}
for c=1,20 do for i=1,250 do
  t[#t+1]={char=c,zone=c,dist=100,seconds=300,drops={[i]=.01}}
end end
local n=0
job=coroutine.wrap(function()
  return MSS_NS.Plan(t,road,nil,function()
    n=n+1
    if n%60==0 then coroutine.yield() end
  end)
end)
""")
times=[]
while True:
    start_time=perf_counter()
    result=env.g.job()
    times.append((perf_counter()-start_time)*1000)
    if result:
        break
print("250 x 20: %d slices, %.2f ms total, longest %.2f ms"%(len(times),sum(times),max(times)))
check("bounded slices and full unlimited route",1<len(times)<110 and len(result.order)==5000
      and max(times)<10 and isclose(result.expected,250*(1-.99**20)))
env.finish()
