"""«План» 3.3.0: pinned stops, "Skip today", "Add 10 min" and the block "Not in the plan" with the reasons.

    python3 test_addon_plan_marks.py
"""
from itertools import permutations
from math import isclose
from random import Random
from addon_env import start

env = start()
L, ns, check = env.L, env.ns, env.check
L.execute("""
function road(a,b) return a and a.zone == b.zone and a.char == b.char and 0 or b.dist end
function plan(rows,limit) return MSS_NS.Plan(rows,road,limit) end
""")


def plan(rows, limit=None, chars=1):
    return env.g.plan(L.table_from([
        dict(index=i, char=i % chars, seconds=s, zone=z, dist=d, pin=pin or None, drops={m: p} if p else {})
        for i, (s, z, d, m, p, pin) in enumerate(rows)], recursive=True), limit)


# --- the calculation: a pin is a condition ---------------------------------------------------------------------------
r = plan([(600, 1, 60, 1, .2, False), (600, 2, 60, 2, .01, True)], 700)
check("the pinned stop wins over a twenty times better one", [t.index for t in r.order.values()] == [1] and r.over is None)
r = plan([(600, 1, 60, 1, .2, False), (600, 2, 60, 2, .01, True)], 1400)
check("time for both: both", len(r.order) == 2)
r = plan([(600, 1, 60, 1, .2, True), (600, 2, 60, 2, .01, True), (60, 3, 1, 3, .5, False)], 700)
check("the pinned ones do not fit: only they are planned, and the shortage is known",
      sorted(t.index for t in r.order.values()) == [0, 1] and isclose(r.over, 620), (r.over, len(r.order)))
rng = Random(5)
wrong = []
for case in range(120):
    size, chars = rng.randint(2, 5), rng.choice([1, 2])
    rows = [(rng.randint(50, 150), rng.randint(0, 2), rng.randint(10, 110), i, rng.random(), rng.random() < .35) for i in range(size)]
    limit = rng.choice([200, 320, 450])
    must = {i for i, x in enumerate(rows) if x[5]}

    def cost(path):
        total, last = 0, None
        for i in path:
            same = last is not None and rows[last][1] == rows[i][1] and last % chars == i % chars
            total += rows[i][0] + (0 if same else rows[i][2])
            last = i
        return total

    def once(path):   # each character is played once
        seen, last = set(), None
        for i in path:
            if i % chars != last:
                if i % chars in seen:
                    return False
                seen.add(i % chars)
            last = i % chars
        return True

    fits = [p for n in range(len(must), size + 1) for p in permutations(range(size), n) if must <= set(p) and once(p) and cost(p) <= limit]
    got = plan(rows, limit, chars)
    order = [t.index for t in got.order.values()]
    if not must <= set(order):
        wrong.append(("lost", rows, limit, order))
    elif must and not fits:
        least = min(cost(p) for p in permutations(must) if once(p))
        if got.over is None or not isclose(got.over, least - limit):
            wrong.append(("over", rows, limit, got.over, least - limit))
    elif fits:
        best = max(sum(rows[i][4] for i in p) for p in fits)
        if got.over is not None or got.seconds > limit or got.expected + 1e-9 < .9 * best or got.expected > best + 1e-9:
            wrong.append(("worse", rows, limit, order, got.expected, best))
check("120 random plans: no pinned stop is lost, the rest is as good as an exhaustive search finds", not wrong, wrong[:1])
rows = [(60, i % 7, 40, i, .01 * (i % 9 + 1), i in (3, 11, 19, 27, 35, 43, 51, 59)) for i in range(60)]
r = plan(rows, 1500, 4)
check("many stops, eight pins, four characters: all the pins are in, within the time",
      {3, 11, 19, 27, 35, 43, 51, 59} <= {t.index for t in r.order.values()} and r.seconds <= 1500 and len(r.order) > 8, (len(r.order), r.seconds))

# --- the window -------------------------------------------------------------------------------------------------------
L.execute("""
S,ns = MSS_NS.UI.state,MSS_NS
DAILY = 3600
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAILY - (MOCK.now-T0) % 86400 end
T0 = MOCK.now
Enum = {UIMapType={Continent=2}}
C_Map = {GetBestMapForUnit=function() end, GetMapInfo=function(id) return {mapID=id,mapType=3,name="Zone"} end, GetMapChildrenInfo=function() return {} end}
ns.UI.Toggle()
local all = ns.GetAllRemaining()
ns.ItemInstance = function(m) return m.im end
local pool, places = {}, {}   -- one mount of a raid each, with a chance of 1 % and more
for _,m in ipairs(ns.CATALOG.items) do
  if (m.kind=="raid" or m.kind=="dungeon") and m.id and not m.sep and m.src~="reward" and m.im
     and ns.RunGuess(m) and ns.DungeonCycle(m)==nil and not places[m.im] then
    places[m.im] = true
    pool[#pool+1] = m
    m.p = .01+#pool*.001
  end
end
assert(#pool >= 15, #pool)
POOL = pool
ME, OTHER = all[1], nil
for _,c in ipairs(all) do if not c.current and c.who.key ~= "?" then OTHER = OTHER or c end end
for _,c in ipairs(all) do c.r.items = {} end
for i=1,12 do ME.r.items[i] = {item=pool[i],partsLeft=1} end
for i=13,15 do OTHER.r.items[i-12] = {item=pool[i],partsLeft=1} end
real = ns.GetAllRemaining
ns.GetAllRemaining = function() return all end
function spin() for i=1,30 do RunTimers() end end
function open() ns.UI.SelectTab(6) spin() return S.planView.list end
function list() return S.planView.list end
function stops() local n={} for _,e in ipairs(S.planView.list) do if e.plan and not e.out then n[#n+1]=e end end return n end
function outs() local n={} for _,e in ipairs(S.planView.list) do if e.out then n[#n+1]=e end end return n end
function find(what) for _,e in ipairs(S.planView.list) do if e[what] then return e end end end
function menu(elem)   -- a right click
  local b
  S.listBox:ForEachFrame(function(f) if f.elem==elem then b=f end end)
  MENUS = {}
  b:GetScript("OnClick")(b,"RightButton")
  return MENUS[1]
end
function click(elem)
  local b
  if elem.more then b = S.planBand.more end   -- it stands above the column names
  S.listBox:ForEachFrame(function(f) if f.elem==elem then b=f end end)
  b:GetScript("OnClick")(b,"LeftButton")
  spin()
end
function choose(elem,text)
  for _,it in ipairs(menu(elem).items) do if it.text==text then it.cb() spin() return true end end
end
function press(b) b:GetScript("OnClick")(b) spin() end
""")
ev = L.eval
rows = env.g.open()
n = ev("#stops()")
check("the plan of 30 minutes and what was left out, folded", n >= 2 and ev("#outs()") == 0 and ev("find('fold').text").count("Вне плана: %d" % (12 - n)) == 1,
      [x.text for x in rows.values()])
check("the offer: more minutes, where to, the chance before and after", ev("find('more')") is not None and "Добавить" in ev("find('more').text")
      and " > " in ev("find('more').text") and ev("S.planView.list[2]==find('more')"), ev("find('more') and find('more').text"))
L.execute("old=S.planView press(S.planChips[2]) click(find('fold'))")
check("a click opens the block: all the others with the reason", ev("#outs()") == 12 - n and any("Не хватило времени: %d" % (12 - n) in str(x.text) for x in env.g.list().values())
      and ev("ns.GetDB().plan.out") is True and ev("ns.GetDB().plan.min") == 30)
L.execute("ns.GetDB().plan.finish=nil")
way = ev("outs()[1]")
L.execute("ROUTED=nil MSS_SHOWN=outs()[1] click(MSS_SHOWN)")
check("directions to a stop that is not in the plan do not start the clock", ev("ns.GetDB().plan.finish") is None and way.route)

# pin the least worthy one
L.execute("last=outs()[#outs()] key=last.stop.key place=last.values.place")
items = [(str(x.kind), str(x.text)) for x in ev("menu(last)")["items"].values()]
check("the menu: pin or skip", items[1:] == [("button", "Закрепить в плане"), ("button", "Пропустить сегодня")], items)
L.execute("choose(last,ns.L.plan_pin)")
check("pinned: it is in the plan now, with the mark", ev("(function() for _,e in ipairs(stops()) do if e.stop.key==key then return e.stop.pin and e.values.num:find('Pin') and true end end end)()"),
      [x["values"].num for x in ev("stops()").values()])
check("...the tooltip says so, and what the right click does, without Alt", ev("""(function() for _,e in ipairs(stops()) do if e.stop.key==key then
  return table.concat(e.tip,"|"):find(ns.L.tip_plan_pinned,1,true) ~= nil end end end)()"""))
check("...the total still fits into the time", ev("tonumber(S.planView.list[1].text:match('~(%d+)')) <= 30"), ev("S.planView.list[1].text"))
L.execute("""
press(S.planChips[1])
fifteen=#stops()
kept=false
for _,e in ipairs(stops()) do kept = kept or e.stop.key==key end
press(S.planChips[2])
""")
check("a choice of another time keeps the marks", ev("kept") and ev("ns.GetDB().plan.pin[key]") is True and ev("ns.GetDB().plan.out") is True)
L.execute("""
for _,e in ipairs(outs()) do if e.stop then ns.GetDB().plan.pin[e.stop.key]=true end end
ns.UI.StartPlan() spin()
""")
text = ev("S.planView.list[1].text")
check("the pinned ones do not fit: how long they take, how much is missing, a click adds it", "Закреплённые заходы займут" in text and ev("S.planView.list[2].more") >= 5
      and ev("S.planView.list[2].more") % 5 == 0, text)
more = ev("S.planView.list[2].more")
L.execute("click(S.planView.list[2])")
check("...and then they fit", ev("ns.GetDB().plan.min") == 30 + more and "Закреплённые" not in ev("S.planView.list[1].text"), (more, ev("S.planView.list[1].text")))
label = ev("S.planChips[2]:GetText()"), ev("S.planChips[3]:GetText()"), ev("S.planChips[4]:GetText()")
base = max(v for v in (15, 30, 60, 120) if v <= 30 + more)
check("the button shows the added time", "%d+%d мин" % (base, 30 + more - base) in label or 30 + more == base, label)
L.execute("press(S.planChips[2])")
check("a click on 30 returns to 30", ev("ns.GetDB().plan.min") == 30 and ev("S.planChips[2]:GetText()") == "30 мин")

# skip
L.execute("""
ns.GetDB().plan = {min=30}
ns.UI.StartPlan() spin()
first=stops()[1] fkey=first.stop.key
before=#ns.GetAllRemaining()[1].r.items
choose(first,ns.L.plan_skip)
""")
check("skipped: out of the route, the block opens by itself and shows it first", ev("""(function() for _,e in ipairs(stops()) do if e.stop.key==fkey then return false end end
  return outs()[1].stop.key==fkey end)()""") and "Пропущено сегодня: 1" in ev("""(function() for i,e in ipairs(S.planView.list) do if e.fold then return S.planView.list[i+1].text end end end)()"""))
check("...only in the plan: nothing is marked «not farming»", ev("#ns.GetAllRemaining()[1].r.items==before") and not any(
      dict(k.items()).get("kind") == "plan" for k in ns.GetDB().kills.values()))
items = [str(x.text) for x in ev("menu(outs()[1])")["items"].values()]
check("the way back is in its menu", items[1:] == ["Закрепить и вернуть на сегодня", "Вернуть в план"], items)
L.execute("choose(outs()[1],ns.L.plan_unskip)")
check("back in the plan", ev("next(ns.GetDB().plan.skip)") is None and ev("""(function() for _,e in ipairs(stops()) do if e.stop.key==fkey then return true end end end)()"""))
L.execute("""
choose(stops()[1],ns.L.plan_skip)
view=S.planView
Advance(1800) ns.UI.Refresh() spin()
same = S.planView==view
Advance(1801) S.frame:GetScript('OnUpdate')(S.frame,31) spin()
""")
check("half an hour later it is still skipped, after the daily reset it is back by itself", ev("same") and ev("S.planView~=view") and ev("next(ns.GetDB().plan.skip)") is None
      and ev("#outs()>0") and not any("Пропущено" in str(x.text) for x in env.g.list().values()))
L.execute("view=S.planView for i=1,5 do Advance(7) DAILY=DAILY+(i%2==0 and 31 or -31) ns.UI.Refresh() spin() end")
check("a trembling clock of the server does not make the plan again", ev("S.planView==view"))

# a pinned stop that is done, one of another character, a repeatable one
L.execute("""
ns.GetDB().plan = {min=30,out=true}
ns.UI.StartPlan() spin()
choose(stops()[1],ns.L.plan_pin)
pinned=stops()[1].stop.key
for _,e in ipairs(stops()) do if e.stop.pin then pinned=e.stop.key end end
for _,entry in ipairs(ME.r.items) do if pinned:find("|"..tostring(ns.ItemInstance(entry.item)).."|",1,true) then entry.done=true DONE=entry end end
ns.GetDB().plan.pin[OTHER.who.key.."|raid|1|"]=true
ns.UI.StartPlan() spin()
idle=nil
for _,e in ipairs(outs()) do if e.stop and e.stop.idle then idle=e end end
""")
texts = [str(x.text) for x in env.g.list().values()]
check("a pinned stop with everything killed: named as not needed now, the pin stays", any("Закреплено, но сейчас не нужно: 1" in t for t in texts) and ev("ns.GetDB().plan.pin[pinned]") is True
      and ev("idle.values.boss") != "", texts)
check("pins of a character who is not in this plan are only counted", any("Закреплено у других персонажей: 1" in t for t in texts), texts)
items = [str(x.text) for x in ev("menu(idle)")["items"].values()]
check("it can be unpinned there", items[1:] == ["Открепить"], items)
L.execute("DONE.done=nil choose(idle,ns.L.plan_unpin)")
check("unpinned", ev("ns.GetDB().plan.pin[pinned]") is None)
L.execute("""
local m
for _,x in ipairs(ns.CATALOG.items) do if ns.DungeonCycle(x)=="repeat" then m=m or x end end
REP=m m.p=.02
ME.r.items={{item=m,repeatable=true,partsLeft=1}}
OTHER.r.items={{item=m,repeatable=true,partsLeft=1}}
ns.GetDB().plan={min=0,all=true,out=true}
ns.RunGuess=function() return 600 end
""")
L.execute("press(S.planChips[7]) press(S.planChips[5])")
one = ev("#stops()"), ev("stops()[1].stop.name")
L.execute("ns.UI.PlanMark('pin',OTHER.who.key..'|dungeon|'..tostring(ns.ItemInstance(REP))..'|',true) spin()")
check("a run without a lockout is planned once - on the character the player pinned it for", one[0] == 1 and ev("#stops()") == 1
      and ev("stops()[1].stop.name") == ev("OTHER.name") and one[1] != ev("OTHER.name"), (one, ev("stops()[1] and stops()[1].stop.name")))

# the evening is over: ten minutes more from this moment
L.execute("""
ME.r.items={}
for i=1,12 do ME.r.items[i]={item=POOL[i],partsLeft=1} end
press(S.planChips[6]) press(S.planChips[2])
ns.GetDB().plan.finish=time()-60
ns.UI.StartPlan() spin()
click(S.planView.list[2])
""")
check("time is up, ten minutes more: they count from now, the chosen half an hour stays", ev("ns.GetDB().plan.finish-time()") == 600 and ev("ns.GetDB().plan.min") == 30
      and ev("S.planChips[2]:GetText()") == "30 мин")
L.execute("ns.UI.PlanMore(10) spin()")
check("while the clock runs the end moves", ev("ns.GetDB().plan.finish-time()") == 1200 and ev("ns.GetDB().plan.min") == 40 and ev("S.planChips[2]:GetText()") == "30+10 мин",
      ev("S.planChips[2]:GetText()"))

# a mount in the bags or learned: the plan is made again without it
L.execute("""
ns.GetDB().plan={min=0,out=true}
press(S.planChips[5])
GOT=stops()[1].stop
view=S.planView
local id
for m in pairs(GOT.drops) do id=m end
ns.GetDB().drops={[tostring(id)]={time=time(),char="?",n=3,bag=true}}
ns.UI.Refresh() spin()
""")
check("the mount is in the bags: nobody goes there any more", ev("S.planView~=view") and ev("""(function() for _,e in ipairs(stops()) do if e.stop.key==GOT.key then return false end end return true end)()"""))
for code in ["deDE", "enUS", "esES", "frFR", "ptBR", "ruRU"]:
    ns.SetLanguage(code)
    L.execute("ns.GetDB().plan={min=30,all=true} ns.UI.PlanMore(10) ns.UI.PlanGo() spin()")
    wide = ev("""(function() local w=4 for _,b in ipairs(S.planChips) do w=w+b:GetWidth()+6 end return w+S.planGo:GetWidth()+8+S.planUntil:GetStringWidth()+4 end)()""")
    check(code + ": the buttons of the plan fit into the window with the longest texts", wide <= ev("S.listWidth") + 28, (wide, ev("S.listWidth")))
check("quiet", "|cffff0000" not in env.chat())
env.finish()
