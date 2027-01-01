"""The «?» tour (UI.Tour.lua): every tab explains itself on made-up players; the player's data is neither shown nor touched."""
from addon_env import start

env = start()
L, g, check = env.L, env.g, env.check
L.execute("""
ns,ui=MSS_NS,MSS_NS.UI
sent,searched=0,0
C_ChatInfo={RegisterAddonMessagePrefix=function() end,SendAddonMessage=function() sent=sent+1 return 0 end}
C_LFGList={GetAvailableCategories=function() return {} end,GetAvailableActivities=function() return {} end}
C_LFGList.Search=function() searched=searched+1 end
IsInGuild,GetNormalizedRealmName=function() return false end,function() return "R" end
ui.Toggle() RunTimers()
S,l=ui.state,ui.private.L
function text(v,seen)   -- the saved data as one string: equal strings - nothing was written
  if type(v)~="table" then return tostring(v) end
  local keys={}
  for k in pairs(v) do keys[#keys+1]=k end
  table.sort(keys,function(a,b) return tostring(a)<tostring(b) end)
  for i,k in ipairs(keys) do keys[i]=tostring(k).."="..text(v[k]) end
  return "{"..table.concat(keys,",").."}"
end
function visible(r) while r do if not r._shown then return false end r=r._parent end return true end
function shown(part)   -- words on the screen: lines of the lists and labels
  for _,r in ipairs(ALL_REGIONS) do
    if r._type=="FontString" and type(r._text)=="string" and r._text:find(part,1,true) and visible(r) then return true end
  end
  return false
end
function open(view)
  S.showHistory=view=="history"
  if view=="all" then S.selectedChar=ui.private.ALL_CHARS elseif view=="left" then S.selectedChar=nil end
  local tab=({left=1,all=1,ach=2,attempts=3,log=4,drops=5,history=5,plan=6,group=7,guild=7,help=7})[view]
  ui.SelectTab(tab)
  if tab==7 then ui.GroupProbe.show(view=="guild",true,view=="help") ui.Refresh() end
  for i=1,60 do RunTimers() end
end
""")
VIEWS = {"left": 11, "all": 8, "ach": 2, "attempts": 8, "log": 3, "drops": 3, "history": 3, "plan": 6, "group": 6, "guild": 7, "help": 4}
first = {}
for view, count in VIEWS.items():
    L.execute("open('%s') before=text(ns.GetDB()) S.help:GetScript('OnClick')(S.help) RunTimers()" % view)
    check(view + ": the «?» starts the tour", L.eval("S.demo~=nil and S.tour.cover:IsShown() and S.tour.f:IsShown() and S.tour.i==1"))
    check(view + ": every area is there", L.eval("#S.tour.steps") == count, L.eval("#S.tour.steps"))
    titles = []
    ok = True
    for i in range(1, count + 1):
        titles.append(str(L.eval("S.tour.f.titleText._text")))
        ok = ok and L.eval("S.tour.f.count._text==string.format(l.tour_step,%d,%d) and #S.tour.f.body._text>20 and #S.tour.hole._points>0" % (i, count))
        ok = ok and L.eval("S.tour.f.back:IsShown()") == (i > 1)
        ok = ok and L.eval("S.tour.f.next:GetText()==(%s and l.tour_done or l.tour_next)" % ("true" if i == count else "false"))
        L.execute("S.tour.f.next:GetScript('OnClick')()")
    check(view + ": a title, a text and a frame of its own at each step", ok and len(set(titles)) == count, titles)
    check(view + ": the last button ends it", L.eval("S.demo==nil and not S.tour.cover:IsShown() and not S.tour.f:IsShown()"))
    check(view + ": the player's saved data is the same", L.eval("before==text(ns.GetDB())"))
check("nothing sent to the guild and no search of the game", L.eval("sent==0 and searched==0"))

# the characters stand beside "Left" only; the tabs stay where they are, the other pages take the width
L.execute("""
places,wide,side={},{},{}
local function where(v)
  for _,b in ipairs(ALL_REGIONS) do
    if b._type=="Button" and visible(b) and b._text and b._text:find("^Осталось") then
      local q=b._points[1] or select(2,next(b._points))
      places[v]=text(q.x or q[4])..":"..tostring((q.rel or q[2])==S.frame)
      break
    end
  end
  side[v],wide[v]=visible(S.charBox),S.listWidth
end
for _,v in ipairs({"left","all","ach","attempts","log","drops","history","plan","group","guild","help"}) do open(v) where(v) end
open("left")
again=visible(S.charBox) and S.listWidth==wide.left
function bar(b) return visible(b._bar) end
open("drops") listBar=bar(S.listBox)
open("history") historyBar=bar(S.listBox)
open("drops") backBar=bar(S.listBox)
""")
for v in ("left", "all"):
    check(v + ": the characters are beside it", L.eval("side['%s'] and places.left~=nil" % v))
for v in ("ach", "attempts", "log", "drops", "history", "plan", "group", "guild", "help"):
    check(v + ": no characters, the whole width", not L.eval("side['%s']" % v) and L.eval("wide['%s']-wide.left" % v) == 170 and
          L.eval("places['%s']==places.left" % v), (L.eval("side['%s']" % v), L.eval("wide['%s']" % v)))
check("back on «Left» they are there again", L.eval("again"))
check("a hidden list takes its scroll bar with it", L.eval("listBar and backBar and not historyBar"))
L.execute("""
open("history")
local long="Попиратель времен из рода Бесконечности"
local sum,luck=ns.History.Summary,ns.DropLuck
ns.DropLuck=function() return nil,{v=.9,d={n=239,p=.01,name=long}} end
ns.History.Summary=function(...) local s=sum(...) s.avg=nil s.nodrops=true s.chars[1]=s.chars[1] or {name="A",kills=1,secs=0,runs=0,drops=0} return s end
ui.Refresh()
for _,r in ipairs(ALL_REGIONS) do
  if r._type=="FontString" and visible(r) and r._text and r._text:find("попытка 239",1,true) then whole=r._text:find(long,1,true) and r._wrap and r._h>=36 end
end
empty=shown(l.hist_avgnone)
ns.History.Summary=function(...) local s=sum(...) s.avg=600 s.nodrops=false s.chars[1]=s.chars[1] or {name="A",kills=1,secs=0,runs=0,drops=0} return s end
ui.Refresh()
filled=not shown(l.hist_avgnone)
ns.History.Summary,ns.DropLuck=sum,luck
""")
check("a long name goes to the next line, not cut", L.eval("whole") is not None and L.eval("whole and true"))
check("no time per mount yet: said when it will come", L.eval("empty and filled"))

L.execute("""
open("left")
real,rows=ns.GetAllRemaining,#ns.GetAllRemaining()
names="Unheard"   -- the fixture has the same names as the example, so one of its own
l.demo_names="Eira|"..names.."|Torvin"
hadName=shown(names)
ui.Tour()
""")
check("the example is on the screen, not the player's characters", L.eval("not hadName and shown(names)"))
check("between redraws the addon works with the real data", L.eval("ns.GetAllRemaining==real and #ns.GetAllRemaining()==rows"))
L.execute("ui.TourStep(1) ui.TourStep(1) ui.TourStep(-1) at=S.tour.i S.tour.f:Hide()")
check("«Back» goes one step back", L.eval("at") == 2)
check("the cross ends it: the real list is back", L.eval("S.demo==nil and not shown(names)"))
L.execute("ui.Tour() S.frame:Hide() hid=S.demo==nil S.frame:Show()")
check("closing the window ends it", L.eval("hid and not shown(names)"))
L.execute("""
ui.Tour()
local good=S.demo.ns.GetAllRemaining
S.demo.ns.GetAllRemaining=function() error("example broke") end
broken=pcall(ui.Refresh)
""")
check("an error in the example: the real functions are back and the tour is over", L.eval("not broken and S.demo==nil and ns.GetAllRemaining==real and shown(l.tab_left or '')"))
check("one «?» in the whole window", L.eval("(function() local n=0 for _,r in ipairs(ALL_REGIONS) do if r._type=='FontString' and r._text=='?' and r._parent._type=='Button' then n=n+1 end end return n end)()") == 1)

# ---------------------------------------------------------------- rares with several spawn points and old mounts
L.execute("""
local c=ns.GetAllRemaining()[1]
local function item(id,kind,boss,im) return {item={id=id,kind=kind,boss=boss,mount="M"..id,im=im,d={},diff="",place="Ulduar"},done=false} end
local who={current=true,who=c.who,r={items={item(265,"rare","Затерянный во времени протодракон"),item(400,"rare","Dormus"),item(1553,"rare","One place"),
  item(9001,"raid","Old boss",603),item(9002,"dungeon","Old dungeon",329)}}}
who.r.items[6]=item(2192,"rare","Beledar") who.r.items[6].done=true
function ids(guild) local out={} for _,v in ipairs(ns.GroupGoals(who,guild)) do out[#out+1]=v.section..":"..v.m.id end return table.concat(out,",") end
ns.GetDB().guildOld=nil
plain,guildOff=ids(false),ids(true)
ns.GetDB().guildOld=true
plainOn,guildOn=ids(false),ids(true)
ns.GetDB().guildOld=nil
local current=ns.Guild.Current
ns.Guild.Current=function() return {goals={[9001]=true}} end
promised=ids(true)
ns.Guild.Current=current
""")
ends = lambda name: str(L.eval(name))
check("rares with several places: both for all players and the guild; not a lone place, not Dormus, not the one killed today",
      "4:265" in ends("plain") and "4:265" in ends("guildOff") and not any(x in ends("guildOff") for x in ("400", "1553", "2192")), ends("guildOff"))
check("old raids and dungeons: off by default", "5:" not in ends("guildOff") and "5:" not in ends("plain"), ends("guildOff"))
check("…with the setting: in the guild only", ends("guildOn").endswith("5:9001,5:9002") and "5:" not in ends("plainOn"), (ends("guildOn"), ends("plainOn")))
check("…an old mount already promised to the guild stays listed without the setting", ends("promised").endswith("5:9001"), ends("promised"))
L.execute("""
PVEFrame=CreateFrame("Frame") PVEFrame:Hide()
PVEFrame_ShowFrame=function() PVEFrame:Show() end
LFGListFrame={CategorySelection={}}
LFGListCategorySelection_SelectCategory=function(p,cat) p.cat=cat end
LFGListCategorySelection_StartFindGroup=function(p) p.found=p.cat end
C_LFGList.GetLfgCategoryInfo=function(id) return {name="Custom"..id} end
C_LFGList.GetSearchResultInfo=function() end
local rare={section=4,key="r",m={id=265,kind="rare",boss="Затерянный во времени протодракон",mount="M",place="The Storm Peaks",d={},diff=""}}
ns.GroupGoals=function() return {rare} end
searched=0
open("group")
function press(label)
  for _,b in ipairs(ALL_REGIONS) do
    if b._type=="Button" and b:GetText()==label and visible(b) and b:GetScript("OnClick") then b:GetScript("OnClick")(b) return true end
  end
end
pressed=press(l.gr_byname)
first=S.groupTitle.box:GetText()
S.groupTitle.swap:GetScript("OnClick")()
second=S.groupTitle.box:GetText()
""")
check("a rare's card opens the game's «Custom» section and gives the name to paste", L.eval("pressed and LFGListFrame.CategorySelection.found==6 and searched==0 and S.groupTitle:IsShown()"))
check("…the name in the player's language, then the one everybody writes", L.eval("first=='Затерянный во времени' and second=='TLPD'"), (ends("first"), ends("second")))
L.execute("""
LFGListEntryCreation_Show=function() end
LFGListEntryCreation_Select=function(_,_,cat,_,id) made=cat..":"..id end
C_LFGList.GetAvailableCategories=function() return {6} end
C_LFGList.GetAvailableActivities=function() return {16} end
C_LFGList.GetActivityInfoTable=function() return {fullName="Custom PvE"} end
Fire("LFG_LIST_AVAILABILITY_UPDATE") RunTimers()
press(l.gr_create)
title=S.groupTitle.box:GetText()
""")
check("a group for a rare: in «Custom», the title has the very words the search offers and fits into 31 letters",
      ends("made") == "6:16" and all(x in ends("title") for x in (ends("first"), "TLPD")) and len(ends("title")) <= 31, (ends("made"), ends("title")))

# ---------------------------------------------------------------- the guide while the guild form is being filled in
L.execute("""
IsInGuild,GetGuildInfo=function() return true end,function() return "Aurora",nil,nil,"R" end
UnitName,UnitGUID=function() return "Eira" end,function() return "EiraGUID" end
GetNumGuildMembers=function() return 0 end
open("guild")
function box() for _,b in ipairs(ALL_REGIONS) do if b._type=="CheckButton" and visible(b) and b._parent==S.group then return b end end end
box():GetScript("OnClick")(box())
ticked=box():GetChecked()
ui.Tour() ui.TourStop()
""")
check("half-filled guild consent survives the guide", L.eval("box():GetChecked()==ticked and ticked~=nil"), L.eval("tostring(ticked)"))
# the very first opening after the installation
check("an existing player sees no welcome", L.eval("S.welcome==nil and ns.GetDB().newcomer==nil"))
# what is new in 3.3.0 can be seen in the example, not only read
L.execute("""
open("left") S.help:GetScript("OnClick")(S.help) RunTimers()
new={level=false,early=false,rule=false,low=false}
S.listBox:ForEachFrame(function(f) local e=f.elem
  if e.values and tostring(e.values.level):find("35",1,true) then new.level=true end
  if e.fold and tostring(e.text):find("Рано по уровню",1,true) then new.early=true end
  if rawget(f,"rule") and f.rule._shown and f.rule._text=="|cffff9a4d!|r" then new.rule=true end end)
S.charBox:ForEachFrame(function(f) if f.elem.low==72 or f.elem.low==45 then new.low=true end end)
ui.TourStop()
open("all") S.help:GetScript("OnClick")(S.help) RunTimers()
S.listBox:ForEachFrame(function(f) local e=f.elem if e.early and next(e.early) then new.grid=true end end)
ui.TourStop() open("left")
""")
check("the example shows the column of levels, what is too early, the orange mark, a low character and the number in the grid", L.eval("new.level and new.early and new.rule and new.low and new.grid"),
      {k: L.eval("new.%s" % k) for k in ("level", "early", "rule", "low", "grid")})
L.execute("""
local journal,ach=C_MountJournal.GetMountInfoByID,GetAchievementInfo
function example(have)     -- the rows of the example: open ones, what is earned, the choice of the saddle
  C_MountJournal.GetMountInfoByID=function(id) return "M"..id,1,1,false,true,1,false,false,nil,false,have,id end
  GetAchievementInfo=function(id) return id,"A",10,have end
  open("ach") S.help:GetScript("OnClick")(S.help) RunTimers()
  local rows,fold,pick=0,0,false
  S.listBox:ForEachFrame(function(f) local e=f.elem if e.values then
    if e.fold and not e.achievement then fold=fold+1 elseif not e.fold then rows=rows+1 else pick=true end end end)
  ui.TourStop()
  C_MountJournal.GetMountInfoByID,GetAchievementInfo=journal,ach
  return rows.." "..fold.." "..tostring(pick)
end
""")
check("the example of «Achievements» is the same for who has them all and for who has none", L.eval("example(true)") == L.eval("example(false)") == "8 2 true", (L.eval("example(true)"), L.eval("example(false)")))

new = start(with_sheet=False, before="MountSheetSyncDB=nil")
N = new.L
N.execute("ui=MSS_NS.UI S=ui.state ui.Toggle() RunTimers()")
check("a new player: what this is and where to begin", N.eval("S.welcome:IsShown() and MSS_NS.GetDB().newcomer") is True)
N.execute("ui.Toggle() ui.Toggle()")
check("...closed with the window: seen, does not come back", N.eval("not S.welcome:IsShown() and MSS_NS.GetDB().newcomer==nil"))
N.execute("MSS_NS.GetDB().newcomer=true ui.Welcome()")
N.execute("S.welcome.show:GetScript('OnClick')(S.welcome.show) RunTimers()")
check("...from there into the guide", N.eval("S.demo~=nil and not S.welcome:IsShown()"))
N.execute("ui.TourStop() ui.Toggle() ui.Toggle() RunTimers()")
check("...and never again", N.eval("not S.welcome:IsShown() and MSS_NS.GetDB().newcomer==nil"))
env.finish()
