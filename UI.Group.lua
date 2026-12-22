local addon,ns=...
local UI=ns.UI
local S,P=UI.state,UI.private
local L=P.L
local selected,guild,results,query,blocked=nil,false,{}
local function public(v)
  if not (issecretvalue and issecretvalue(v)) then return v end
end
local function contains(list,id)
  for _,v in ipairs(public(list) or {}) do if public(v)==id then return true end end
end

-- Raids of the achievement rows as the catalogue names them, where no boss row knows the place.
local RAIDS={
  MSV=317, HoF=330, Terrace=320, ["Tier 11 raids"]={72,73,74}, ["Dragon Soul"]=187,
  Highmaul=477, ["Blackrock Foundry"]=457, ["Hellfire Citadel"]=669,
  ["Emerald Nightmare"]=768, Nighthold=786, ["Trial of Valor"]=861, Uldir=1031, ["The Eternal Palace"]=1179,
  ["Castle Nathria"]=1190, ["Vault of the Incarnates"]=1200, ["Aberrus, the Shadowed Crucible"]=1208,
  ["The Dreamrift"]=1314, ["The Voidspire"]=1307,
}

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
  local function add(m,section,place,raid)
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
    inst=raid or inst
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
      key=m.id..":"..(raid or place or ""),raid=place and (m.place~=place or type(RAIDS[place])=="table") and (i.name or place)}
  end
  for _,m in ipairs(ns.GetAchievementRows() or {}) do
    if m.ach and not m.via and GetAchievementInfo then
      local _,_,_,done=GetAchievementInfo(m.ach)
      if public(done)==false then
        if m.group=="raid" and m.place then
          for place in m.place:gmatch("[^/]+") do
            place=place:match("^%s*(.-)%s*$")
            local ids=RAIDS[place]
            if type(ids)=="table" then
              for _,id in ipairs(ids) do add(m,1,place,id) end
            else add(m,1,place,ids and maps[ids] and ids) end
          end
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

local hooked
local function finder()
  if InCombatLockdown and InCombatLockdown() then return ns.Print(L.gr_combat) end
  if C_LFGInfo and C_LFGInfo.CanPlayerUseGroupFinder then
    local can,why=C_LFGInfo.CanPlayerUseGroupFinder()
    if public(can)==false then return ns.Print(public(why) or L.gr_manual) end
  end
  pcall(PVEFrame_ShowFrame or PVEFrame_ToggleFrame,"GroupFinderFrame",LFGListPVEStub)
  if not (PVEFrame and PVEFrame:IsShown()) then return ns.Print(L.gr_manual) end
  -- Our window sits one layer above the game's panels, so theirs would open behind it.
  if not hooked then
    hooked=true
    PVEFrame:HookScript("OnHide",function() S.frame:SetFrameStrata("HIGH") end)
  end
  S.frame:SetFrameStrata("MEDIUM")
  PVEFrame:Raise()
end
local activeAction,updated,searching
local counts={}
local function action(key,fn,...)
  local _,build=GetBuildInfo()
  if (ns.GetDB().groupBlocked or {})[key]==build then
    blocked=true
    if key=="Search" then query=nil end
    return finder()
  end
  activeAction=key
  blocked=false
  local ok,value=pcall(fn,...)
  activeAction=nil
  if not ok or blocked or public(value)==false then
    if key=="Search" then query=nil end
    finder()
  end
end
local function event(_,e,name,what)
  if e:find("^ADDON_") then
    if public(name)~=addon then return end
    local key=activeAction
    if not key and type(public(what))=="string" then
      key=what:match("ApplyToGroup") or what:match("Search")
    end
    if key then
      if not activeAction then finder() end
      local db=ns.GetDB()
      db.groupBlocked=db.groupBlocked or {}
      db.groupBlocked[key]=select(2,GetBuildInfo())
      blocked=true
      UI.RequestRefresh()
    end
  elseif query then
    -- The game's own window uses the same search and the same events: take only the answer to ours.
    local answer=e=="LFG_LIST_SEARCH_RESULTS_RECEIVED" or e=="LFG_LIST_SEARCH_FAILED"
    if answer and not searching then return end
    if answer then searching=nil end
    if e=="LFG_LIST_SEARCH_RESULTS_RECEIVED" then
      local ok,_,list=pcall(C_LFGList.GetFilteredSearchResults)
      results=ok and public(list) or {}
      updated=time()
    elseif e=="LFG_LIST_SEARCH_FAILED" then results={} query=nil blocked=true end
    UI.RequestRefresh()
  end
end

-- Each recycled ScrollBox row owns its regions, as does the static header.
local skin=P.Skin
local D={gold={1,.82,.29},purple={.79,.61,1},green={.36,.91,.53}}
local function reset(parent)
  local pool=parent._groupWidgets or {}
  parent._groupWidgets=pool
  for _,list in pairs(pool) do
    for _,v in ipairs(list) do v:Hide() end
    list.used=0
  end
end
local function widget(f,key,x,y,make)
  local pool=f._groupWidgets
  local list=pool[key] or {used=0}
  pool[key]=list
  list.used=list.used+1
  local v=list[list.used] or make(f)
  list[list.used]=v
  v:ClearAllPoints()
  v:SetPoint("TOPLEFT",f,"TOPLEFT",x,-y)
  v:Show()
  return v
end
function D.text(f,x,y,w,str,font,color,align,h)
  font="MSSFont"..(font or "Name")
  local v=widget(f,font..tostring(color),x,y,function(p) return p:CreateFontString(nil,"OVERLAY",font) end)
  v:SetSize(w,h or 18)
  v:SetJustifyH(align or "LEFT")
  v:SetWordWrap(false)
  str=tostring(str)
  v:SetText(str)
  if font=="MSSFontTitle" or font=="MSSFontBold" or font=="MSSFontStrong" then
    -- Keep whole words in long localized objective names.
    while v:GetStringWidth()>w do
      local prefix=str:match("^(.*)%s+%S+$")
      if not prefix then break end
      str=prefix.."…"
      v:SetText(str)
    end
  end
  if color then v:SetTextColor(unpack(color)) end
  return v
end
function D.fill(f,x,y,w,h,color,tex)
  local v=widget(f,tex and "icon" or "fill",x,y,function(p) return p:CreateTexture(nil,tex and "ARTWORK" or "BACKGROUND") end)
  v:SetSize(w,h)
  if tex then v:SetTexture(tex) v:SetVertexColor(1,1,1) else v:SetColorTexture(unpack(color or skin.COLOR.line)) end
  return v
end
function D.button(f,x,y,w,str,fn,style,active)
  local b=widget(f,style or "secondary",x,y,function(p)
    if style=="tab" then return CreateFrame("Button",nil,p) end
    if style=="sent" then return skin.Chip(p,22) end
    return (style=="main" and skin.Button or skin.Secondary)(p,w,24)
  end)
  b:SetSize(w,style=="tab" and 30 or 24)
  if style=="tab" then D.text(f,x,y+6,w,str,"Strong",active and D.gold or skin.COLOR.control,"CENTER")
  else b:SetText(str) end
  if style=="sent" then skin.ChipState(b,true) end
  b:SetScript("OnClick",fn)
  b:EnableMouse(fn~=nil)
  b:SetAlpha((fn or style=="sent") and 1 or .45)
  return b
end
function D.check(f,x,y,str,on,fn)
  local b=widget(f,"check",x,y,skin.Check)
  b.Text:SetText(str)
  b:SetChecked(on or false)
  b:EnableMouse(fn~=nil)
  b:SetAlpha(fn and 1 or .45)
  b.Text:SetTextColor(unpack(fn and skin.COLOR.text or skin.COLOR.control))
  b:SetScript("OnClick",fn)
  return b
end
function D.list(f,key,x,y,w,h,extent,rows)
  local holder=widget(f,key,x,y,function(p)
    local frame=CreateFrame("Frame",nil,p)
    frame.box=P.GroupList(frame,extent,function(row,paint)
      reset(row)
      row:SetHeight(extent)
      row:SetScript("OnClick",nil)
      paint(row)
    end)
    frame.box:SetAllPoints()
    return frame
  end)
  holder:SetSize(w,h)
  holder.box:SetDataProvider(CreateDataProvider(rows),ScrollBoxConstants.RetainScrollPosition)
end
function D.empty(f,str,y)
  D.text(f,294,y or 218,530,str,"Dim",nil,"CENTER")
end
-- No groups on the right: say what the achievement still asks for instead of an empty panel.
local function criteria(f,t,str)
  local left={}
  if t.m.ach and GetAchievementNumCriteria then
    for i=1,public(GetAchievementNumCriteria(t.m.ach)) or 0 do
      local name,_,yes=GetAchievementCriteriaInfo(t.m.ach,i)
      name=public(name)
      if public(yes)==false and type(name)=="string" and name~="" then left[#left+1]=P.Safe(name) end
    end
  end
  D.empty(f,str,#left>0 and 142 or nil)
  if #left==0 then return end
  D.text(f,300,182,500,L.gr_todo,"Strong",D.gold)
  for i=1,math.min(#left,20) do
    local col=i>10 and 1 or 0
    D.text(f,300+col*262,206+(i-1-col*10)*20,254,(i==20 and #left>20) and "..." or "- "..left[i])
  end
end
local function listings(f,t)
  local a=C_LFGList
  local ok,cat,id,capacity=pcall(ns.Activity,t)
  if not ok or not cat then
    criteria(f,t,L.gr_none)
    D.button(f,666,54,160,L.gr_open,finder,"main")
    return
  end
  D.button(f,588,54,105,L.gr_refresh,function()
    results,query,updated,searching={},id,nil,true
    action("Search",a.Search,cat,0,0,nil,false,nil,{id})
    UI.Refresh()
  end,"main")
  D.button(f,701,54,125,L.gr_create,finder,"main")
  for i,key in ipairs({"gr_head","gr_leader","gr_size","gr_age"}) do
    D.text(f,({303,507,595,655})[i],105,({200,86,58,66})[i],L[key],"Bold",skin.COLOR.control)
  end
  D.fill(f,296,126,530,1)
  local rows={}
  if query==id and updated then
    for _,rid in ipairs(results) do
      local ok,v=false,nil
      if public(rid) then ok,v=pcall(a.GetSearchResultInfo,rid) end
      v=ok and public(v)
      if v and public(v.isDelisted)==false and contains(v.activityIDs,id) then
        local stripe=#rows%2==1
        local _,_,status,pending=pcall(a.GetApplicationInfo,rid)
        local unknown=not public(status) or (issecretvalue and issecretvalue(pending))
        local sent=unknown or status~="none" or public(pending)
        local function join()
          local ok,_,tank,heal,damage=pcall(GetLFGRoles)
          if not ok or not (public(tank) or public(heal) or public(damage)) then return finder() end
          action("ApplyToGroup",a.ApplyToGroup,rid,public(tank) or false,public(heal) or false,public(damage) or false)
        end
        rows[#rows+1]=function(row)
          if stripe then D.fill(row,0,0,517,34,skin.COLOR.window) end
          D.text(row,7,8,198,P.Safe(public(v.name) or "-"))
          D.text(row,211,8,84,P.Safe(public(v.leaderName) or "-"),"Small")
          local size=public(v.numMembers)
          D.text(row,299,8,56,size and (size..(capacity and capacity>0 and "/"..capacity or "")) or "-")
          D.text(row,359,8,63,public(v.age) and math.floor(v.age/60).." "..L.unit_min or "-","Small")
          if not unknown then D.button(row,422,5,94,sent and L.gr_sent or L.gr_join,not sent and join or nil,sent and "sent" or nil) end
        end
      end
    end
    counts[t.key]=#rows
    D.text(f,298,428,510,string.format(L.gr_updated,date("%H:%M",updated)),"Small")
  end
  if #rows>0 then D.list(f,"results",296,128,518,292,34,rows)
  else criteria(f,t,blocked and L.gr_blocked or query==id and updated and L.gr_empty or L.gr_start) end
end
local function title(v)
  return P.Safe(v.raid or ns.Shown(v.m,"boss") or v.m.place or "-")
end
local function header(f,t)
  local m,v=t.m,t.raid
  D.fill(f,298,43,48,48,nil,ns.MountIcon(m.id) or 134400)
  D.text(f,356,39,230,title(t),"Title")
  D.text(f,356,58,230,P.Safe(ns.Shown(m,"mount")),"Name",D.purple)
  if m.ach and GetAchievementNumCriteria then
    local total,done=public(GetAchievementNumCriteria(m.ach)) or 0,0
    for i=1,total do
      local _,_,yes=GetAchievementCriteriaInfo(m.ach,i)
      if public(yes) then done=done+1 end
    end
    D.text(f,356,76,230,v and P.Safe(ns.Shown(m,"boss"))..": "..done.."/"..total or string.format(L.gr_done,done,total),"Small")
  end
end

P.Draw=D
D.reset=reset
function D.tabs(f,a,b,second,choose)
  D.fill(f,2,30,832,1)
  D.button(f,6,0,115,a,function() choose(false) end,"tab",not second)
  D.button(f,121,0,95,b,function() choose(true) end,"tab",second)
  D.fill(f,second and 121 or 6,29,second and 95 or 115,2,D.gold)
end

local whole=true   -- guild: the common list of searches instead of one card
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
  local f=S.group
  reset(f)
  D.tabs(f,L.gr_all,L.gr_guild,guild,function(on) guild=on UI.Refresh() end)
  D.text(f,300,6,526,L.gr_scope,"Dim",nil,"RIGHT")
  D.fill(f,284,31,1,427)
  for _,c in ipairs(all) do if not sel and c.current then sel=c end end
  local goals=ns.GroupGoals(sel)
  if guild then
    -- The guild shares mounts, not raids: an achievement of several raids is one card here.
    local one,seen={},{}
    for _,v in ipairs(goals) do
      if not seen[v.m.id] then
        seen[v.m.id]=true
        one[#one+1]={m=v.m,section=v.section,key=v.key,map=v.map,d=v.d}
      end
    end
    goals=one
  end
  local t=goals[1]
  for _,v in ipairs(goals) do if v.key==selected then t=v end end
  local peers,online,classes={}
  local function known(id)
    for _,v in ipairs(goals) do if v.m.id==id then return v.m,v.key end end
  end
  local function open(id)
    local _,key=known(id)
    if key then selected,whole=key,false UI.Refresh() end
  end
  local active=false
  if guild then
    ns.Guild.Sync()
    peers,online,classes=ns.Guild.People()
    active=UI.Guild(t,D,peers,online,classes,whole,open,known)
    if active and t and not whole then header(f,t) end
  else
    P.GroupFooter(L.gr_note)
    if t then header(f,t) listings(f,t) else D.empty(f,L.gr_noGoals) end
  end
  local rows,last={}
  local mine=active and select(3,ns.Guild.Info()).search or {}
  if active then
    rows[1]=function(row)
      local n=0
      for _,p in pairs(peers) do if p.search then n=n+1 end end
      if whole then D.fill(row,0,0,260,41,skin.COLOR.activeFill) end
      D.text(row,6,12,220,L.gg_who,"Bold")
      D.text(row,232,11,24,n,"Strong",D.green,"RIGHT")
      row:SetScript("OnClick",function() whole=true UI.Refresh() end)
    end
  end
  for _,v in ipairs(goals) do
    local section
    if last~=v.section then
      last=v.section
      section=({L.gr_ach,L.gr_hard,L.kind_world})[last]
    end
    if section then
      rows[#rows+1]=function(row) D.text(row,6,15,254,section,"Strong",D.gold) end
    end
    rows[#rows+1]=function(row)
      local m=v.m
      local count=guild and ns.Guild.Count(m.id,peers) or counts[v.key]
      if v==t and not (active and whole) then D.fill(row,0,0,260,41,skin.COLOR.activeFill) end
      D.fill(row,6,6,30,30,nil,ns.MountIcon(m.id) or 134400)
      D.text(row,43,3,190,title(v),"Bold")
      D.text(row,43,20,190,P.Safe(ns.Shown(m,"mount")),"Body",D.purple)
      if count then D.text(row,232,11,24,count,"Strong",D.green,"RIGHT") end
      if mine[m.id] then D.fill(row,0,0,3,41,D.gold) end
      row:SetScript("OnClick",function() selected,whole,blocked=v.key,false,false UI.Refresh() end)
    end
  end
  D.list(f,"goals",5,32,260,418,42,rows)
end
