"""«План» 3.3.0, просмотр: the time is used up, the raid the player stands in, what makes the plan anew.

    python3 test_addon_plan_review.py
"""
from random import Random
from addon_env import start

env = start()
L, ns, check, ev = env.L, env.ns, env.check, env.L.eval

# --- the calculation: no room is left for one more stop, and it is close to the best there is ---------------------------
L.execute("""
function road(a,b)
  if a and a.char ~= b.char or not a and not b.current then return 90 + (b.current and road(nil,b) or 240) end   -- as in UI.Plan.lua
  return (a and a.zone or 0) == b.zone and 60 or 360
end
function plan(rows,limit) return MSS_NS.Plan(rows,road,limit) end
""")
rng = Random(11)
spare, poor, twice, worst = [], [], [], 1
for case in range(150):
    size, chars, limit = 8, rng.choice([1, 2, 3]), rng.choice([1800, 3600, 5400])
    rows = sorted(({"char": rng.randrange(chars), "zone": rng.randrange(3), "seconds": rng.randint(180, 1500), "p": rng.choice([.01, .01, .03, .05, 1])}
                   for _ in range(size)), key=lambda r: (r["char"], r["zone"]))

    def way(a, b):
        if a["char"] != b["char"] if a else b["char"]:
            return 330 if b["char"] else 90 + way(None, b)
        return 60 if (a["zone"] if a else 0) == b["zone"] else 360

    best = 0

    def visit(last, used, closed, left, sum_):
        global best
        best = max(best, sum_)
        for i, t in enumerate(rows):
            if i not in used and t["char"] not in closed:
                cost = t["seconds"] + way(last, t)
                if cost <= left:
                    visit(t, used | {i}, closed | ({last["char"]} if last and last["char"] != t["char"] else set()), left - cost, sum_ + t["p"])

    visit(None, frozenset(), frozenset(), limit, 0)
    r = env.g.plan(L.table_from([dict(index=i, char=t["char"], current=t["char"] == 0 or None, zone=t["zone"], seconds=t["seconds"], drops={i + 1: t["p"]}) for i, t in enumerate(rows)],
                                recursive=True), limit)
    order = [t.index for t in r.order.values()]
    if len(order) != len(set(order)) or r.seconds > limit:
        twice.append(case)
    if best:
        worst = min(worst, r.expected / best)
        if r.expected < best * .85:
            poor.append((case, r.expected, best))
    for i, t in enumerate(rows):
        if i in order:
            continue
        for at in range(len(order) + 1):
            path = order[:at] + [i] + order[at:]
            seen = [rows[k]["char"] for k in path]
            if sum(a != b for a, b in zip(seen, seen[1:])) + 1 != len(set(seen)):
                continue
            if sum(rows[k]["seconds"] + way(rows[path[n - 1]] if n else None, rows[k]) for n, k in enumerate(path)) <= limit:
                spare.append((case, i, at))
check("150 random evenings: every stop once, within the time", not twice, twice[:3])
check("...no stop that would still fit is left out", not spare, spare[:3])
check("...never less than 85 % of the exact best", not poor, (poor[:2], worst))

# --- the tab ----------------------------------------------------------------------------------------------------------
L.execute("""
S,ns = MSS_NS.UI.state,MSS_NS
Enum = {UIMapType={Continent=2}}
C_Map = {GetBestMapForUnit=function() return 9999 end, GetPlayerMapPosition=function() end, GetMapInfo=function(id) return {mapID=id,mapType=3,name="Zone"} end, GetMapChildrenInfo=function() return {} end}
ns.UI.Toggle()
local all = ns.GetAllRemaining()
ns.ItemInstance = function(m) return m.im end
pool = {}
local places = {}
for _,m in ipairs(ns.CATALOG.items) do
  if (m.kind=="raid" or m.kind=="dungeon") and m.id and not m.sep and m.src~="reward" and m.im and ns.RunGuess(m) and ns.DungeonCycle(m)==nil and not places[m.im] then
    places[m.im] = true pool[#pool+1] = m m.p = .01
  end
end
for _,m in ipairs(pool) do ns.ENTRANCES[m.im] = {map=100+m.im,x=.5,y=.5} end
ME, OTHER = all[1], nil
for _,c in ipairs(all) do if not c.current and c.who.key ~= "?" then OTHER = OTHER or c end end
for _,c in ipairs(all) do c.r.items = {} end
for i=1,6 do ME.r.items[i] = {item=pool[i],partsLeft=1} end
OTHER.r.items[1] = {item=pool[7],partsLeft=1}
ns.AccessCheck = function() return nil end
ns.GetAllRemaining = function() return all end
ns.RunsWhere = function() return HERE,HERE,DIFF_HERE end
function spin() for i=1,60 do RunTimers() end end
function stops() local n={} for _,e in ipairs(S.planView.list) do if e.plan and not e.out then n[#n+1]=e end end return n end
function again() ns.UI.StartPlan() spin() return stops() end
function press(b) b:GetScript("OnClick")(b) end
long = 1
for i=2,6 do if ns.RunGuess(pool[i]) > ns.RunGuess(pool[long]) then long = i end end
ns.UI.SelectTab(6) spin()
press(S.planChips[1]) spin()
""")
ev("again()")
long_im = ev("pool[long].im")
check("a long raid does not fit into 15 minutes", ev("ns.RunGuess(pool[long])") >= 900 and
      not ev("(function() for _,e in ipairs(stops()) do if e.stop.inst==pool[long].im then return true end end end)()"), ev("ns.RunGuess(pool[long])"))
L.execute("HERE = pool[long].im ns.GetDB().runOpen = {inst=HERE,map=HERE,owner=ns.GetPlayer().key,start=time()-(ns.RunGuess(pool[long])-300),got={}} again()")
first = ev("stops()[1]")
check("...the player is in it and most of the run is behind: it is the first stop, with what is left and no road",
      first.stop.inst == long_im and ev("S.planView.list[1].text ~= nil") and first["values"].min.find("5,0") > 0, first["values"].min)
check("...the tooltip explains the number", any("Ты уже здесь" in str(x) for x in first.tip.values()), list(first.tip.values()))
L.execute("ns.GetDB().runOpen.start = ns.GetDB().runOpen.start - 480 ns.GetDB().runOpen.away = 480 again()")
first = ev("stops()[1]")
check("...eight minutes out of the game are not taken for time in the raid", first.stop.inst == long_im and first["values"].min.find("5,0") > 0, first["values"].min)
L.execute("ns.GetDB().runOpen.owner = 'Player-1-SOMEBODY' again()")
check("a run another character has begun does not count", not ev("(function() for _,e in ipairs(stops()) do if e.stop.here then return true end end end)()"))
L.execute("HERE = nil ns.GetDB().runOpen = nil again()")

L.execute("press(S.planChips[7]) spin() press(S.planChips[4]) spin()")
L.execute("before = S.planView press(S.planChips[2])")
check("another time: the old list stays until the new one is ready", ev("S.planView == before and #S.planView.list > 0"))
L.execute("spin()")
check("...and then the new one is there", ev("S.planView ~= before and #stops() > 0"))

L.execute("press(S.planChips[4]) spin() before = S.planView ns.rev = ns.rev + 1 ns.UI.PlanCheck() spin()")
check("a level, a mark of the program: the lists have changed, the plan is made anew", ev("S.planView ~= before"))
L.execute("before = S.planView ns.UI.PlanCheck() spin()")
check("nothing has changed: it stays", ev("S.planView == before"))

L.execute("""
CHAT = {} local add = ns.Print ns.Print = function(t) CHAT[#CHAT+1] = tostring(t) end
function click(own)
  CHAT = {}
  for _,e in ipairs(stops()) do
    if (e.stop.current or false) == own then
      S.listBox:ForEachFrame(function(f) if f.elem==e and #CHAT == 0 then f:GetScript("OnClick")(f,"LeftButton") end end)
      return e.stop.name
    end
  end
end
""")
name = ev("click(false)")
check("a click on a stop of another character says who has to go there", name and any("войди за этого персонажа" in t and name in t for t in ev("CHAT").values()),
      (name, list(ev("CHAT").values())))
L.execute("spin()")
ev("click(true)")
check("...on one's own it does not", not any("войди за этого персонажа" in t for t in ev("CHAT").values()), list(ev("CHAT").values()))
env.finish()
