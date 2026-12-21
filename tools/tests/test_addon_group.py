from addon_env import start

env = start()
lua, check = env.L, env.check
lua.execute("""
local ns=MSS_NS
buttons={}
local chip=ns.UI.private.Skin.Chip
ns.UI.private.Skin.Chip=function(...)
  local b=chip(...)
  table.insert(buttons,b)
  return b
end
ns.UI.Toggle()
ns.UI.SelectTab(7)
secret={}
issecretvalue=function(v) return rawequal(v,secret) end
C_LFGList={
 GetAvailableCategories=function() return {secret,4} end,
 GetAvailableActivities=function() return {5,6,7} end,
 GetActivityInfoTable=function(id)
   return {mapID=id==5 and secret or 123,difficultyID=id==6 and 14 or 16}
 end,
 Search=function() error('restricted') end
}
target={map=123,d={16}}
local m={kind="world",id=99999,boss="Test",mount="Mount",im=123,d={16}}
ns.GetAchievementRows=function() return {} end
local c={current=true,who={key="X"},r={items={{item=m},{item=m,done=true},{item=m,again=true}}}}
count=#ns.GroupGoals(c)
opened=0
PVEFrame_ToggleFrame=function() opened=opened+1 end
ns.UI.Group(c,{c})
assert(opened==0)
for _,b in ipairs(buttons) do
 if b.label:GetText()==ns.UI.private.L.gr_refresh then b:GetScript("OnClick")() break end
end

""")
check("blocked click opens finder", env.g.opened==1)
check("weekly goals", env.g.count==1)
check("map and difficulty", lua.eval("MSS_NS.Activity(target)") == (4,7))
check("unknown map", not lua.eval("MSS_NS.Activity({map=124})"))
check("escape", lua.eval("MSS_NS.UI.private.Safe('|H')") == '||H')
check("group tab", env.ns.UI.state.group is not None)
env.finish()
