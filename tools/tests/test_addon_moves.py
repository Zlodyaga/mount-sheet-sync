"""«Which mounts I collect» (db.hideMoves, 3.3.0): who wants only those that fly sees no others anywhere the talk is of what is left to get -
the lists, the Plan, Group, the map, tooltips, the chat. Attempts are counted and a dropped mount is noticed as ever."""
from addon_env import start
from window_helpers import Window, plain

env = start(with_sheet=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
ns,ui,db=MSS_NS,MSS_NS.UI,MountSheetSyncDB
l,S=ui.private.L,ui.state
-- the types these mounts have in the game; 3045 is not in it yet
TYPES={[168]=230,[69]=230,[185]=230,[425]=230,[515]=230,[1250]=230,[682]=230,[117]=241,[420]=254,[1258]=254,[1434]=436,[1549]=436,[623]=230}
KNOWN=C_MountJournal.GetMountInfoExtraByID
C_MountJournal.GetMountInfoExtraByID=function(id)
  if id==3045 then return nil end
  return 12345,"",nil,false,TYPES[id] or 424,4,0,0,false
end
function ids(list) local out={} for _,e in ipairs(list) do local m=e.item or e if m.id then out[m.id]=true end end return out end
function left() return ids(ns.GetRemaining().items) end
function has(t,...) for _,id in ipairs({...}) do if t[id] then return true end end return false end
function all(t,...) for _,id in ipairs({...}) do if not t[id] then return false end end return true end
function rows() local out={} S.listBox:ForEachFrame(function(b) if b.elem then out[#out+1]=b.elem end end) return out end
function last() local r=rows() return r[#r] end
function row(e) local f S.listBox:ForEachFrame(function(b) if b.elem==e then f=b end end) return f end
function shown()   -- mounts of the open tab, whatever it is
  local out={}
  for _,e in ipairs(S.listBox._data and S.listBox._data:GetCollection() or {}) do out[#out+1]=e end
  return out
end
""")
w = Window(env)
L.execute("ui.ToggleSettings() RunTimers()")
raw = L.eval("rawget")
ticks = {str(raw(r, "move")): r for r in w.regions("CheckButton") if raw(r, "move") is not None}


def tick(move, on):
    b = ticks[move]
    if bool(b.GetChecked(b)) != on:
        b.MockClick(b)
        g.RunTimers()


def texts(tab):
    w.tab(tab)
    for _ in range(40):
        g.RunTimers()
    return [plain(w.row_text(f)) for f in w.pool(22)]


check("three ticks in the settings, all on: nothing is kept in the saved variables", sorted(ticks) == ["fly", "ground", "water"]
      and all(t.GetChecked(t) for t in ticks.values()) and g.MountSheetSyncDB.hideMoves is None, sorted(ticks))
L.execute("before=ns.GetRemaining() total,start=before.total,left()")
check("all kinds are in the list, no line about it at the end", L.eval("all(start,168,69,185,425,515,1250,420,1258,1434) and ns.MovesText()==nil and last().settings==nil"))
L.execute("""
function grid() local n,line=0 for _,e in ipairs(ui.private.GridView(ns.GetSummary(),ns.GetAllRemaining()).list) do if e.gridItem then n=n+1 end if e.settings then line=e.text end end return n,line end
function said(line) return tonumber(tostring(line or ""):match(": (%d+) %(")) or 0 end
-- everybody: one ground mount nobody farms, one whose boss all have killed
for _,e in ipairs(ns.GetRemaining().items) do if e.item.id==69 then baron=e.item elseif e.item.id==185 then raven=e.item end end
for _,c in ipairs(ns.GetAllRemaining()) do ns.AddPlan(raven,"row",false,c.who) end
ns.Changed() for i=1,20 do RunTimers() end
gridBefore=grid() db.showOff=true ns.Changed() gridAll=grid() db.showOff=nil ns.Changed()
total=ns.GetRemaining().total start=left()
""")

# ---------------------------------------------------------------- only what flies
tick("ground", False)
tick("water", False)
check("remembered", L.eval("db.hideMoves.ground and db.hideMoves.water and not db.hideMoves.fly"))
L.execute("now=left()")
check("«Remaining»: no ground mounts, no seahorses; what flies and swims stays", L.eval("not has(now,168,69,185,425,515,1250,117,420,1258,682) and all(now,1434)"))
check("...a mount the game does not know yet stays too", L.eval("now[3045]") == L.eval("start[3045]") and ns.Wanted(L.table(id=3045)) is True)
check("...the count is smaller by them, done rows and achievements aside", L.eval("""(function()
  local n=0 for _,e in ipairs(ns.GetRemaining().skipped) do
    if e.unwanted and e.item.src~='reward' and e.item.group~='guaranteed' and e.item.group~='mobs' and ns.GroupOf(e.item)~='repeat' then n=n+(e.item.sep and 3 or 1) end
  end return n>0 and ns.GetRemaining().total+n==total end)()"""), (L.eval("total"), L.eval("ns.GetRemaining().total")))
check("...for every character", L.eval("(function() for _,c in ipairs(ns.GetAllRemaining()) do if has(ids(c.r.items),168,425,420) then return false end end return true end)()"))
rows = texts(0)
check("the window: the last line says what is not collected and how many rows that is", rows[-1].endswith("(Наземные, Водные). Щелчок - настройки") and not any("Огненный боевой конь" in t for t in rows), rows[-1])
L.execute("ui.ToggleSettings() f=row(last()) f:GetScript('OnClick')(f,'LeftButton')")
check("...a click on it opens the settings where the ticks are", L.eval("MountSheetSyncSettingsFrame:IsShown() and MountSheetSyncSettingsFrame.pages[1].frame:IsShown()"))
w.click_all()
rows = [plain(w.row_text(f)) for f in w.pool(22)]
check("the grid: the same", rows[-1].endswith("(Наземные, Водные). Щелчок - настройки") and not any("Огненный боевой конь" in t or "Сын Галеона" in t for t in rows), rows[-1])
L.execute("gridNow,gridLine=grid()")
check("...as many rows fewer as it says", L.eval("gridBefore-gridNow==said(gridLine) and said(gridLine)>3"), (L.eval("gridBefore"), L.eval("gridNow"), L.eval("gridLine")))
L.execute("db.showOff=true ns.Changed() gridNow,gridLine=grid()")
check("...also with the rows nobody farms (setting)", L.eval("gridAll>gridBefore and gridAll-gridNow==said(gridLine)"), (L.eval("gridAll"), L.eval("gridNow"), L.eval("gridLine")))
check("...«nobody farms it» does not bring them back", L.eval("(function() for _,r in ipairs(ns.GetSummary()) do if has({[r.item.id or 0]=true},168,425,420) then return false end end return true end)()"))
L.execute("db.showOff=nil ns.Changed()")
names = {t: i for i, t in enumerate(plain(x.GetText(x)) for x in w.tabs)}
rows = texts(names["Попытки"])
check("«Attempts»: gone as well, and said at the end", rows[-1].startswith("Не собираю: ") and not any("Огненный боевой конь" in t for t in rows), rows[-1])
L.execute("""
view=function(kind) db.attemptsView.kind=kind local v=ui.private.AttemptsView(ns.GetAttemptsList(),1) return #v.list-(v.list[#v.list] and v.list[#v.list].settings and 1 or 0),said(v.list[#v.list] and v.list[#v.list].settings and v.list[#v.list].text) end
bad={}
for _,kind in ipairs({"raid","dungeon","world","rare"}) do
  ns.SetMove("ground",true) ns.SetMove("water",true) local all=view(kind)
  ns.SetMove("ground",false) ns.SetMove("water",false) local n,out=view(kind)
  if all-n~=out then bad[#bad+1]=kind..": "..all.."-"..n.." ~= "..out end
end
db.attemptsView.kind=nil
""")
check("...and with a filter on top only the rows of that kind", L.eval("#bad") == 0, L.eval("table.concat(bad,'; ')"))
rows = texts(names["Достижения"])
rewards = L.eval("(function() local n=0 for _,m in ipairs(ns.GetAchievementRows()) do if not ns.Wanted(m) then n=n+1 end end return n end)()")
check("«Achievements»: the ground ones are gone, the line counts them", rewards > 0 and rows[-1].startswith("Не собираю: %d (" % rewards), (rewards, rows[-1]))
texts(names["План"])
check("«Plan»: none of them on the way", L.eval("""(function() for _,e in ipairs(S.planView and S.planView.list or {}) do
  for _,m in ipairs(e.stop and e.stop.items or {}) do if has({[(m.item or m).id or 0]=true},168,69,185,425) then return false end end end return S.planView~=nil end)()"""))
L.execute("PLAN=S.planView.list[#S.planView.list] FOLD=S.planView.open ui.PlanFold() AGAIN=S.planView.list[#S.planView.list] ui.PlanFold()")
check("...and its last line says so, folded or not", "(Наземные, Водные)" in str(g.PLAN.text) and g.PLAN.settings == 1 and g.AGAIN.text == g.PLAN.text and L.eval("S.planView.open==FOLD"), g.PLAN.text)

# ---------------------------------------------------------------- tooltips, the map, the line on entering
L.execute("hint=function(name) return #ns.BossHint(name) end")
check("the tooltip of a boss who gives a ground mount is silent", L.eval("hint('Галеон')==0 and hint('Ша Злости')==1"), (L.eval("hint('Галеон')"), L.eval("hint('Ша Злости')")))
check("the map shows no route of a rare with such a mount", L.eval("""(function() local n=0
  for map in pairs(ns.RARE_ROUTES or {}) do for _,e in ipairs(ns.RouteEntries(map)) do if not ns.Wanted({id=e.mount}) then return false end n=n+1 end end return n>0 end)()"""))

L.execute("""
db.journal={instances={{id=745,map=532,name="Каражан"}},encounters={}}
for _,m in ipairs(MountSheetSyncSheet.mounts) do if m.id==168 then db.journal.encounters[1]={j=m.je or 1553,i=745} end end
silent=ns.EnterNoteText(745,4)
ns.SetMove("ground",true) loud=ns.EnterNoteText(745,4) ns.SetMove("ground",false)
""")
check("the line on entering promises only what is collected", L.eval("silent==nil and loud:find('Огненный боевой конь',1,true)~=nil"), (L.eval("silent"), L.eval("loud")))

# ---------------------------------------------------------------- what is done is still counted
L.execute("""
item=nil for _,m in ipairs(MountSheetSyncSheet.mounts) do if m.id==515 then item=m end end
tries=db.standalone.attempts[515] or 0
local p=ns.GetPlayer()
ns.Journal.Add({id="k515",kind="world",char=p.name,charKey=p.key,time=time(),weekEnd=ns.WeekEnd(),boss=item.boss,difficultyID=0})
ns.Changed()
""")
check("a kill of its boss: the attempt is counted", L.eval("db.standalone.attempts[515]==tries+1"))
check("...but the chat does not speak of it", L.eval("#ns.AttemptsFor(db.kills[#db.kills])") == 0)
count = len(env.chat())
L.execute("ns.AddManual(ns.Shown(item,'boss'))")
check("a mark by hand knows such a boss", str(L.eval("l.manual_nomatch")) not in env.chat()[count:], env.chat()[count:])
drop = L.eval("(function() local ok,d=pcall(ns.DropInfo,168) return d end)()")
L.execute("""
wanted=(function() local n,seen=0,{} for _,m in ipairs(ns.GetAttemptsList()) do if ns.Wanted(m) and not seen[m.id or m.name] then seen[m.id or m.name]=true n=n+1 end end return n end)()
function notice(id) ns.ShowDrop(ns.DropInfo(id)) local f,now=MountSheetSyncAlertFrame,GetTime GetTime=function() return now()+3 end f:GetScript("OnUpdate")(f) GetTime=now f:Hide() return tonumber(tostring(f.left:GetText()):gsub("|c%x%x%x%x%x%x%x%x",""):match(": .-(%d+)")) end
flies=nil for _,m in ipairs(ns.GetAttemptsList()) do if not flies and m.id and ns.Wanted(m) then flies=m.id end end
""")
check("it drops: the notice knows it", drop is not None and drop.name is not None)
check("...«left to collect» is not made one less by a mount that is not collected, only by one that is", L.eval("notice(168)==wanted and notice(flies)==wanted-1"), (L.eval("wanted"), L.eval("notice(168)"), L.eval("notice(flies)")))

# ---------------------------------------------------------------- Group: a promise can be taken back
L.execute("""
ns.AccessCheck=function() end
c=nil for _,v in ipairs(ns.GetAllRemaining()) do if v.current then c=v end end
function goal(id) for _,v in ipairs(ns.GroupGoals(c,true)) do if v.m.id==id then return true end end return false end
db.guildOld=true
ground=goal(168)
current=ns.Guild.Current
ns.Guild.Current=function() return {goals={[168]=true}} end
promised=goal(168)
ns.Guild.Current=current
""")
check("Group: not among the goals, unless it was promised to the guild before", L.eval("not ground and promised"), (L.eval("ground"), L.eval("promised")))

# ---------------------------------------------------------------- kinds hidden by «Show» are not counted twice; the last tick
L.execute("ns.ToggleHidden('raid') n=0 for _,e in ipairs(ns.GetRemaining().skipped) do if e.unwanted and e.item.kind=='raid' and e.item.src~='reward' then n=n+1 end end")
check("raids hidden by «Show»: the line at the end does not count them as well", L.eval("n") == 0, L.eval("n"))
L.execute("ns.ShowHidden() ns.Changed()")
tick("fly", False)
check("the last tick stays: an empty window helps nobody", ticks["fly"].GetChecked(ticks["fly"]) and L.eval("not db.hideMoves.fly"))
tick("water", True)
tick("fly", False)
L.execute("now=left()")
check("only the swimmers: seahorses and those that fly and swim", L.eval("all(now,420,1258,1434) and not has(now,168,425,442)"))
for m in ("fly", "ground", "water"):
    tick(m, True)
check("all ticks back: the same list as at first, nothing kept", L.eval("db.hideMoves==nil and ns.GetRemaining().total==total and ns.MovesText()==nil"), (L.eval("total"), L.eval("ns.GetRemaining().total")))
check("the tooltip speaks again", L.eval("hint('Галеон')") == 1)

# ---------------------------------------------------------------- what nobody can get today has no row in the grid, so the ticks hide none there
other = start(with_sheet=False)   # anew: what kind a mount is, the addon remembers for the whole session
other.L.execute("""
ns, SHUT = MSS_NS, {}
for _, e in ipairs(ns.GetRemaining().closed or {}) do SHUT[e.item.id] = true end
C_MountJournal.GetMountInfoExtraByID = function(id) return 1, "", nil, false, SHUT[id] and 230 or 424 end
function rows() return #ns.GetSummary() end
MET = { rows(), #(ns.GetRemaining().closed or {}) }
ns.SetMove("ground", false)
MET[3], MET[4], MET[5], MET[6] = rows(), #(ns.GetRemaining().closed or {}), ns.GridUnwanted(true), ns.GridUnwanted(false)
""")
met = [other.L.eval("MET[%d]" % i) for i in range(1, 7)]
check("the grid: rows closed to everybody are not counted among those the ticks have hidden",
      met[0] == met[2] and met[1] > 0 and met[3:] == [0, 0, 0], met)
env.finish()
