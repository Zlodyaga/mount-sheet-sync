from addon_env import start

env = start()
lua, check = env.L, env.check
lua.execute("""
local ns=MSS_NS
buttons=ALL_REGIONS
ns.UI.Toggle()
ns.UI.SelectTab(7)
secret={}
issecretvalue=function(v) return rawequal(v,secret) end
C_LFGList={
 GetAvailableCategories=function() return {secret,4} end,
 GetAvailableActivities=function() return {5,6,7} end,
 GetActivityInfoTable=function(id)
   return {mapID=id==5 and secret or 123,difficultyID=id==6 and 14 or 16,maxNumPlayers=20}
 end,
 Search=function() error('restricted') end
}
target={map=123,d={16}}
local m={kind="world",id=99999,boss="Test",mount="Mount",im=123,d={16}}
ns.GetAchievementRows=function() return {} end
local c={current=true,who={key="X"},r={items={{item=m},{item=m,done=true},{item=m,againAt=1}}}}
count=#ns.GroupGoals(c)
local db=ns.GetDB()
db.journal={instances={{id=444,map=123,currentRaid=true,name="Raid A"},{id=445,map=124,name="Raid B"}}}
local raid={id=99998,kind="raid",im=123,d={8,16,23},boss="Raid",mount="Mount"}
local old={id=99997,kind="raid",im=124,d={16},boss="Old",mount="Mount"}
local reward={id=99996,group="raid",kind="raid",ach=55,place="Raid A / Raid B",mount="Reward"}
GetAchievementInfo=function() return 55,"name",0,completed or false end
ns.GetAchievementRows=function() return {reward} end
local rc={current=true,who=c.who,r={items={{item=raid},{item=old}}}}
local goals=ns.GroupGoals(rc)
assert(#goals==3 and goals[1].map==123 and goals[2].map==124 and goals[3].m==raid)
completed=true
assert(#ns.GroupGoals(rc)==1)
table.insert(rc.r.items,{item={im=123,sep=true},killed={M=true}})
assert(#ns.GroupGoals(rc)==0)
-- alpha 3: the catalogue's short names are real raids; a whole tier is several
completed=false
db.journal={instances={{id=317,map=1008,name="Mogu"},{id=330,map=1009,name="Heart"},{id=320,map=996,name="Terr"},
  {id=72,map=671,name="Bastion"},{id=73,map=669,name="Descent"},{id=74,map=754,name="Winds"}}}
reward.place="MSV / HoF / Terrace"
local g=ns.GroupGoals({current=true,who=c.who,r={items={}}})
assert(#g==3 and g[1].raid=="Mogu" and g[1].map==1008 and g[2].raid=="Heart" and g[3].map==996)
reward.place="Tier 11 raids"
g=ns.GroupGoals({current=true,who=c.who,r={items={}}})
assert(#g==3 and g[1].raid=="Bastion" and g[3].map==754 and g[1].key~=g[2].key)
db.journal=nil
g=ns.GroupGoals({current=true,who=c.who,r={items={}}})
assert(#g>0)
completed=true
ns.GetAchievementRows=function() return {} end
opened=0
C_LFGInfo={CanPlayerUseGroupFinder=function() return allowed~=false,"Level 10" end}
LFGListPVEStub={}
PVEFrame=CreateFrame("Frame") PVEFrame:Hide()
PVEFrame_ShowFrame=function(side,what)
  opened=opened+1
  assert(side=="GroupFinderFrame" and what==LFGListPVEStub)
  if not silent then PVEFrame:Show() end
end
ns.UI.Group(c,{c})
assert(opened==0)
for _,b in ipairs(buttons) do
 if b._type=="Button" and b:GetText()==ns.UI.private.L.gr_refresh then b:GetScript("OnClick")() break end
end

""")
check("blocked click opens finder", env.g.opened==1)
check("the game's window is not left behind ours", lua.eval("MSS_NS.UI.state.frame._strata")=="MEDIUM")
lua.execute("PVEFrame:Hide() if PVEFrame:GetScript('OnHide') then PVEFrame:GetScript('OnHide')(PVEFrame) end")
check("...closed: our window is back above", lua.eval("MSS_NS.UI.state.frame._strata")=="HIGH")
lua.execute("""
function find()
 for _,b in ipairs(buttons) do if b._type=="Button" and b:GetText()==MSS_NS.UI.private.L.gr_open then b:GetScript("OnClick")() return end end
end
MSS_NS.UI.Group({current=true,who={key="X"},r={items={{item={kind="world",id=99999,boss="Test",mount="Mount",im=124,d={16}}}}}},{})
""")
for label, code, text in [("the game shows nothing","silent=true find() silent=nil","клавиша I"),
                          ("combat","InCombatLockdown=function() return true end find() InCombatLockdown=nil","В бою"),
                          ("the game forbids it","allowed=false find() allowed=nil","Level 10"),
                          ("the game's answer is an error","CAN=C_LFGInfo.CanPlayerUseGroupFinder C_LFGInfo.CanPlayerUseGroupFinder=function() error('blocked') end find() C_LFGInfo.CanPlayerUseGroupFinder=CAN","клавиша I")]:
    before = len(env.chat())
    lua.execute("PVEFrame:Hide() "+code)
    check("the finder button is never silent: "+label, text in env.chat()[before:], env.chat()[before:])
check("weekly goals", env.g.count==1)
lua.execute("""
local ui=MSS_NS.UI
local function click(label)
 for _,b in ipairs(buttons) do
   if b._type=="Button" and b:GetText()==label and b:GetScript("OnClick") then b:GetScript("OnClick")() return end
 end
 error(label)
end
local l=ui.private.L
local a=C_LFGList
a.Search=function(...) args={...} end
a.GetFilteredSearchResults=function() return 2,{secret,99} end
a.GetSearchResultInfo=function() return {activityIDs={7},name="|Hx",leaderName=secret,
  numMembers=secret,age=secret,isDelisted=removed or false} end
a.GetApplicationInfo=function() return 99,"none" end
a.ApplyToGroup=function(id) applied=id end
GetLFGRoles=function() return false,false,false,true end
local m={kind="world",id=99999,boss="Test",mount="Mount",im=123,d={16}}
local c={current=true,who={key="X"},r={items={{item=m}}}}
MSS_NS.GetAllRemaining=function() return {c} end
ui.Group(c,{c})
for _,b in ipairs(buttons) do
 if b._text=="Test" and b._parent:GetScript("OnClick") then
   b._parent:GetScript("OnClick")() break
 end
end
click(l.gr_refresh)
assert(args[7][1]==7)
-- two searches of ours: the click on the card and Refresh
for _=1,2 do ui.state.group:GetScript("OnEvent")(nil,"LFG_LIST_SEARCH_RESULTS_RECEIVED") end
ui.Group(c,{c})
for _,b in ipairs(buttons) do if b._type=="FontString" and b:GetText()=="||Hx" then escaped=true end end
assert(not applied)
local previous=a.GetFilteredSearchResults
a.GetFilteredSearchResults=function() error("foreign search") end
for _,event in ipairs({"LFG_LIST_SEARCH_RESULTS_RECEIVED","LFG_LIST_SEARCH_FAILED"}) do
  ui.state.group:GetScript("OnEvent")(nil,event)
  ui.Refresh()
  local visible=false
  for _,b in ipairs(buttons) do
    if b:IsShown() then
      assert(b:GetText()~=l.gr_empty and b:GetText()~=l.gr_blocked,event)
      if b:GetText()=="||Hx" then visible=true end
    end
  end
  assert(visible,event)
end
a.GetFilteredSearchResults=previous
click(l.gr_join)
attempts=0
a.ApplyToGroup=function()
  attempts=attempts+1
  ui.state.group:GetScript("OnEvent")(nil,"ADDON_ACTION_FORBIDDEN","MountSheetSync","ApplyToGroup")
end
click(l.gr_join)
click(l.gr_join)
assert(attempts==1 and opened>=2)
GetBuildInfo=function() return "12","65001" end
click(l.gr_join)
assert(attempts==2)
-- answers to an application, in the game's words; one that is over cannot be repeated
LFG_LIST_APP_DECLINED,LFG_LIST_APP_INVITED="Declined!","Invited!"
answers={}
for _,status in ipairs({"declined","invited","applied","none"}) do
  a.GetApplicationInfo=function() return 99,status end
  ui.Group(c,{c})
  for _,b in ipairs(buttons) do
    local p=b
    while p and p:IsShown() do p=p._parent end
    local t=not p and b:GetText()
    if t=="Declined!" or t=="Invited!" or t==l.gr_sent or t==l.gr_join then answers[status]=t end
  end
end
removed=true
ui.Group(c,{c})
for _,b in ipairs(buttons) do
 if b._type=="Button" and b:GetText()==l.gr_join then local p=b
   while p and p:IsShown() do p=p._parent end
   assert(p,"delisted group still visible") end
end
searches=0
a.Search=function()
 searches=searches+1
 ui.state.group:GetScript("OnEvent")(nil,"ADDON_ACTION_BLOCKED","MountSheetSync","Search")
end
click(l.gr_refresh)
click(l.gr_refresh)
assert(searches==1 and MSS_NS.GetDB().groupBlocked.SearchClick=="65001/"..MSS_NS.VERSION)
-- the game refuses the search of a tab: said nowhere, never tried again that way, "Refresh" still works
MSS_NS.GetDB().groupBlocked=nil
local was=time
time=function() return was()+600 end
searches=0
local finderWas=PVEFrame PVEFrame=nil
ui.GroupClick() ui.Group(c,{c})
time=function() return was()+900 end
ui.GroupClick() ui.Group(c,{c})
tabOnce=searches==1 and MSS_NS.GetDB().groupBlocked.SearchTab~=nil and MSS_NS.GetDB().groupBlocked.SearchClick==nil
PVEFrame=finderWas
click(l.gr_refresh)
tabOnce=tabOnce and searches==2
-- another goal was chosen on the guild's page since: the tab does not search for the old one
MSS_NS.GetDB().groupBlocked=nil PVEFrame=nil
time=function() return was()+1200 end
for i=1,60 do local name=debug.getupvalue(ui.GroupClick,i)
  if name=="openedAs" then openedAt=i end
end
local _,as=debug.getupvalue(ui.GroupClick,openedAt)
debug.setupvalue(ui.GroupClick,openedAt,"falseother") ui.GroupClick()
local stale=searches
debug.setupvalue(ui.GroupClick,openedAt,as) ui.GroupClick()
otherGoal=stale==2 and searches==3
MSS_NS.GetDB().groupBlocked={SearchClick="65001/"..MSS_NS.VERSION}
PVEFrame=finderWas
""")
check("answers to an application", (env.g.answers["declined"], env.g.answers["invited"], env.g.answers["applied"], env.g.answers["none"]) ==
      ("Declined!", "Invited!", env.ns.UI.private.L.gr_sent, env.ns.UI.private.L.gr_join), [str(x) for x in env.g.answers.items()])
check("a refused search of a tab leaves Refresh working", env.g.tabOnce)
check("a goal changed on the guild page: the old one is not searched for", env.g.otherGoal)
check("click only, secret, escaped, delisted",env.g.escaped and env.g.applied==99)
check("map and difficulty", lua.eval("(function() local c,ids,by=MSS_NS.Activities(target) return c==4 and #ids==1 and ids[1]==7 and by[7].max==20 end)()"))
check("unknown map", not lua.eval("MSS_NS.Activities({map=124})"))
check("escape", lua.eval("MSS_NS.UI.private.Safe('|H')") == '||H')
lua.execute("""
-- every section of the finder that fits a goal, not the first one
local ns,ui=MSS_NS,MSS_NS.UI
local l=ui.private.L
local F={ [331]={3,967,3}, [332]={3,967,5}, [333]={3,967,6}, [334]={3,967,4}, [335]={3,967,7},
  [1]={2,576,1}, [2]={2,576,2}, [3]={2,600,2}, [4]={2,600,1}, [5]={2,999,8,true}, [397]={3,870,0} }
C_LFGList={GetAvailableCategories=function() return {2,3} end,
  GetAvailableActivities=function(cat,_,filter)
    if filter==64 then return {5} end
    local out={} for id,v in pairs(F) do if v[1]==cat then out[#out+1]=id end end return out end,
  GetActivityInfoTable=function(id) local v=F[id] return v and {mapID=v[2],difficultyID=v[3],maxNumPlayers=25,fullName="S"..id,
    isMythicPlusActivity=v[4],filters=4,groupFinderActivityGroupID=79} end,
  Search=function(...) calls=(calls or 0)+1 sent={...} end,
  GetFilteredSearchResults=function() return 3,{1,2,3} end,
  GetSearchResultInfo=function(i) return {activityIDs={({333,397,1})[i]},name="g"..i,leaderName="x",numMembers=2,age=60,isDelisted=false} end,
  GetApplicationInfo=function() return 1,"none" end}
Enum={LFGListFilter={CurrentSeason=64}}
Fire("LFG_LIST_AVAILABILITY_UPDATE")
ui.state.group:GetScript("OnEvent")(nil,"LFG_LIST_AVAILABILITY_UPDATE")
ns.GetDB().groupBlocked=nil
local function ids(t) local _,i=ns.Activities(t) return i and table.concat(i,",") end
raids=ids({map=967,m={ach=1}})
world=ids({m={kind="world",je=826}})
plus=ids({m={group="mplus"}})
ns.ACH_MAPS={[50]={[11]=576,[12]=600,[13]=601},[60]={[21]=1,[22]=2}}
GetAchievementNumCriteria=function(a) return a==50 and 3 or 2 end
GetAchievementCriteriaInfo=function(a,i) return "part"..i,8,a==50 and i~=2 or a==60 and i==1,0,0,nil,0,(a==50 and 10 or 20)+i end
glory={m={ach=50,group="dungeon",place="WotLK Heroic Dungeons"},todo=ns.AchievementMaps(50)}
dungeons=ids(glory)
glory.todo=nil
allDungeons=ids(glory)
-- a raid of an achievement with nothing left there is not a card
ns.GetDB().journal={instances={{id=1,map=1,name="One"},{id=2,map=2,name="Two"}}}
ns.GetAchievementRows=function() return {{id=99995,group="raid",kind="raid",ach=60,place="One / Two",mount="R"}} end
GetAchievementInfo=function() return 60,"n",0,false end
open=ns.GroupGoals({current=true,who={key="X"},r={items={}}})
-- a click on a card searches at once; the common line counts groups of every card
local g1={section=1,key="ds",map=967,m={id=1,boss="Dragons",mount="A"}}
local g2={section=3,key="wb",m={id=2,boss="Oondasta",mount="B",kind="world",je=826}}
realGoals=ns.GroupGoals
ns.GroupGoals=function() return {g1,g2} end
PVEFrame:Hide()
local c={current=true,who={key="X"},r={items={}}}
ns.GetAllRemaining=function() return {c} end
ui.SelectTab(7)
function clickText(text)
  for _,b in ipairs(buttons) do
    if b._type=="FontString" and b._text==text and b:IsShown() and b._parent:IsShown() and b._parent:GetScript("OnClick") then b._parent:GetScript("OnClick")() return true end
  end
end
function answer() ui.state.group:GetScript("OnEvent")(nil,"LFG_LIST_SEARCH_RESULTS_RECEIVED") ui.Refresh() end
function shown(text) for _,b in ipairs(buttons) do if b._type=="FontString" and b._text==text then
  local r=b while r and r:IsShown() and r._parent do r=r._parent end if r and r:IsShown() then return true end end end return false end
-- the clock is ours: searches by a click keep 3 seconds between them
realTime,clock=time,time()+500
time=function(t) if t then return realTime(t) end return clock end
calls=0
clickText("Oondasta")
one=calls==1 and sent[1]==3 and table.concat(sent[7],",")
answer()
oneRow=shown("g2") and shown("S397") and not shown("g1")
clock=clock+10
clickText("Oondasta")
again=calls
clickText(l.gr_everything)
every=table.concat(sent[7],",")
answer()
everyRow=shown("g1") and shown("g2") and not shown("g3")
""")
check("all difficulties of a raid but LFR, not the first one", lua.eval("raids")=="331,332,333,334", lua.eval("raids"))
check("world bosses: the finder's own section", lua.eval("world")=="397", lua.eval("world"))
check("keystone achievements: this season's keys", lua.eval("plus")=="5", lua.eval("plus"))
check("a dungeon achievement: only the dungeons with something left, heroic", lua.eval("dungeons")=="3" and lua.eval("allDungeons")=="2,3", (lua.eval("dungeons"),lua.eval("allDungeons")))
check("a raid with every part done is no card", lua.eval("#open==1 and open[1].map==2"), lua.eval("#open"))
check("a click on a card searches its sections at once", lua.eval("one")=="397" and lua.eval("oneRow"), (lua.eval("one"),lua.eval("oneRow")))
check("...not again within a minute", lua.eval("again")==1)
check("one search for all raids and world bosses", lua.eval("every")=="331,332,333,334,397" and lua.eval("everyRow"), lua.eval("every"))
lua.execute("""
local ns,ui=MSS_NS,MSS_NS.UI
local l=ui.private.L
clock=clock+10
clickText("Dragons") answer()
made={}
LFGListFrame={baseFilters=4,EntryCreation={},CategorySelection={}}
LFGListEntryCreation_Show=function(p,base,cat) made.cat=cat end
LFGListEntryCreation_Select=function(p,filters,cat,group,id) made.id,made.group=id,group end
function press(label) for _,b in ipairs(buttons) do if b._type=="Button" and b:IsShown() and b:GetText()==label and b:GetScript("OnClick") then b:GetScript("OnClick")(b) return true end end end
press(l.gr_create)
title=ui.state.groupTitle and ui.state.groupTitle:IsShown() and ui.state.groupTitle.box:GetText()
""")
check("create: the game's form with the right section and our title to paste", lua.eval("made.cat==3 and made.id==334 and made.group==79") and lua.eval("title")=="MSS: Dragons",
      (lua.eval("made.id"), lua.eval("title")))
lua.execute("""
PVEFrame:GetScript("OnHide")(PVEFrame) PVEFrame:Hide()
titleGone=not MSS_NS.UI.state.groupTitle:IsShown()
MSS_NS.UI.state.groupTitle:Show()
IsInGroup=function() return true end UnitIsGroupLeader=function() return false end
made={}
press(MSS_NS.UI.private.L.gr_create)
""")
check("...closed with the game's window; not the leader: said so, nothing opened", lua.eval("titleGone and not made.id") and "лидер" in env.chat().split(chr(10))[-1], env.chat()[-200:])
lua.execute("""
local ns=MSS_NS
local l=ns.UI.private.L
IsInGroup=nil
ns.UI.state.groupTitle:Hide()
IsActivityLockedForCustomText=function() return true end
made={}
press(l.gr_create)
lockedOk=made.id==nil and not ns.UI.state.groupTitle:IsShown() and ns.UI.state.groupSteps:IsShown()
-- the game forbids the form: remembered for this build, next time only its window
IsActivityLockedForCustomText=nil
LFGListEntryCreation_Select=function() ns.UI.state.group:GetScript("OnEvent")(nil,"ADDON_ACTION_FORBIDDEN","MountSheetSync","ClearCreationTextFields()") end
LFGListFrame_SetActivePanel=function(f,p) back=p==f.CategorySelection end
press(l.gr_create)
local _,build=GetBuildInfo()
forbidden=back and ns.GetDB().groupBlocked.CreateListing==build.."/"..ns.VERSION and ns.UI.state.groupSteps:IsShown() and not ns.UI.state.groupTitle:IsShown()
made={}
press(l.gr_create)
later=made.cat==nil and ns.UI.state.groupSteps:IsShown()
-- a refusal remembered by an older version of the addon does not count
ns.GetDB().groupBlocked.CreateListing=build
made={}
press(l.gr_create)
retried=made.cat==3
ns.UI.state.groupSteps:Hide()
""")
lua.execute("""
local ns,ui=MSS_NS,MSS_NS.UI
local l=ui.private.L
clock=clock+100
local function event(e,why) ui.state.group:GetScript("OnEvent")(nil,e,why) end
PVEFrame:Hide()
ns.GetDB().groupBlocked=nil
for _=1,3 do event("LFG_LIST_SEARCH_RESULTS_RECEIVED") end
clickText(l.gr_everything) answer()
clock=clock+100
calls=0
clickText("Dragons") clickText("Oondasta") clickText("Dragons") clickText("Oondasta")
fast=calls
event("LFG_LIST_SEARCH_RESULTS_RECEIVED")
clock=clock+4
clickText("Dragons") clickText("Oondasta")
slow=calls
-- Refresh while another is on its way: not a second one within 10 seconds; the refusal of the first does not lose the second
clock=clock+4 early=calls
press(l.gr_refresh) early=calls-early
clock=clock+7
press(l.gr_refresh)
event("LFG_LIST_SEARCH_FAILED","throttled") answer()
kept=shown("g2")
-- ...nor does it stay on the screen: the second has answered "nothing"
local found=C_LFGList.GetFilteredSearchResults
clock=clock+100
press(l.gr_refresh) clock=clock+11 press(l.gr_refresh)
event("LFG_LIST_SEARCH_FAILED","throttled")
C_LFGList.GetFilteredSearchResults=function() return 0,{} end
answer()
stale=shown(l.gr_wait)
C_LFGList.GetFilteredSearchResults=found
-- a group leaves the list: gone from the number on the left too
clock=clock+100
clickText(l.gr_everything) answer()
local old=C_LFGList.GetSearchResultInfo
reads=0
C_LFGList.GetSearchResultInfo=function(i) reads=reads+1 local v=old(i) v.isDelisted=i==2 return v end
event("LFG_LIST_SEARCH_RESULT_UPDATED") reads=0 ui.Refresh()
once=reads
left={}
for _,b in ipairs(buttons) do if b._type=="FontString" and b:IsShown() and b._parent:IsShown() and tonumber(b._text) and b._parent:GetScript("OnClick") then left[#left+1]=b._text end end
left=table.concat(left,",")
C_LFGList.GetSearchResultInfo=old
time=realTime
""")
check("clicking through cards fast: one search, the next one later", lua.eval("fast")==1 and lua.eval("slow")==2, (lua.eval("fast"),lua.eval("slow")))
check("Refresh again 4 seconds later, the answer still on its way: no second search to lose it", lua.eval("early")==0, lua.eval("early"))
check("a refused search does not lose the answer to the next one", lua.eval("kept"))
check("...and its refusal does not stand beside that answer", not lua.eval("stale"))
check("a group taken off the list leaves the number on the left, each group read once", "0" in lua.eval("left").split(",") and lua.eval("once")<=3, (lua.eval("left"),lua.eval("once")))
# 3.2.3: "All players" asks anew at every click that opens it; the search above the list
lua.execute("""
local ns,ui=MSS_NS,MSS_NS.UI
local l=ui.private.L
local S=ui.state
time=function(t) if t then return realTime(t) end return clock end
clock=clock+1000
S.group:Hide() ui.Refresh()
local function event(e,why) S.group:GetScript("OnEvent")(nil,e,why) end
local function tab(text) for _,b in ipairs(buttons) do if b._type=="Button" and b:GetText()==text and b:GetScript("OnClick") and b:IsShown() then b:GetScript("OnClick")(b) return true end end end
local function page(text) for _,b in ipairs(buttons) do if b._type=="FontString" and b._text==text and b._parent==S.group and b:IsShown() then return b end end end
groupTab=nil
for _,b in ipairs(buttons) do if b._type=="Button" and b._id==7 then groupTab=b end end
calls=0
ui.SelectTab(7) byCode=calls
groupTab:GetScript("OnClick")(groupTab) opening=calls
answer()
clock=clock+20 groupTab:GetScript("OnClick")(groupTab) soon=calls
clock=clock+61 groupTab:GetScript("OnClick")(groupTab) minute=calls
answer()
-- the common answer is the card's too while the game does not let us ask again
clickText("Oondasta") card=calls==minute and shown("g2") and not shown("g1")
-- Refresh pressed twice
clock=clock+10
press(l.gr_refresh) local n=calls press(l.gr_refresh) twice=calls-n
answer()
-- the numbers of the other cards are not kept for ever
local function numbers() local v={} for _,b in ipairs(buttons) do if b._type=="FontString" and b:IsShown() and b._parent:IsShown() and tonumber(b._text) and b._parent:GetScript("OnClick") then v[#v+1]=b._text end end return #v end
now=numbers() clickText("Dragons") answer() clock=clock+400 ui.Refresh() old=numbers()
-- an application in a group of another leader
IsInGroup=function() return true end UnitIsGroupLeader=function() return false end
applied=0 C_LFGList.ApplyToGroup=function() applied=applied+1 end GetLFGRoles=function() return false,false,false,true end
joined=press(l.gr_join) IsInGroup=nil
-- the search
local box=S.groupSearch
function typed(text) box:SetText(text) box:GetScript("OnTextChanged")(box,true) RunTimers() ui.Refresh() end
local function row(text) for _,b in ipairs(buttons) do if b._type=="FontString" and b._text==text and b:IsShown() and b._parent:IsShown() and b._parent:GetScript("OnClick") then return true end end return false end
local cards=function() return tostring(row("Dragons"))..tostring(row("Oondasta")) end
A=cards()
box:SetFocus()
typed("OOND") B=cards()..tostring(box._focus and box:IsShown())
typed("dra gon") C=cards()
typed("zzz") N=cards()..tostring(shown(l.gr_nofind))
clock=clock+100 calls=0
typed("dragon") box:GetScript("OnEnterPressed")(box) E=calls
box:GetScript("OnEscapePressed")(box) RunTimers() X=cards()
typed("dragon") S.group:Hide() empty=box:GetText() ui.Refresh() Y=cards()
ui.SelectTab(1) ui.SelectTab(7)
clickText(l.gr_everything) clock=clock+100 clickText(l.gr_everything)
ui.SelectTab(1) event("LFG_LIST_SEARCH_RESULTS_RECEIVED") clock=clock+1
calls=0 groupTab:GetScript("OnClick")(groupTab) back=calls==0 and shown("g1")
clock=clock+400 ui.Refresh() stay=numbers()
clickText("Dragons") answer() clock=clock+301 ui.Refresh() gone5=numbers()
box:SetText("oond") calls=0 box:GetScript("OnEnterPressed")(box) enter=calls==1 and shown(l.gr_looking)
box:GetScript("OnEscapePressed")(box)
time=realTime
""")
check("left and back at once: the answer that came meanwhile is there", lua.eval("back"))
check("numbers of the common answer stay while it is the one shown, then age", lua.eval("stay")>lua.eval("gone5"), (lua.eval("stay"),lua.eval("gone5")))
check("Enter before the game tells of the typed text: the new text counts", lua.eval("enter"))
check("opening the page by a click searches, by code never", lua.eval("byCode")==0 and lua.eval("opening")==1, (lua.eval("byCode"),lua.eval("opening")))
check("...the tab clicked again: only when the answer is a minute old", lua.eval("soon")==1 and lua.eval("minute")==2, (lua.eval("soon"),lua.eval("minute")))
check("a card right after the common search shows its groups from it", lua.eval("card"))
check("Refresh twice in a row: one search", lua.eval("twice")==0, lua.eval("twice"))
check("numbers five minutes old are gone", lua.eval("now")>0 and lua.eval("old")<=1, (lua.eval("now"),lua.eval("old")))
check("in a group of another leader: said so, no application", lua.eval("joined") and lua.eval("applied")==0, (lua.eval("joined"),lua.eval("applied")))
check("the search: any case, every word, the box keeps the keyboard", (lua.eval("A"),lua.eval("B"),lua.eval("C"))==("truetrue","falsetruetrue","truefalse"), (lua.eval("A"),lua.eval("B"),lua.eval("C")))
check("...nothing found: said so", lua.eval("N")=="falsefalsetrue", lua.eval("N"))
check("...Enter opens the first one and searches for its groups", lua.eval("E")==1, lua.eval("E"))
check("...Esc and leaving the page bring the whole list back", lua.eval("X")=="truetrue" and lua.eval("empty")=="" and lua.eval("Y")=="truetrue", (lua.eval("X"),lua.eval("empty"),lua.eval("Y")))
lua.execute("""
MSS_NS.GetAchievementRows=function() return {{id=99994,group="raid",kind="raid",ach=4602,place="One",mount="A"},{id=99993,group="raid",kind="raid",ach=4603,place="One",mount="B"}} end
MSS_NS.ACH_MAPS={}
sizes=MSS_NS.AchievementMaps and realGoals({current=true,who={key="X"},r={items={}}})
""")
check("10 and 25 players of one raid: each card its own difficulties", lua.eval("#sizes==2 and table.concat(sizes[1].d,',')..';'..table.concat(sizes[2].d,',')")=="3,5;4,6")
check("no authenticator: the form without our title", lua.eval("lockedOk"))
check("the game forbids the form: no title window, not tried again on this build", lua.eval("forbidden and later"), (lua.eval("forbidden"),lua.eval("later")))
lua.execute("""
local ns=MSS_NS
local ui=ns.UI
local list={{name="Own",classFile="MAGE",current=true,who={key="O"},r={items={}}},{name="Alt",classFile="ROGUE",who={key="T"},r={items={}}}}
local asked
ns.GroupGoals=function(c) asked=c and c.name return {} end
ui.GroupProbe.show(false,false)
local menu
local create=MenuUtil.CreateContextMenu
MenuUtil.CreateContextMenu=function(_,fn)
  menu={}
  fn(nil,{CreateRadio=function(_,text,on,set) menu[#menu+1]={text=text,on=on,set=set} end})
end
ui.Group(nil,list)
first=asked
local pick=ui.state.groupPick
pick:GetScript("OnClick")(pick)
marks=tostring(menu[1].on())..tostring(menu[2].on())
menu[2].set()
ui.Group(nil,list) second,label=asked,ui.state.groupPick:GetText()
menu[1].set()
ui.Group(nil,list) third=asked
ui.state.groupChar="Gone"
list[1].current=nil ui.Group(nil,list) absent=asked list[1].current=true
ui.Group(nil,list) gone=asked
ui.state.groupChar="T" ui.GroupProbe.show(true,false)
ui.Group(nil,list) guildChar,guildPick=asked,ui.state.groupPick:IsShown()
ui.GroupProbe.show(false,false)
list[3]={name="Far1",who={key="?"},r={items={}}} list[4]={name="Far2",who={key="?"},r={items={}}}
ui.state.groupChar="Far2" ui.Group(nil,list) far=asked
ui.state.groupChar=nil
ui.Group(nil,{list[1]}) alone=not ui.state.groupPick:IsShown()
MenuUtil.CreateContextMenu=create
""")
check("the button picks whose goals to show, the played character first", lua.eval("first..second..third")=="OwnAltOwn" and lua.eval("marks")=="truefalse" and "Alt" in lua.eval("label"), (lua.eval("first"),lua.eval("second"),lua.eval("third"),lua.eval("marks"),lua.eval("label")))
check("the guild page: always the played character, no button", lua.eval("guildChar")=="Own" and not lua.eval("guildPick"), lua.eval("guildChar"))
check("characters of another account are told apart", lua.eval("far")=="Far2", lua.eval("far"))
check("...a character no longer listed: the played one; a single one needs no button", lua.eval("gone")=="Own" and lua.eval("absent")=="Own" and lua.eval("alone"))
check("group tab", env.ns.UI.state.group is not None)
env.finish()
