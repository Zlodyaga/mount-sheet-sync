local addon,ns=...
local UI=ns.UI
local S,P=UI.state,UI.private
local L=P.L
local selected,guild,page,results,query,blocked=nil,false,0,{}
local resultPage=0
local function public(v)
  if not (issecretvalue and issecretvalue(v)) then return v end
end
local function contains(list,id)
  for _,v in ipairs(public(list) or {}) do if public(v)==id then return true end end
end

function ns.GroupGoals(c)
  local db,data=ns.GetDB(),MountSheetSyncSheet or {}
  local got,side,maps,out={},{},{},{}
  for _,id in ipairs((db.collection or {}).ids or {}) do
    got[id]=true
    if ns.SIDE_TWINS[id] then got[ns.SIDE_TWINS[id]]=true end
  end
  for _,m in ipairs((db.collection or {}).mounts or {}) do
    if m.faction then side[m.id]=m.faction==0 and "Horde" or "Alliance" end
  end
  for _,i in ipairs((db.journal or {}).instances or {}) do maps[i.id]=i end
  if not c then return out end
  local key=c.who.key
  local hidden=ns.NotFarmed(key,tonumber(data.generated))
  local faction
  for k,v in pairs(db.chars or {}) do if (v.guid or k)==key then faction=v.faction end end
  local locked={}
  for _,e in ipairs(c.r.items or {}) do
    local m=e.item
    if m.im and m.sep and (e.done or e.killed and e.killed.M) then locked[m.im]=true end
  end
  for _,m in ipairs(c.r.off or {}) do if m.id then got[m.id]=true end end
  local function add(m,section,place)
    if m.got or section==2 and locked[m.im] then return end
    if m.id and C_MountJournal and C_MountJournal.GetMountInfoByID then
      local collected=select(11,C_MountJournal.GetMountInfoByID(m.id))
      if public(collected) then return end
    end
    local f=m.faction or side[m.id]
    if not m.id or got[m.id] or ns.IsNotFarmed(hidden,m) or
       (f and faction and f~=faction and not ns.SIDE_TWINS[m.id]) then return end
    local inst=ns.ItemInstance(m)
    if m.ach and place then
      for _,row in ipairs(ns.CATALOG.items) do
        if row.place==place and row.kind==m.kind then inst=ns.ItemInstance(row) or inst end
      end
      local label=ns.Shown({place=place},"place")
      for id,i in pairs(maps) do
        if i.name==place or i.name==label then inst=id break end
      end
    end
    local i=maps[inst] or {}
    if section==1 and locked[i.map] and m.diff=="Mythic" then return end
    if section==2 and not (i.currentRaid and contains(m.d,16)) then return end
    local gate=inst and ns.AccessCheck(inst)
    if gate and gate.open~=nil then
      if not c.current and not (ns.ACCESS[inst] or {}).account then
        if not ((db.personalAccess or {})[key] or {})[inst] then return end
      elseif not gate.open then return end
    end
    out[#out+1]={m=m,section=section,map=m.im or i.map,d=section==2 and {16} or m.d,
      key=m.id..":"..(place or ""),raid=place and m.place~=place and (i.name or place)}
  end
  for _,m in ipairs(ns.GetAchievementRows() or {}) do
    if m.ach and not m.via and GetAchievementInfo then
      local _,_,_,done=GetAchievementInfo(m.ach)
      if public(done)==false then
        if m.group=="raid" and m.place then
          for place in m.place:gmatch("[^/]+") do add(m,1,place:match("^%s*(.-)%s*$")) end
        else add(m,1,m.place) end
      end
    end
  end
  for n,kind in ipairs({"raid","world"}) do
    for _,e in ipairs(c.r.items or {}) do
      if not e.done and not e.again and e.item.kind==kind and e.item.src~="reward" then add(e.item,n+1) end
    end
  end
  return out
end

function ns.Activity(t)
  local a=C_LFGList
  if not t.map or not a then return end
  for _,cat in ipairs(public(a.GetAvailableCategories(0)) or {}) do
    if public(cat) then
      for _,id in ipairs(public(a.GetAvailableActivities(cat,nil,0)) or {}) do
        local v=public(id) and public(a.GetActivityInfoTable(id))
        if v and public(v.mapID)==t.map and (not t.d or #t.d==0 or contains(t.d,public(v.difficultyID))) then
          return cat,id,public(v.maxNumPlayers)
        end
      end
    end
  end
end

local function finder()
  if InCombatLockdown and InCombatLockdown() then return end
  if PVEFrame and PVEFrame:IsShown() then return end
  pcall(PVEFrame_ToggleFrame,"GroupFinderFrame")
end
local function action(fn,...)
  blocked=false
  local ok,value=pcall(fn,...)
  if not ok or blocked or public(value)==false then query=nil blocked=true finder() end
end
local function event(_,e,name)
  if e:find("^ADDON_") then
    if public(name)==addon then blocked=true UI.RequestRefresh() end
  elseif query and not guild then
    if e=="LFG_LIST_SEARCH_RESULTS_RECEIVED" then
      local ok,_,list=pcall(C_LFGList.GetFilteredSearchResults)
      results=ok and public(list) or {}
    elseif e=="LFG_LIST_SEARCH_FAILED" then results={} query=nil blocked=true end
    UI.RequestRefresh()
  end
end

local pool,used={},0
local function draw(x,y,w,text,fn,active)
  used=used+1
  local b=pool[used] or P.Skin.Chip(S.group,22)
  pool[used]=b
  b:ClearAllPoints()
  b:SetPoint("TOPLEFT",x,-y)
  b:SetWidth(w)
  b:SetText(text)
  b.label:SetWidth(w-6)
  b.label:SetWordWrap(false)
  P.Skin.ChipState(b,active or false)
  b.line:SetShown(fn~=nil)
  b.fill:SetShown(fn~=nil)
  if not fn then b.label:SetTextColor(1,0.82,0.42) end
  b:SetScript("OnClick",fn)
  b:EnableMouse(fn~=nil)
  b:Show()
end

local function listings(t)
  local a=C_LFGList
  local ok,cat,id,capacity=pcall(ns.Activity,t)
  if blocked or not ok or not cat then
    draw(295,94,510,blocked and L.gr_blocked or L.gr_none)
    draw(295,122,200,L.gr_open,finder)
    return
  end
  draw(295,94,180,L.gr_refresh,function()
    results,query,resultPage={},id,0
    action(a.Search,cat,0,0,nil,false,nil,{id})
    UI.Refresh()
  end)
  draw(485,94,200,L.gr_create,finder)
  draw(295,122,510,L.gr_head)
  local y,count=150,0
  if query==id then
    for _,rid in ipairs(results) do
      local ok,v=false,nil
      if public(rid) then ok,v=pcall(a.GetSearchResultInfo,rid) end
      v=ok and public(v)
      if v and public(v.isDelisted)==false and contains(v.activityIDs,id) then
        count=count+1
        if count>resultPage*8 and count<=resultPage*8+8 then
          local _,_,status,pending=pcall(a.GetApplicationInfo,rid)
          local unknown=not public(status) or (issecretvalue and issecretvalue(pending))
          local sent=unknown or status~="none" or public(pending)
          draw(295,y,160,P.Safe(public(v.name) or "-"))
          draw(457,y,120,P.Safe(public(v.leaderName) or "-"))
          local size=public(v.numMembers)
          draw(579,y,44,size and (size..(capacity and capacity>0 and "/"..capacity or "")) or "-")
          draw(625,y,62,public(v.age) and math.floor(v.age/60).." "..L.col_min or "-")
          local function join()
            local ok,_,tank,heal,damage=pcall(GetLFGRoles)
            if not ok or not (public(tank) or public(heal) or public(damage)) then return finder() end
            action(a.ApplyToGroup,rid,public(tank) or false,public(heal) or false,public(damage) or false)
          end
          draw(689,y,125,unknown and "-" or sent and L.gr_sent or L.gr_join,not sent and join or nil)
          y=y+25
        end
      end
    end
  end
  if resultPage>0 then draw(295,355,100,"- 8",function() resultPage=resultPage-1 UI.Refresh() end) end
  if count>(resultPage+1)*8 then draw(690,355,100,"+ 8",function() resultPage=resultPage+1 UI.Refresh() end) end
  if y==150 and query==id then draw(295,y,510,L.gr_empty) end
end

function UI.Group(sel,all)
  if not S.group then
    local f=CreateFrame("Frame",nil,S.groupParent)
    S.group=f
    f:SetAllPoints()
    f:SetScript("OnEvent",event)
    local events={"ADDON_ACTION_BLOCKED","ADDON_ACTION_FORBIDDEN","LFG_LIST_SEARCH_RESULTS_RECEIVED",
        "LFG_LIST_SEARCH_RESULT_UPDATED","LFG_LIST_APPLICATION_STATUS_UPDATED","LFG_LIST_SEARCH_FAILED"}
    f:SetScript("OnShow",function()
      for _,e in ipairs(events) do f:RegisterEvent(e) end
    end)
    f:SetScript("OnHide",function() for _,e in ipairs(events) do f:UnregisterEvent(e) end query=nil results={} end)
    f:Hide()
  end
  S.group:Show()
  for _,b in ipairs(pool) do b:Hide() end
  used=0
  draw(6,3,140,L.gr_all,function() guild=false UI.Refresh() end,not guild)
  draw(148,3,140,L.gr_guild,function() guild=true UI.Refresh() end,guild)
  for _,c in ipairs(all) do if not sel and c.current then sel=c end end
  local goals=ns.GroupGoals(sel)
  local t=goals[1]
  for _,v in ipairs(goals) do if v.key==selected then t=v end end
  local peers=guild and ns.Guild.People() or {}
  local rows,last={}
  for _,v in ipairs(goals) do
    if last~=v.section then
      last=v.section
      rows[#rows+1]=({L.gr_ach,L.gr_hard,L.kind_world})[last]
    end
    rows[#rows+1]=v
  end
  page=math.min(page,math.max(0,math.floor((#rows-1)/10)))
  for n=1,10 do
    local v=rows[page*10+n]
    if type(v)=="string" then draw(6,8+n*32,280,v)
    elseif v then
      local m=v.m
      local count=0
      for _,p in pairs(peers) do
        if p.goals[m.id] or p.search==m.id or p.help then count=count+1 end
      end
      local icon=ns.MountIcon(m.id) or 134400
      draw(6,5+n*32,280,"|T"..icon..":18|t "..(guild and count.."  " or "")..P.Safe(v.raid or ns.Shown(m,"boss")),function() selected=v.key blocked=false UI.Refresh() end,t==v)
    end
  end
  if page>0 then draw(6,362,100,"- 10",function() page=page-1 UI.Refresh() end) end
  if #rows>(page+1)*10 then draw(166,362,110,"+ 10",function() page=page+1 UI.Refresh() end) end
  draw(6,390,810,L.gr_note)
  if t then
    local m=t.m
    local progress=""
    if m.ach and GetAchievementNumCriteria then
      local total,done=public(GetAchievementNumCriteria(m.ach)) or 0,0
      for i=1,total do
        local _,_,yes=GetAchievementCriteriaInfo(m.ach,i)
        if public(yes) then done=done+1 end
      end
      progress=" "..done.."/"..total
    end
    draw(295,32,510,P.Safe(ns.Shown(m,"boss"))..progress)
    draw(295,58,510,"|T"..(ns.MountIcon(m.id) or 134400)..":18|t "..P.Safe(ns.Shown(m,"mount")))
  end
  if guild and UI.Guild then UI.Guild(t,draw)
  elseif t then listings(t)
  else draw(295,96,510,L.gr_empty) end
end
