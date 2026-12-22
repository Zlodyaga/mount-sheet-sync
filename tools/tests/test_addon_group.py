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
local c={current=true,who={key="X"},r={items={{item=m},{item=m,done=true},{item=m,again=true}}}}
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
                          ("the game forbids it","allowed=false find() allowed=nil","Level 10")]:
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
ui.state.group:GetScript("OnEvent")(nil,"LFG_LIST_SEARCH_RESULTS_RECEIVED")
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
removed=true
ui.Group(c,{c})
for _,b in ipairs(buttons) do
 if b._type=="Button" and b:GetText()==l.gr_join then local p=b
   while p and p:IsShown() do p=p._parent end
   assert(p,"delisted group still visible") end
end
local searches=0
a.Search=function()
 searches=searches+1
 ui.state.group:GetScript("OnEvent")(nil,"ADDON_ACTION_BLOCKED","MountSheetSync","Search")
end
click(l.gr_refresh)
click(l.gr_refresh)
assert(searches==1 and MSS_NS.GetDB().groupBlocked.Search=="65001")
""")
check("click only, secret, escaped, delisted",env.g.escaped and env.g.applied==99)
check("map and difficulty", lua.eval("MSS_NS.Activity(target)") == (4,7,20))
check("unknown map", not lua.eval("MSS_NS.Activity({map=124})"))
check("escape", lua.eval("MSS_NS.UI.private.Safe('|H')") == '||H')
check("group tab", env.ns.UI.state.group is not None)
env.finish()
