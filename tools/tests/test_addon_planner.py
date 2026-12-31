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
r = plan([(600,1,100,1,.2),(180,2,300,2,.01)],1800)
check("a cheap extra try is not dropped for less travel", len(r.order)==2 and r.tries==2)
r = plan([(60,z,100,i,.01) for i,z in enumerate([1,2,1,2])])
check("zones together", r.travel==200)
L.execute("function alts(a,b) return a and a.char==b.char and 360 or 330 end")
t = env.g.MSS_NS.Plan(L.table_from([dict(index=i,char=c,seconds=300,drops={i:.01}) for i,c in enumerate([1,1,1,2,2,2,3,3])], recursive=True), env.g.alts)
seq = [x.char for x in t.order.values()]
check("no going back to a character already played", len(seq)==8 and sum(a!=b for a,b in zip(seq,seq[1:]))==2, seq)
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
-- Stonecore and Mechagon: a story opens the way to both, and the characters have been only in the first
ns.ItemInstance = function(it) return it.im==2450 and 67 or 1178 end
for _,saved in pairs(ns.GetDB().chars) do saved.been = {[67]=true} end
ns.RunAverage = function(i) if i~=1178 or MEASURED then return 300,1 end end
c.r.items = {a,b,{item={im=123,kind="raid",boss="locked",mount="missing",p=.5}},
  {done=true,item=a.item},{againAt=time()+123,item={kind="rare",boss="waiting",mount="wait",p=.5}},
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
stop = rows[2]["values"]
check("one shared run with the road in one row: place, bosses, time, chance; then what was left out", len(rows)==3 and stop.num=="1"
      and stop.chance=="28%" and stop.min=="~10" and rows[2].route and "2" in rows[1].text and "28%" in rows[1].text, [r.text for r in rows.values()])
check("bosses with an unknown time are not rows, only counted once", "1" in rows[3].text and not any(r["values"] and r["values"].mount=="rare" for r in rows.values()), rows[3].text)
check("a closed raid without an estimate is counted with the current ones, not lost", rows[3].text.count("1")==2 and "Рейды - 1" in rows[3].text, rows[3].text)
# a place behind a story where the character has not been: named, clickable (what opens the way), never a stop
L.execute("""
local ns=MSS_NS
GUESSED=ns.RunGuess
ns.GetDB().plan={min=30,out=true}   -- "Not in the plan" is open
ns.RunGuess=function(it) return it.im==123 and 600 or GUESSED(it) end
ns.UI.StartPlan() for i=1,10 do RunTimers() end
shutRows=ns.UI.state.planView.list
ns.RunGuess=GUESSED
ns.UI.StartPlan() for i=1,10 do RunTimers() end
""")
L.execute("""
MEASURED=true
MSS_NS.UI.StartPlan() for i=1,10 do RunTimers() end
ownRows=MSS_NS.UI.state.planView.list
MEASURED=nil
MSS_NS.GetDB().plan.out=nil
MSS_NS.UI.StartPlan() for i=1,10 do RunTimers() end
""")
check("...with own runs instead of an estimate: named too", len([r for r in env.g.ownRows.values() if r.closed])==1)
shut = [r for r in env.g.shutRows.values() if r.closed]
check("a place it has never been to: a grey row with directions, no time, not among the tries", len(shut)==1 and shut[0].route
      and "locked" in shut[0]["values"].boss and "50%" in shut[0]["values"].chance and "2" in env.g.shutRows[1].text and "28%" in env.g.shutRows[1].text
      and "Текущие" not in env.g.shutRows[len(env.g.shutRows)].text, [r.text for r in env.g.shutRows.values()])
tip = list(rows[2].tip.values())
check("the tooltip: run and road apart, from own runs", any("5,0" in str(t) for t in tip) and str(tip[-1]).endswith(": 1."), tip)
check("quiet",env.chat()==before)
L.execute("""
local items = MSS_NS.GetAllRemaining()[1].r.items
alone = items[1].item
items[2].killed = {M=true}
split = openPlan()
items[2].killed = {N=true,H=true}
MSS_NS.GetDB().plan = {min=30}
openPlan()
""")
names = [str(r["values"].mount) for r in env.g.split.values() if r.plan]
mine = str(ns.Shown(env.g.alone, "mount"))
check("the other boss of the raid is dead on mythic: this one is still in the plan", any(mine in n for n in names), (mine, names))
L.execute("""
local view = MSS_NS.UI.state.planView
Advance(MOCK.untilReset + 60)
MOCK.untilReset = 604800 - 60
MSS_NS.UI.Refresh()
for i=1,10 do RunTimers() end
afterReset = MSS_NS.UI.state.planView ~= view
""")
check("the weekly reset makes the plan again", env.g.afterReset)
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
check("starting at entrance", rows[2]["values"].min=="~5,5", rows[2]["values"].min)
L.execute("""
local ns = MSS_NS
local real, guess = ns.RunAverage, ns.RunGuess
ns.RunAverage = function() end
ns.RunGuess = function(it) return it.p == .1 and 600 or it.p == .2 and 1200 or nil end
guessed = openPlan()
ns.RunGuess = function() return 5400 end
tooLong = openPlan()
ns.RunAverage, ns.RunGuess = real, guess
""")
g = [r for r in env.g.guessed.values() if r.plan and not r.out][0]
check("no own runs: the estimate of the farthest boss, and the tooltip says so", g["values"].min=="|cff8c8c8c~21|r" and "оценка" in str(list(g.tip.values())[-1]),
      (g["values"].min, list(g.tip.values())))
check("nothing fits: the shortest target and its time", "30" in env.g.tooLong[1].text and "91" in env.g.tooLong[1].text, env.g.tooLong[1].text)
rows = env.g.openPlan()
L.execute("""
local ns = MSS_NS
local v = ns.UI.state.planView
table.insert(ns.GetDB().kills, {id="new",time=time(),boss="?",kind="raid"})
ns.UI.Refresh()
for i=1,10 do RunTimers() end
remade = ns.UI.state.planView ~= v
table.remove(ns.GetDB().kills)
""")
check("a kill makes the plan again", env.g.remade)
L.execute("""
local ns = MSS_NS
local chars = ns.GetAllRemaining()
local first   -- something the plan has a time and a chance for
for _,row in ipairs(ns.UI.state.planView.list) do first = first or row.stop and not row.out and row.stop.item end
for _,e in ipairs(chars[1].r.items) do if e.item == first then chars[#chars].r.items = {e} end end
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
heads = [(t.text, t["values"].min) for t in both.values() if t.head and not t.fold] if both else []
check("characters are headings with the switch time in its column; the row keeps only its run and road", len(heads) == 2 and not heads[0][1] and "5,5" in heads[1][1]
      and all(t["values"].min in ("~5,5","~5,0") for t in both.values() if t.plan), (heads, [t["values"].min for t in both.values() if t.plan]))
L.execute("""
-- the character played now stands far from everything, the alts are said to be nearer: it still goes first - coming back costs one more login
function evening(limit, pins)
  local list = {}
  for c = 1, 3 do for i = 1, 3 do
    list[#list + 1] = { char = c, current = c == 3, seconds = 300, drops = { [c * 10 + i] = .05 - i * .001 + (c == 3 and 0 or .01) }, pin = pins and true or nil }
  end end
  local function road(a, b)
    if a and a.char ~= b.char or not a and not b.current then return 90 + (b.current and 360 or 240) end
    return a and 60 or 360
  end
  local order, back, mine = MSS_NS.Plan(list, road, limit).order, false, 0
  for i, t in ipairs(order) do
    back = back or i > 1 and t.current and not order[i - 1].current
    mine = mine + (t.current and 1 or 0)
  end
  return #order > 0 and not back, #order .. ", mine " .. mine
end
""")
plans = [L.eval("(function(l, p) local ok, n = evening(l, p) return tostring(ok) .. n end)")(*x) for x in ((None, False), (7200, False), (3900, False), (3000, False), (None, True), (7200, True))]
check("the evening begins with the character played now and does not come back to it", all(p.startswith("true") for p in plans) and sum("mine 0" not in p for p in plans) >= 4, plans)
check("the choice is remembered", ns.GetDB().plan.all is True and ns.GetDB().plan.min==30)
for code in ["deDE","enUS","esES","frFR","ptBR","ruRU"]:
    ns.SetLanguage(code)
    env.g.openPlan()
    width = 28+sum(t.GetWidth(t) for t in ns.UI.private.tabs.values())
    check(code+" tabs fit",width<=838,width)

# The evening's clock: the plan fits into what is left and does not start the time anew.
L.execute("""
S,ns=MSS_NS.UI.state,MSS_NS
function spin() for i=1,10 do RunTimers() end end
function budget()   -- what the planner is given (then it is asked once more: what 10 minutes more would give)
  local real,got=ns.Plan
  ns.Plan=function(a,b,limit,t) got=got or limit return real(a,b,limit,t) end
  ns.UI.StartPlan() spin()
  ns.Plan=real
  return got
end
function press(b) b:GetScript("OnClick")(b) spin() end
openPlan()
""")
check("without the clock: the whole 30 minutes, nothing is counted", L.eval("budget()")==1800 and L.eval("ns.GetDB().plan.finish") is None
      and L.eval("S.planGo:GetText()")=="Начать" and L.eval("S.planUntil:GetText()")=="")
L.execute("press(S.planGo) Advance(1200)")
check("started: twenty minutes later ten are left", L.eval("budget()")==600 and L.eval("S.planGo:GetText()")=="Остановить", L.eval("budget()"))
check("...the end is on the screen", L.eval("S.planUntil:GetText()")==L.eval('"До "..date("%H:%M",ns.GetDB().plan.finish)'))
L.execute("press(S.planChips[7]) press(S.planChips[6])")
check("another choice of characters does not renew the time", L.eval("budget()")==600)
L.execute("press(S.planChips[3])")
check("another time while it runs counts from now", L.eval("budget()")==3600)
L.execute("Advance(3601) old=S.planView S.frame:GetScript('OnUpdate')(S.frame,31) spin()")
check("the open window notices the end by itself", L.eval("S.planView~=old"))
L.execute("calls=budget()")
check("time is up: said so, nothing is planned, only 10 minutes more are offered", L.eval("calls") is None and L.eval("#S.planView.list")==2
      and "Время вышло" in L.eval("S.planView.list[1].text") and L.eval("S.planView.list[2].more")==10)
L.execute("Advance(1800)")
check("half an hour later the evening is forgotten", L.eval("budget()")==3600 and L.eval("ns.GetDB().plan.finish") is None)
L.execute("ns.UI.PlanGo() first=ns.GetDB().plan.finish Advance(60) ns.UI.PlanGo()")
check("directions from a row start it once", L.eval("first") is not None and L.eval("ns.GetDB().plan.finish==first"))
L.execute("press(S.planGo)")
check("stopped", L.eval("ns.GetDB().plan.finish") is None and L.eval("budget()")==3600)
L.execute("press(S.planChips[5]) ns.UI.PlanGo()")
check("no limit: no clock, no button", L.eval("ns.GetDB().plan.finish") is None and not L.eval("S.planGo:IsShown()"))
L.execute("press(S.planChips[2])")

local = start(with_sheet=False)
local.ns.UI.Toggle()
local.ns.UI.SelectTab(6)
for _ in range(50):
    local.g.RunTimers()
check("standalone: a fresh player without a single run gets a plan",sum(1 for r in local.ns.UI.state.planView.list.values() if r.plan)>1,
      [r.text for r in local.ns.UI.state.planView.list.values()][:3])
local.L.execute("""
local ns = MSS_NS
for _,k in ipairs(ns.HIDE_KINDS) do ns.ToggleHidden(k) end
ns.UI.SelectTab(6)
for i=1,20 do RunTimers() end
""")
check("all kinds hidden",not any(r.plan for r in local.ns.UI.state.planView.list.values()))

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
