local addon,ns=...
local UI=ns.UI
local S,P=UI.state,UI.private
local L=P.L
local selected,guild,results,query,blocked,wait=nil,false,{}
local function public(v)
  if issecretvalue and issecretvalue(v) then return nil end   -- nil, not nothing: type(public(x)) needs a value
  return v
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

-- Where a mount is, for a line of text. An achievement of several raids is written shortly in the catalogue ("MSV / HoF"):
-- the raids get the names of the game. Sorts of dungeons ("WotLK Heroic Dungeons") are no place to go to: nothing.
local function place(m)
  if not m.ach then return P.Safe(ns.Shown(m,"place") or "") end
  local names,out={},{}
  for _,i in ipairs((ns.GetDB().journal or {}).instances or {}) do names[i.id]=i.name end
  for part in tostring(m.place or ""):gmatch("[^/]+") do
    part=part:match("^%s*(.-)%s*$")
    local ids=RAIDS[part]
    for _,id in ipairs(type(ids)=="table" and ids or {ids}) do out[#out+1]=names[id] end
    if not ids then
      local label=ns.Shown({place=part},"place")
      if label==part then
        label=nil
        for _,row in ipairs(ns.CATALOG.items) do if row.place==part and not row.ach then label=part break end end
      end
      out[#out+1]=label
    end
  end
  return P.Safe(table.concat(out,", "))
end

-- Instance maps where the achievement still has open parts: {[map]=how many, known={[map]=true}}; nil - nothing known.
function ns.AchievementMaps(ach)
  local parts=ns.ACH_MAPS and ns.ACH_MAPS[ach]
  if not parts or not GetAchievementNumCriteria then return end
  local out,any={known={}},false
  for _,map in pairs(parts) do out.known[map]=true end
  for i=1,public(GetAchievementNumCriteria(ach)) or 0 do
    local _,_,done,_,_,_,_,part=GetAchievementCriteriaInfo(ach,i)
    local map=parts[public(part) or 0]
    if map and public(done)==false then
      out[map]=(out[map] or 0)+1
      any=true
    end
  end
  return any and out or nil
end

-- The one raid whose achievement is split by size: 10 and 25 players, normal and heroic.
local SIZE={[4602]={3,5},[4603]={4,6}}

-- Rares that appear in one of several places: a group watches them all. {[mount]=places}
local spread
local function Spread(id)
  if not spread then
    local n={}
    spread={}
    for _,list in pairs(ns.RARE_ROUTES or {}) do
      for _,r in ipairs(list) do
        if not r.faction then n[r.mount]=(n[r.mount] or 0)+#r.spawns/2 end
      end
    end
    for mount,places in pairs(n) do spread[mount]=places>=3 and places or nil end
    spread[400]=nil   -- Dormus: the figurine takes away only the one who clicks it
  end
  return spread[id]
end

-- Section 4 - such rares. guild with the setting guildOld: also the drops of old raids and dungeons (section 5),
-- which are quicker alone.
function ns.GroupGoals(c,guild)
  local db,data=ns.GetDB(),MountSheetSyncSheet or {}
  local got,off,side,maps,out={},{},{},{},{}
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
  -- "Show" on Left is about that list only: a kind hidden there still has its goals and its lockouts here.
  local items={}
  for _,list in ipairs({c.r.items or {},c.r.skipped or {},c.r.early or {}}) do
    -- a hidden kind lies there as it is: not to be had now (ns.IsClosed) is not to be had here either
    for _,e in ipairs(list) do if e.done or not ns.IsClosed(e.item,c.r.level) then items[#items+1]=e end end
  end
  for _,e in ipairs(items) do
    local m=e.item
    if m.im and m.sep and (e.done or e.killed and e.killed.M) then locked[m.im]=true end
  end
  for _,m in ipairs(c.r.marked or {}) do if m.im and m.sep then locked[m.im]=true end end   -- killed, says the companion's list
  for _,m in ipairs(c.r.off or {}) do if m.id then off[m.id]=true end end   -- for the achievements: the rows themselves are not in items
  -- A mount already promised to the guild stays listed whatever the settings are now: otherwise it could not be taken back.
  local mine=guild and ns.Guild and ns.Guild.Current() or {}
  local goals,search=mine.goals or {},mine.search or {}
  local function add(m,section,place,raid)
    if m.got or section==2 and locked[m.im] or not (ns.Wanted(m) or goals[m.id] or search[m.id]) then return end
    if m.id and C_MountJournal and C_MountJournal.GetMountInfoByID then
      local collected=select(11,C_MountJournal.GetMountInfoByID(m.id))
      if public(collected) then return end
    end
    local f=m.faction or side[m.id]
    if not m.id or got[m.id] or section==1 and off[m.id] or ns.IsNotFarmed(hidden,m) or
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
    if section==2 and not (i.currentRaid and contains(m.d,16)) or section==5 and i.currentRaid then return end
    local gate=inst and ns.AccessCheck(inst)
    if gate and gate.open~=nil then
      if not c.current and not (ns.ACCESS[inst] or {}).account then
        if not (((db.personalAccess or {})[key] or {})[inst] or ns.HasBeen(ns.CharInfo(key),inst)) then return end
      elseif not gate.open then return end
    end
    local map=m.im or i.map
    local todo=section==1 and ns.AchievementMaps(m.ach)
    -- One raid of several: nothing left there, nothing to look for.
    if todo and (raid or m.place~=place) and map and todo.known[map] and not todo[map] then return end
    -- One achievement gives both mounts (Glory of the Ulduar Raider): one card, not two that look the same.
    if section==1 and m.group=="raid" then
      for _,v in ipairs(out) do
        if v.m.ach==m.ach and v.key:match(":(.*)$")==tostring(raid or place or "") then
          v.also=m
          return
        end
      end
    end
    out[#out+1]={m=m,section=section,map=map,d=section==2 and {16} or m.d or SIZE[m.ach],todo=todo or nil,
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
    for _,e in ipairs(items) do
      if not e.done and not e.againAt and e.item.kind==kind and e.item.src~="reward" then add(e.item,n+1) end
    end
  end
  for _,kind in ipairs({"rare","raid","dungeon"}) do
    for _,e in ipairs(kind~="rare" and not guild and {} or items) do
      local id=e.item.id
      if not e.done and not e.againAt and e.item.kind==kind and e.item.src~="reward" then
        if kind=="rare" then
          if Spread(id) then add(e.item,4) end
        elseif db.guildOld or goals[id] or search[id] then add(e.item,5) end
      end
    end
  end
  return out
end

-- The game's finder sections by instance map. A thousand of calls, so once; again when the game says they changed.
local index
local function sections()
  if index then return index end
  local a=C_LFGList
  local made,any={maps={},ids={},plus={}},false
  for _,cat in ipairs(a and public(a.GetAvailableCategories(0)) or {}) do
    if public(cat) then
      for _,id in ipairs(public(a.GetAvailableActivities(cat,nil,0)) or {}) do
        local v=public(id) and public(a.GetActivityInfoTable(id))
        if v then
          local e={id=id,cat=cat,map=public(v.mapID),diff=public(v.difficultyID),max=public(v.maxNumPlayers),
            name=public(v.fullName),plus=public(v.isMythicPlusActivity)}
          made.ids[id],any=e,true
          if e.map then
            made.maps[e.map]=made.maps[e.map] or {}
            table.insert(made.maps[e.map],e)
          end
        end
      end
    end
  end
  if any then
    local season=((Enum or {}).LFGListFilter or {}).CurrentSeason
    for _,id in ipairs(season and public(a.GetAvailableActivities(2,nil,season)) or {}) do
      local e=made.ids[public(id) or 0]
      if e and e.plus then table.insert(made.plus,e) end
    end
    index=made
  end
  return made
end

local CUSTOM={cat=6,activity=16}   -- "Custom": players gather for rares there, the finder has no section of its own
local WANT={Heroic=2,Mythic=23}   -- "… Heroic Dungeons" and "… Mythic Dungeons" of the catalogue
--- Finder sections of a goal: category, {ids}, {[id]=section}; nil - the finder has none.
function ns.Activities(t)
  local all=sections()
  local list={}
  if t.goals then
    local ids,by={},{}
    for _,v in ipairs(t.goals) do
      local cat,_,own=ns.Activities(v)
      v.cat=cat
      for id,e in pairs(cat==3 and own or {}) do
        if not by[id] then ids[#ids+1],by[id]=id,e end
      end
    end
    table.sort(ids)
    if #ids>0 then return 3,ids,by end
    return
  end
  local function take(map)
    local want=t.m and t.m.group=="dungeon" and WANT[tostring(t.m.place):match("(%a+) Dungeons") or ""]
    for _,e in ipairs(all.maps[map] or {}) do
      local fits
      if t.d and #t.d>0 then fits=contains(t.d,e.diff)
      elseif want then fits=e.diff==want
      else fits=e.diff~=7 and e.diff~=17 and e.diff~=8 and not e.plus end
      if fits then list[#list+1]=e end
    end
  end
  local world=t.m and t.m.kind=="world" and ns.WORLD_FINDER and all.ids[ns.WORLD_FINDER[t.m.je] or 0]
  if world then list[1]=world
  elseif t.section==4 then list[1]=all.ids[CUSTOM.activity]
  elseif t.m and t.m.group=="mplus" then list=all.plus
  elseif t.map then take(t.map)
  elseif t.todo then
    for map in pairs(t.todo) do if map~="known" then take(map) end end
  else   -- the open parts are not known yet: every place of the achievement
    local seen={}
    for _,map in pairs(t.m and ns.ACH_MAPS and ns.ACH_MAPS[t.m.ach] or {}) do
      if not seen[map] then seen[map]=true take(map) end
    end
  end
  if #list==0 then return end
  table.sort(list,function(x,y) return x.id<y.id end)
  local cat,ids,by=list[1].cat,{},{}
  for _,e in ipairs(list) do
    if e.cat==cat and not by[e.id] then ids[#ids+1],by[e.id]=e.id,e end
  end
  return cat,ids,by
end

-- Answers to an application, in the game's own words (LFGListSearchEntry_Update).
local ENDED={cancelled="LFG_LIST_APP_CANCELLED",failed="LFG_LIST_APP_CANCELLED",declined="LFG_LIST_APP_DECLINED",declined_delisted="LFG_LIST_APP_DECLINED",
  declined_full="LFG_LIST_APP_FULL",timedout="LFG_LIST_APP_TIMED_OUT",invitedeclined="LFG_LIST_APP_INVITE_DECLINED"}
local RED={1,.35,.3}
local GOOD={invited="LFG_LIST_APP_INVITED",inviteaccepted="LFG_LIST_APP_INVITE_ACCEPTED"}
local hooked
local function finder()
  if InCombatLockdown and InCombatLockdown() then return ns.Print(L.gr_combat) end
  if C_LFGInfo and C_LFGInfo.CanPlayerUseGroupFinder then
    local ok,can,why=pcall(C_LFGInfo.CanPlayerUseGroupFinder)
    if not ok or public(can)==false then return ns.Print(ok and public(why) or L.gr_manual) end
  end
  pcall(PVEFrame_ShowFrame or PVEFrame_ToggleFrame,"GroupFinderFrame",LFGListPVEStub)
  if not (PVEFrame and PVEFrame:IsShown()) then return ns.Print(L.gr_manual) end
  -- Our window sits one layer above the game's panels, so theirs would open behind it.
  if not hooked then
    hooked=true
    PVEFrame:HookScript("OnHide",function()
      S.frame:SetFrameStrata("HIGH")
      if S.groupTitle then S.groupTitle:Hide() end
    end)
  end
  S.frame:SetFrameStrata("MEDIUM")
  PVEFrame:Raise()
  return true
end
local searchWay="SearchClick"   -- how the last search was started: its refusal may come later
local activeAction,updated,searching,quiet,asked
-- What the game has refused: remembered until a new build of the game or a new version of the addon.
local function build() return tostring((select(2,GetBuildInfo()))).."/"..tostring(ns.VERSION) end
local function refused(k) return (ns.GetDB().groupBlocked or {})[k]==build() end
local function hotkey() return GetBindingKey and GetBindingKey("TOGGLEGROUPFINDER") or "I" end
local function closeFinder()
  if PVEFrame and PVEFrame:IsShown() and not (InCombatLockdown and InCombatLockdown()) then pcall(HideUIPanel,PVEFrame) end
end
local helping   -- the page "Help": what the others need
local opened   -- what "All players" shows or showed last: the card or all of them
local openedAs   -- the choice it was made for: "Guild" shares it and may have changed it since
local whole=true   -- the common list instead of one card: all searches of the guild, all raids of the finder
local revealed=0   -- grows when a card is opened from the page on the right
local counts,sentAt={},0
local counted={}   -- when: a number five minutes old says nothing any more
-- One of our searches is over (or never left): the next answers are not ours.
local function settled() searching=searching and searching>1 and searching-1 or nil end
local function unsent() query=nil settled() end
local function action(key,fn,...)
  if refused(key) then
    blocked=true
    if key:find("^Search") then unsent() end
    if not quiet then finder() end
    return
  end
  activeAction=key
  if key:find("^Search") then searchWay=key end
  blocked=false
  local ok,value=pcall(fn,...)
  activeAction=nil
  if not ok or blocked or public(value)==false then
    if key:find("^Search") then unsent() end
    if not quiet then finder() else blocked=false end   -- not asked for by the player: "Refresh" still works
  end
end
-- auto - "Card" or "Tab", a click on a card or a tab: the same search, but no game window and no second one within a minute.
-- Each way has its own refusal: the game refusing one of them (3.2.3, the search after the page was drawn) must not switch
-- off "Refresh" until the next version.
local function search(t,auto)
  if t.section==4 then return end   -- everything is mixed in "Custom": only a search by title finds the group (byName)
  local ok,cat,ids=pcall(ns.Activities,t)
  if not ok or not cat then return end
  -- Clicking through the cards: one request at a time and not more often than every 3 seconds, or the game refuses.
  local since=time()-sentAt
  -- "Refresh" pressed twice: the second would be refused, and the refusal would wipe the answer to the first (up to 10 seconds: it may never come).
  if not auto and searching and since<10 and query==t.key then return end
  if auto and (query==t.key and updated and time()-updated<60 or since<3 or searching and since<10 or PVEFrame and PVEFrame:IsShown()
     or refused("Search"..auto)) then return end
  results,query,updated,wait={},t.key,nil,nil
  searching=math.min((searching or 0)+1,3)
  asked,quiet,sentAt=t,auto,time()
  action("Search"..(auto or "Click"),C_LFGList.Search,cat,0,0,nil,false,nil,ids)
  quiet=nil
end
local function event(_,e,name,what)
  if e=="LFG_LIST_AVAILABILITY_UPDATE" then index=nil return UI.RequestRefresh() end
  if e:find("^ADDON_") then
    if public(name)~=addon then return end
    local key=activeAction
    -- The player's own "Start Group" in a window we have opened: it has to be opened by the player.
    if not key and type(public(what))=="string" and what:match("SetEntryTitle") then
      closeFinder()
      return ns.Print(string.format(L.gr_reopen,hotkey()))
    end
    if not key and type(public(what))=="string" then
      key=what:match("ApplyToGroup") or what:match("CreateListing") or what:match("Search") and searchWay
      if what:match("ClearCreationTextFields") then key="CreateListing" end
    end
    if key then
      if not activeAction then   -- the refusal came after the call: what action() does for one at once
        if key:find("^Search") then unsent() end
        if key~="SearchCard" and key~="SearchTab" then finder() end
      end
      local db=ns.GetDB()
      db.groupBlocked=db.groupBlocked or {}
      db.groupBlocked[key]=build()
      blocked=true
      UI.RequestRefresh()
    end
  elseif query then
    -- The game's own window uses the same search and the same events: take only the answer to ours.
    local answer=e=="LFG_LIST_SEARCH_RESULTS_RECEIVED" or e=="LFG_LIST_SEARCH_FAILED"
    if answer and not searching then return end
    if answer then settled() end
    if e=="LFG_LIST_SEARCH_RESULTS_RECEIVED" then
      local ok,_,list=pcall(C_LFGList.GetFilteredSearchResults)
      results=ok and public(list) or {}
      updated,wait=time(),nil   -- the refusal was of an earlier one
    elseif e=="LFG_LIST_SEARCH_FAILED" then
      -- Two were on their way: the answer to the other one is still to come.
      if not searching then results,query={},nil end
      if public(name)=="throttled" then wait=true else blocked=true end
    end
    -- A listed group has changed. In a busy finder this comes many times a second, and every redraw reads all the groups
    -- again: once a second is enough. The two guild pages show no groups; coming back from them draws anew anyway.
    if e~="LFG_LIST_SEARCH_RESULT_UPDATED" then UI.RequestRefresh()
    elseif not guild and not helping then UI.RefreshSoon() end
  end
end

-- Each recycled ScrollBox row owns its regions, as does the static header.
local function mounts(v)
  local str=P.Safe(ns.Shown(v.m,"mount"))
  return v.also and str..", "..P.Safe(ns.Shown(v.also,"mount")) or str
end
-- What an achievement still asks for: {{name, ach - the achievement of this part}}, done, total.
local function parts(t)
  local left,done,ach={},0,t.m.ach
  local total=ach and GetAchievementNumCriteria and public(GetAchievementNumCriteria(ach)) or 0
  local maps=ns.ACH_MAPS and ns.ACH_MAPS[ach]
  for i=1,total do
    local name,kind,yes,_,_,_,_,part=GetAchievementCriteriaInfo(ach,i)
    name,part=public(name),public(part)
    local map=maps and maps[part or 0]
    if public(yes) then done=done+1
    elseif public(yes)==false and type(name)=="string" and name~="" and (not t.raid or not map or map==t.map) then
      left[#left+1]={name=P.Safe(name),ach=public(kind)==8 and part or nil}
    end
  end
  return left,done,total
end
local skin=P.Skin
local D={gold={1,.82,.29},purple={.79,.61,1},green={.36,.91,.53}}
-- The pages are drawn for a panel of 846; what the window has on top goes to the list on the left (A) and the page (B).
D.A,D.B=0,0
function D.fit()
  local more=math.max(0,math.min(190,(S.fullWidth or 0)-870))
  D.A=math.floor(more/3)
  D.B=more-D.A
end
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
  if f==S.group and x>=284 then x=x+D.A end   -- everything right of the line moves with it
  v:SetPoint("TOPLEFT",f,"TOPLEFT",x,-y)
  v:Show()
  return v
end
function D.text(f,x,y,w,str,font,color,align,h)
  font="MSSFont"..(font or "Name")
  local v=widget(f,font..tostring(color),x,y,function(p) return p:CreateFontString(nil,"OVERLAY",font) end)
  v:SetSize(w,h or 18)
  v:SetJustifyH(align or "LEFT")
  v:SetJustifyV("MIDDLE")
  v:SetWordWrap(false)
  str=tostring(str)
  v:SetText(str)
  if font=="MSSFontTitle" or font=="MSSFontBold" or font=="MSSFontStrong" then
    -- Keep whole words in long localized objective names.
    while v:GetUnboundedStringWidth()>w do   -- the plain width is of the text already cut
      local prefix=str:match("^(.*)%s+%S+$")
      if not prefix then break end
      str=prefix.."…"
      v:SetText(str)
    end
  end
  if color then v:SetTextColor(unpack(color)) end
  return v
end
-- Text over several lines, from the top.
function D.para(f,x,y,w,h,str,font,color)
  local v=D.text(f,x,y,w,"",font,color,nil,h)
  v:SetWordWrap(true)
  v:SetJustifyV("TOP")
  v:SetText(str)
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
    if style=="sent" or style=="chip" then return skin.Chip(p,22) end
    if style=="pick" then
      local v=skin.Secondary(p,w,24)
      local mark=v:CreateTexture(nil,"ARTWORK")
      mark:SetTexture(skin.ARROW)
      mark:SetSize(12,12)
      mark:SetPoint("RIGHT",-7,0)
      local label=v:GetFontString()
      label:ClearAllPoints()
      label:SetPoint("LEFT",8,0)
      label:SetPoint("RIGHT",-22,0)
      label:SetWordWrap(false)
      return v
    end
    return (style=="main" and skin.Button or skin.Secondary)(p,w,24)
  end)
  b:SetSize(w,style=="tab" and 30 or 24)
  if style=="tab" then D.text(f,x,y+6,w,str,"Strong",active and D.gold or skin.COLOR.control,"CENTER")
  else b:SetText(str) end
  if style=="sent" or style=="chip" then skin.ChipState(b,style=="sent" or active) end
  b:SetScript("OnClick",fn)
  b:EnableMouse(fn~=nil)
  b:SetAlpha((fn or style=="sent") and 1 or .45)
  return b
end
-- Text that opens something; tip(tooltip) fills the tooltip.
function D.link(f,x,y,w,str,fn,tip,color)
  local b=widget(f,"link",x,y,function(p)
    local v=CreateFrame("Button",nil,p)
    v.label=v:CreateFontString(nil,"OVERLAY","MSSFontName")
    v.label:SetAllPoints()
    v.label:SetJustifyH("LEFT")
    v.label:SetWordWrap(false)
    v:SetScript("OnLeave",function(self)
      self.label:SetTextColor(unpack(self.color))
      GameTooltip:Hide()
    end)
    return v
  end)
  b.color=color or D.gold
  b:SetSize(w,18)
  b.label:SetText(str)
  b.label:SetTextColor(unpack(b.color))
  b:SetScript("OnClick",fn)
  b:SetScript("OnEnter",function(self)
    self.label:SetTextColor(1,1,1)
    GameTooltip:SetOwner(self,"ANCHOR_RIGHT")
    tip(GameTooltip)
    GameTooltip:Show()
  end)
  return b
end
-- "What is left to do" in two columns from y down, at most max lines; a click opens that part in the game's window.
local function todo(f,t,y,max)
  local left=parts(t)
  local function open(id) return function() P.ShowAchievement(id or t.m.ach) end end
  D.button(f,650+D.B,y-4,176,L.gr_openach,open())
  if #left==0 then return y+30 end
  D.text(f,300,y,340+D.B,L.gr_todo.." ("..#left..")","Strong",D.gold)
  local shown=#left>max and max-1 or #left
  local rows=math.ceil(math.min(#left,max)/2)
  if max>6 and #left<=9 then rows=#left end   -- room enough for one column with whole names
  local wide=rows==#left and rows>1 or #left==1
  for i=1,shown+(shown<#left and 1 or 0) do
    local e=i<=shown and left[i]
    local col,row=math.floor((i-1)/rows),(i-1)%rows
    D.link(f,300+col*(266+math.floor(D.B/2)),y+26+row*20,wide and 520+D.B or 256+math.floor(D.B/2),"- "..(e and e.name or string.format(L.gr_more,#left-shown)),open(e and e.ach),function(tip)
      if e then
        tip:SetText(e.name)
        local about=e.ach and GetAchievementInfo and public(select(8,GetAchievementInfo(e.ach)))
        if about and about~="" then tip:AddLine(P.Safe(about),1,1,1,true) end
      else
        tip:SetText(L.gr_todo)
        for n=shown+1,#left do tip:AddLine(left[n].name,1,1,1) end
      end
      tip:AddLine(L.gr_openhint,.6,.6,.6)
    end,skin.COLOR.text)
  end
  return y+26+rows*20+10
end
D.todo=todo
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
-- The tooltip stands to the left of the row, as in the other tabs: it does not cover the list.
local function rowTip(row)
  if not row._tip then return end
  GameTooltip:SetOwner(row,"ANCHOR_NONE")
  GameTooltip:SetPoint("RIGHT",row,"LEFT",-8,0)
  row._tip(GameTooltip)
  GameTooltip:Show()
end
local function hideTip() GameTooltip:Hide() end
-- what - whose rows these are: another list begins from its top (or from its chosen row, at), the same one stays where it was.
function D.list(f,key,x,y,w,h,extent,rows,what,at)
  local holder=widget(f,key,x,y,function(p)
    local frame=CreateFrame("Frame",nil,p)
    frame.box=P.GroupList(frame,extent,function(row,paint)
      reset(row)
      if not row._glow then
        row._glow=row:CreateTexture(nil,"HIGHLIGHT")
        row._glow:SetAllPoints()
        row._glow:SetColorTexture(1,1,1,.08)
        row:SetScript("OnEnter",rowTip)
        row:SetScript("OnLeave",hideTip)
      end
      row:SetHeight(extent)
      row:SetScript("OnClick",nil)
      row._tip=nil
      paint(row)
      row._glow:SetShown(row._tip~=nil or row:GetScript("OnClick")~=nil)
    end)
    frame.box:SetAllPoints()
    return frame
  end)
  holder:SetSize(w,h)
  holder.box:SetDataProvider(CreateDataProvider(rows),ScrollBoxConstants.RetainScrollPosition)
  if holder._what~=what then
    holder._what=what
    holder.box:ScrollToBegin()
    if at and at*extent>h then
      holder.box:ScrollToElementDataIndex(at,ScrollBoxConstants.AlignCenter)
    end
  end
  return holder
end
function D.empty(f,str,y)
  D.text(f,294,y or 218,530+D.B,str,"Dim",nil,"CENTER")
end
-- Groups of the last answer still listed: { {id, info, ids}, … }; then those of the given finder sections, with the section.
function ns.GroupRead(list)
  local out={}
  for _,rid in ipairs(list) do
    local ok,v=false,nil
    if public(rid) then ok,v=pcall(C_LFGList.GetSearchResultInfo,rid) end
    v=ok and public(v)
    if v and public(v.isDelisted)==false then
      local ids={}
      for _,id in ipairs(public(v.activityIDs) or {}) do ids[#ids+1]=public(id) end
      out[#out+1]={id=rid,info=v,ids=ids}
    end
  end
  return out
end
function ns.GroupResults(read,by)
  local out={}
  for _,r in ipairs(read) do
    for _,id in ipairs(r.ids) do
      if by[id] then out[#out+1]={id=r.id,info=r.info,section=by[id]} break end
    end
  end
  return out
end
local WORLDWIDE={[265]="TLPD"}
local function title(v)
  return P.Safe(v.raid or ns.Shown(v.m,"boss") or v.m.place or "-")
end
-- The search above the list on the left. Its box is not one of the pooled widgets: those are hidden at every redraw, and
-- the box would lose the keyboard at each letter.
local filter,first=""
local function filterBox(f)
  local box=S.groupSearch
  if not box then
    box=skin.EditBox(f,250,24)
    box:SetTextInsets(8,24,0,0)
    local hint=box:CreateFontString(nil,"ARTWORK","MSSFontDim")
    hint:SetPoint("LEFT",8,0)
    hint:SetPoint("RIGHT",-24,0)
    hint:SetJustifyH("LEFT")
    hint:SetWordWrap(false)
    local clear=CreateFrame("Button",nil,box)
    clear:SetSize(22,22)
    clear:SetPoint("RIGHT",-1,0)
    local x=clear:CreateFontString(nil,"ARTWORK","MSSFontName")
    x:SetPoint("CENTER")
    x:SetText("x")
    clear:SetScript("OnClick",function() box.empty() end)
    clear:Hide()
    box.hint,box.clear=hint,clear
    local function changed()
      local str=box:GetText() or ""
      hint:SetShown(str=="")
      clear:SetShown(str~="")
      if ns.Norm(str)~=filter then
        filter=ns.Norm(str)
        UI.RequestRefresh()
      end
    end
    box:SetScript("OnTextChanged",changed)
    -- The game tells of a changed text later, and not at all while the box is hidden: here at once.
    function box.empty()
      box:SetText("")
      box:ClearFocus()
      changed()
    end
    box:SetScript("OnEscapePressed",box.empty)
    -- Enter is a key press: the game allows a search for groups on it, as on a click.
    box:SetScript("OnEnterPressed",function(self)
      self:ClearFocus()
      changed()
      if S.refreshQueued then UI.Refresh() end   -- typed and entered at once: the list is still the old one
      if filter~="" and first then first() end
    end)
    S.groupSearch=box
  end
  box.hint:SetText(L.gr_search)
  box:SetWidth(250+D.A)
  box:ClearAllPoints()
  box:SetPoint("TOPLEFT",f,"TOPLEFT",8,-35)
  box:Show()
end
-- Every word has to be there: in the names on the card or in the English ones.
local function fits(v)
  if filter=="" then return true end
  local en=ns.CATALOG.names.en or {}
  local m,str=v.m,{ns.Norm(v.raid or ""),ns.Norm(v.places or "")}
  for _,item in ipairs({v.m,v.also}) do
    for _,k in ipairs({"mount","boss","place"}) do
      str[#str+1]=ns.Norm(ns.Shown(item,k) or "")
      if item[k] then str[#str+1]=ns.Norm(item[k]) str[#str+1]=ns.Norm(en[item[k]] or "") end
    end
  end
  str[#str+1]=ns.Norm(WORLDWIDE[m.id] or "")
  local all=table.concat(str,"|")
  for word in filter:gmatch("%S+") do
    if not all:find(word,1,true) then return false end
  end
  return true
end
local function length(s) return select(2,s:gsub("[^\128-\191]","")) end
-- What to look for: the name in the player's language and the one the whole world writes.
local function words(m)
  local function plain(s)
    s=tostring(s):gsub("%s+/.*$",""):gsub("%s+%S*%s*%d+$","")
    while length(s)>26 and s:find("%s") do s=s:gsub("%s*%S*$","") end   -- whole words that fit after "MSS: "
    return s
  end
  local own=plain(ns.Shown(m,"boss"))
  local other=WORLDWIDE[m.id] or plain((ns.CATALOG.names.en or {})[m.boss] or own)
  return own,other~=own and other or nil
end
-- The title of a listing: 31 letters at most, only the player can put it into the game's field.
local function listingTitle(t)
  if t.section==4 then   -- found by title only: the same words "Find by title" offers
    local own,other=words(t.m)
    local both=other and "MSS: "..own.." "..other
    return both and length(both)<=31 and both or "MSS: "..own
  end
  local str="MSS: "..(ns.Shown(t.m,"boss") or t.m.place or "")
  local out,n="",0
  for c in str:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
    if n==31 then break end
    out,n=out..c,n+1
  end
  return out
end
-- hint - where to paste the text; other - a second name to try instead, with a button.
local function titleWindow(text,hint,other)
  local f=S.groupTitle
  if not f then
    f=skin.Window("MountSheetSyncGroupTitle",420,112,"DIALOG")
    f.titleText:SetText("Mount Sheet Sync")
    f.hint=f:CreateFontString(nil,"OVERLAY","MSSFontSmall")
    f.hint:SetPoint("TOPLEFT",18,-40)
    f.hint:SetWidth(384)
    f.hint:SetJustifyH("LEFT")
    local box=CreateFrame("EditBox",nil,f)
    box:SetPoint("TOPLEFT",18,-74)
    box:SetSize(384,22)
    box:SetFontObject(MSSFontName)
    box:SetAutoFocus(false)
    box:SetScript("OnEscapePressed",function() f:Hide() end)
    box:SetScript("OnMouseUp",function(self) self:HighlightText() end)
    box:SetScript("OnTextChanged",function(self,user)
      if user then self:SetText(f.text) self:HighlightText() end
    end)
    f.box=box
    f.swap=skin.Secondary(f,150,22)
    f.swap:SetPoint("TOPRIGHT",-18,-74)
    f.swap:SetScript("OnClick",function() f.show(f.other,f.text) end)
    function f.show(now,second)
      f.text,f.other=now,second
      f.swap:SetShown(second~=nil)
      f.swap:SetText(second or "")
      box:SetWidth(second and 226 or 384)
      box:SetText(now)
      box:SetFocus()
      box:HighlightText()
    end
    S.groupTitle=f
  end
  f.hint:SetText(hint)
  f:ClearAllPoints()
  f:SetPoint("TOP",PVEFrame,"BOTTOM",0,-4)
  f:Show()
  f.show(text,other)
end
local function customName()
  local ok,v=pcall(C_LFGList.GetLfgCategoryInfo,CUSTOM.cat)
  return ok and public(v) and public(v.name) or "Custom"
end
-- The game's own search in "Custom": an addon can neither type the words nor read the titles.
local function byName(t)
  if not finder() then return end
  local frame=LFGListFrame
  if not refused("SearchClick") then
    activeAction="SearchClick"
    local ok,why=pcall(function()
      LFGListCategorySelection_SelectCategory(frame.CategorySelection,CUSTOM.cat,0)
      LFGListCategorySelection_StartFindGroup(frame.CategorySelection)
    end)
    S.finderError=not ok and why or nil   -- /mss test shows it
    activeAction=nil
  end
  local own,other=words(t.m)
  titleWindow(own,string.format(L.gr_pasteword,customName()),other)
end
-- Where the game writes the title itself (no authenticator, mythic+), its form does it with SetEntryTitle, a call closed to
-- addons. Even the window opened by an addon spoils the player's own click there, so nothing of it may be touched.
local function byGame(e,info)
  if public(info.isMythicPlusActivity) then return true end
  local got,locked=pcall(IsActivityLockedForCustomText or function() end,e.cat,e.id)
  return got and public(locked) and true or false
end
-- What to press in the game's window, in its own words.
local function steps(e,info)
  closeFinder()
  if S.groupTitle then S.groupTitle:Hide() end
  local f=S.groupSteps
  if not f then
    f=skin.Window("MountSheetSyncGroupSteps",460,190,"DIALOG")
    f.titleText:SetText(L.gr_create)
    f.text=f:CreateFontString(nil,"OVERLAY","MSSFontName")
    f.text:SetPoint("TOPLEFT",18,-42)
    f.text:SetWidth(424)
    f.text:SetJustifyH("LEFT")
    f.text:SetSpacing(4)
    f:SetPoint("CENTER",S.frame,"CENTER")
    S.groupSteps=f
  end
  local got,cat=pcall(C_LFGList.GetLfgCategoryInfo,e.cat)
  cat=got and public(cat) or {}
  local section=public(cat.name) or ""
  local filter=(Enum or {}).LFGListFilter or {}
  if public(cat.separateRecommended) and LFGListUtil_GetDecoratedCategoryName and bit then
    local own=bit.band(public(info.filters) or 0,(filter.Recommended or 0)+(filter.NotRecommended or 0))
    local ok,name=pcall(LFGListUtil_GetDecoratedCategoryName,section,own,false)
    section=ok and public(name) or section
  end
  local out={L.gr_steps,"",string.format("1. "..L.gr_step_open,hotkey(),LFGLIST_NAME or "Premade Groups"),
    string.format("2. "..L.gr_step_section,section,START_A_GROUP or "Start Group")}
  if not public(cat.autoChooseActivity) then out[#out+1]=string.format("3. "..L.gr_step_pick,e.name or "-") end
  out[#out+1]=(#out-1)..". "..L.gr_step_play
  f.text:SetText(table.concat(out,"\n"))
  f:SetHeight(math.max(150,(f.text:GetStringHeight() or 0)+62))
  f:Show()
  return "steps"
end
-- The game's own form with the right section chosen; the player pastes the title and presses its button.
local function create(t)
  if IsInGroup and IsInGroup() and UnitIsGroupLeader and not UnitIsGroupLeader("player") then
    return ns.Print(L.gr_leaderonly)
  end
  if S.groupSteps then S.groupSteps:Hide() end
  local _,ids,by=ns.Activities(t)
  local e=ids and by[ids[#ids]]
  local info=e and public(C_LFGList.GetActivityInfoTable(e.id))
  if info and C_LFGList.HasActiveEntryInfo and public(C_LFGList.HasActiveEntryInfo()) then ns.Print(L.gr_already) info=nil end
  if not info then finder() return end
  if byGame(e,info) or refused("CreateListing") then return steps(e,info) end
  if not finder() then return end
  local frame=LFGListFrame
  activeAction="CreateListing"
  local ok,why=pcall(function()
    LFGListEntryCreation_Show(frame.EntryCreation,frame.baseFilters,e.cat,public(info.filters) or 0)
    LFGListEntryCreation_Select(frame.EntryCreation,public(info.filters) or 0,e.cat,public(info.groupFinderActivityGroupID),e.id)
  end)
  S.finderError=not ok and why or nil
  activeAction=nil
  if not ok or refused("CreateListing") then
    pcall(function() LFGListFrame_SetActivePanel(frame,frame.CategorySelection) end)
    return steps(e,info)
  end
  titleWindow(listingTitle(t),L.gr_paste)
end

-- No groups on the right: what to do next, and what the achievement still asks for.
local function criteria(f,t,str)
  local ach=t.m and t.m.ach
  local y=ach and 142 or 200
  D.empty(f,str,y)
  if t.m and IsInGuild and public(IsInGuild()) then
    D.button(f,454+math.floor(D.B/2),y+26,210,L.gr_askguild,function() guild,whole=true,false UI.Refresh() end)
  end
  if ach then todo(f,t,y+66,18) end
end
-- A rare: how such groups are found, how many places to watch and what is known about it.
local function rare(f,t)
  local function para(y,h,str,font)
    D.para(f,300,y,520+D.B,h,str,font)
  end
  para(116,54,string.format(L.gr_rare,customName()))
  D.button(f,300,176,180,L.gr_byname,function() byName(t) end,"main")
  D.button(f,490,176,150,L.gr_create,function() create(t) end)
  if IsInGuild and public(IsInGuild()) then
    D.button(f,650,176,176,L.gr_askguild,function() guild,whole=true,false UI.Refresh() end)
  end
  D.fill(f,296,216,530+D.B,1)
  D.text(f,300,230,520+D.B,string.format(L.gr_spread,Spread(t.m.id) or 0),"Strong",D.gold)
  local tip=ns.FarmTip(t.m.id)
  if tip then para(254,90,P.Safe(tip)) end
end
local function listings(f,t)
  if t.section==4 then return rare(f,t) end
  local a=C_LFGList
  local ok,cat,_,by=pcall(ns.Activities,t)
  if not ok or not cat then
    if t.m then criteria(f,t,L.gr_none) else D.empty(f,L.gr_none) end
    D.button(f,666+D.B,54,160,L.gr_open,finder,"main")
    return
  end
  D.button(f,(t.m and 588 or 721)+D.B,54,105,L.gr_refresh,function()
    search(t)
    UI.Refresh()
  end,"main")
  if t.m then D.button(f,701+D.B,54,125,L.gr_create,function() create(t) end) end
  local wide=math.floor(D.B*.7)   -- the title gets most of the room, the leader the rest
  for i,key in ipairs({"gr_head","gr_leader","gr_size","gr_age"}) do
    D.text(f,({303,507+wide,595+D.B,655+D.B})[i],105,({200+wide,86+D.B-wide,58,66})[i],L[key],"Bold",skin.COLOR.control)
  end
  D.fill(f,296,126,530+D.B,1)
  local rows={}
  -- The common search has this card's groups too: shown at once when the game does not let us ask again yet.
  local ours=query==t.key or query=="*" and cat==3
  if ours and updated then
    local read=ns.GroupRead(results)
    -- Groups of every card at once: the numbers on the left, again after each change of the list.
    for _,v in ipairs(t.goals or {}) do
      local _,_,own=ns.Activities(v)
      if own and v.cat==3 then counts[v.key],counted[v.key]=#ns.GroupResults(read,own),updated end   -- the rest keep the number of their own search
    end
    for n,r in ipairs(ns.GroupResults(read,by)) do
      local rid,v,section=r.id,r.info,r.section
      local _,_,status,pending=nil,nil,r.status
      if not status then _,_,status,pending=pcall(a.GetApplicationInfo,rid) end
      local unknown=not public(status) or (issecretvalue and issecretvalue(pending))
      local sent=unknown or status~="none" or public(pending)
      local name=P.Safe(public(v.censored) and CENSORED_LFG_GROUP_NAME or public(v.name) or "-")   -- as the game: a title under moderation is not shown
      local function join()
        if IsInGroup and IsInGroup() and UnitIsGroupLeader and not UnitIsGroupLeader("player") then
          return ns.Print(L.gr_joinonly)
        end
        local ok,_,tank,heal,damage=pcall(GetLFGRoles)
        if not ok or not (public(tank) or public(heal) or public(damage)) then return finder() end
        action("ApplyToGroup",a.ApplyToGroup,rid,public(tank) or false,public(heal) or false,public(damage) or false)
      end
      rows[#rows+1]=function(row)
        -- The game's own tooltip: the whole title, the comment, who is there and the bosses already killed.
        function row._tip(tip)
          local done=not S.demo and LFGListUtil_SetSearchEntryTooltip and pcall(LFGListUtil_SetSearchEntryTooltip,tip,rid)
          if done then return end
          tip:SetText(name,1,1,1,1,true)
          tip:AddLine(P.Safe(section.name or ""),.6,.6,.6)
        end
        if n%2==0 then D.fill(row,0,0,517+D.B,38,skin.COLOR.window) end
        D.text(row,7,3,198+wide,name)
        D.text(row,7,20,198+wide,P.Safe(section.name or ""),"Small")
        D.text(row,211+wide,10,84+D.B-wide,P.Safe(public(v.leaderName) or "-"),"Small")
        local size=public(v.numMembers)
        D.text(row,299+D.B,10,56,size and (size..(section.max and section.max>0 and "/"..section.max or "")) or "-")
        D.text(row,359+D.B,10,63,public(v.age) and math.floor(v.age/60).." "..L.unit_min or "-","Small")
        -- Like the game: an application that is over keeps its word and cannot be repeated on the same entry.
        local over=not unknown and (ENDED[pending or status] or ENDED[status])
        if over then D.text(row,422+D.B,12,94,_G[over] or L.gr_sent,"Small",RED,"CENTER")
        elseif not unknown then D.button(row,422+D.B,7,94,not sent and L.gr_join or GOOD[status] and _G[GOOD[status]] or L.gr_sent,not sent and join or nil,sent and "sent" or nil) end
      end
    end
    counts[t.key],counted[t.key]=#rows,updated
    D.text(f,298,428,510+D.B,string.format(L.gr_updated,date("%H:%M",updated)),"Small")
  end
  if #rows>0 then D.list(f,"results",296,128,518+D.B,292,38,rows,t.key)
  else criteria(f,t,wait and L.gr_wait or blocked and L.gr_blocked or ours and (updated and L.gr_empty or L.gr_looking) or L.gr_start) end
end
local function header(f,t)
  local m,v=t.m,t.raid
  D.fill(f,298,43,48,48,nil,ns.MountIcon(m.id) or 134400)
  local w=(guild and 300 or t.section==4 and 464 or 230)+D.B   -- up to the buttons on the right
  D.text(f,356,39,w,title(t),"Title")
  D.text(f,356,58,w,mounts(t),"Name",D.purple)
  if m.ach and GetAchievementNumCriteria then
    local left,done,total=parts(t)
    D.link(f,356,76,230+D.B,v and P.Safe(ns.Shown(m,"boss"))..": "..done.."/"..total or string.format(L.gr_done,done,total),
      function() P.ShowAchievement(m.ach) end,function(tip)
        tip:SetText(P.Safe(ns.Shown(m,"boss")))
        if #left>0 then tip:AddLine(L.gr_todo..":",1,.82,.29) end
        for i=1,math.min(#left,20) do tip:AddLine("- "..left[i].name,1,1,1) end
        tip:AddLine(L.gr_openhint,.6,.6,.6)
      end)
  elseif t.section>3 then
    local diff=P.ShortDiff(m.diff)
    D.text(f,356,76,290+D.B,place(m)..(diff~="" and " - "..diff or ""),"Small")
  end
end
-- Tooltip of a card on the left: its names whole, where it is, and what "Left" says about it.
function D.card(tip,m,name,names)
  tip:SetText(name,1,.82,0)
  tip:AddLine(names or P.Safe(ns.Shown(m,"mount") or ""),D.purple[1],D.purple[2],D.purple[3],true)
  local where,diff=place(m),m.ach and "" or P.ShortDiff(m.diff)
  if where..diff~="" then tip:AddLine(where..(where~="" and diff~="" and " - " or "")..diff,1,1,1,true) end
  if not m.ach then
    local _,p=ns.ItemAttempts(m)
    for _,line in ipairs({ns.OddsText(m,p) or "",ns.LevelText(m) or ""}) do
      if line~="" then tip:AddLine(line,1,1,1,true) end
    end
  end
  local advice=ns.FarmTip(m.id)
  if advice then tip:AddLine(P.Safe(advice),.72,.85,.72,true) end
end
P.Draw=D
D.place=place
D.reset=reset
function D.tabs(f,labels,active,choose)
  D.fill(f,2,30,832+D.A+D.B,1)
  local x=6
  for i,label in ipairs(labels) do
    local w=i==1 and 115 or 95
    D.button(f,x,0,w,label,function() choose(i) end,"tab",i==active)
    if i==active then D.fill(f,x,29,w,2,D.gold) end
    x=x+w
  end
end

function UI.Group(sel,chars)
  if not S.group then
    local f=CreateFrame("Frame",nil,S.groupParent)
    S.group=f
    f:SetAllPoints()
    f:SetScript("OnEvent",event)
    local events={"ADDON_ACTION_BLOCKED","ADDON_ACTION_FORBIDDEN","LFG_LIST_SEARCH_RESULTS_RECEIVED",
        "LFG_LIST_SEARCH_RESULT_UPDATED","LFG_LIST_APPLICATION_STATUS_UPDATED","LFG_LIST_SEARCH_FAILED","LFG_LIST_AVAILABILITY_UPDATE"}
    f:SetScript("OnShow",function()
      ns.Listen(f,unpack(events))
      -- Back within a minute: the last answer still stands (the game would not search again at once anyway).
      local since=time()-sentAt
      if since>=60 then query,searching,updated,results,counts=nil,nil,nil,{},{}
      elseif searching and since>=10 then searching=nil if not updated then query=nil end end
    end)
    f:SetScript("OnHide",function()
      for _,e in ipairs(events) do
        -- an answer on its way is still taken; the list of activities may change while the tab is closed
        if e~="LFG_LIST_AVAILABILITY_UPDATE" and not (searching and (e=="LFG_LIST_SEARCH_RESULTS_RECEIVED" or e=="LFG_LIST_SEARCH_FAILED")) then pcall(f.UnregisterEvent,f,e) end
      end
      wait,blocked=nil,false
      if S.groupSearch then S.groupSearch.empty() end   -- next time the whole list
      if S.groupTitle then S.groupTitle:Hide() end
    end)
    f:Hide()
  end
  if not S.group:IsShown() then S.group:Show() end
  local f=S.group
  D.fit()
  reset(f)
  S.groupGuild=helping and "help" or guild
  D.tabs(f,{L.gr_all,L.gr_guild,L.gh_tab},helping and 3 or guild and 2 or 1,function(i)
    guild,helping=i==2,i==3
    UI.GroupClick()
    UI.Refresh()
  end)
  if S.groupSearch then S.groupSearch:SetShown(not helping) end
  D.fill(f,284,31,1,427)
  if helping then
    ns.Guild.Sync()
    D.list(f,"goals",5,32,260+D.A,418,42,UI.GuildHelp(D,ns.Guild.People()),"help")
    return
  end
  local own
  local function key(c) return c.listKey or c.who.key~="?" and c.who.key or c.name end   -- "?": no records of it here
  for _,c in ipairs(chars) do
    if c.current then own=c end
    if not sel and not guild and key(c)==S.groupChar then sel=c end
  end
  sel=sel or own or not guild and chars[1] or nil
  -- Whose goals: the characters on the left stay with "Left". The guild sees the played one, so nobody else there.
  local pick=sel and not guild and #chars>1
  D.text(f,320,6,(pick and 338 or 506)+D.B,L.gr_scope,"Dim",nil,"RIGHT")
  if pick then
    S.groupPick=D.button(f,666+D.B,3,160,P.ClassColored(sel.name,sel.classFile),function(self)
      MenuUtil.CreateContextMenu(self,function(_,root)
        for _,c in ipairs(chars) do
          root:CreateRadio(P.ClassColored(c.name,c.classFile),function() return c==sel end,function()
            S.groupChar=not c.current and key(c) or nil
            query,updated,results,counts,wait,blocked="",nil,{},{},nil,false   -- the other one's goals: an answer still on its way is taken and not shown
            UI.Refresh()   -- no search here: see UI.GroupClick
          end)
        end
      end)
    end,"pick")
  end
  local goals=ns.GroupGoals(sel,guild)
  if guild then
    -- The guild shares mounts, not raids: an achievement of several raids is one card here.
    local one,seen={},{}
    for _,v in ipairs(goals) do
      local card=seen[v.m.id]
      if not card then
        card={m=v.m,also=v.also,section=v.section,key=v.key,map=v.map,d=v.d}
        seen[v.m.id],one[#one+1]=card,card
      elseif v.key==selected then card.key=v.key end
      card.places=(card.places or "").." "..(v.raid or "")   -- for the search: the card itself names no raid
    end
    goals=one
    -- My goals are always in sight, even those the list no longer has: or they could not be taken back.
    local s=select(3,ns.Guild.Info())
    for _,mine in ipairs(s and s.on and {s.goals or {},s.search or {}} or {}) do
      for _,v in ipairs(goals) do
        local id=v.also and v.also.id
        if id and mine[id] then mine[id],mine[v.m.id]=nil,mine[id] end
      end
      for id in pairs(mine) do
        local item=not seen[id] and ns.Guild.Item(id)
        if item then
          local card={m=item,section=item.ach and 1 or ({world=3,rare=4})[item.kind] or 5,key=id..":mine"}
          local at=#goals+1   -- to its own kind: a second heading of the same name would open at the end of the list
          while at>1 and goals[at-1].section>card.section do at=at-1 end
          seen[id]=card
          table.insert(goals,at,card)
        end
      end
    end
  end
  local t=goals[1]
  for _,v in ipairs(goals) do if v.key==selected then t=v end end
  -- One search for every raid and world boss of the list: the game looks in one category at a time.
  local every={key="*",goals=goals}
  local joint=not guild and ns.Activities(every)   -- nil: nothing of the list is in the finder's raids
  local all=whole and (guild or joint)
  if not guild then opened,openedAs=all and every or t,tostring(whole)..tostring(selected) end
  local peers,online,classes={}
  local function known(id)
    for _,v in ipairs(goals) do if v.m.id==id or v.also and v.also.id==id then return v.m,v.key end end
  end
  local function open(id)
    local _,key=known(id)
    if key then selected,whole,revealed=key,false,revealed+1 UI.Refresh() end   -- the list on the left shows where it is
  end
  local active=false
  if guild then
    ns.Guild.Sync()
    peers,online,classes=ns.Guild.People()
    active=UI.Guild(t,D,peers,online,classes,whole,open,known)
    if active and t and not whole then header(f,t) end
  else
    P.GroupFooter(L.gr_note)
    if #goals==0 then D.empty(f,L.gr_noGoals)
    elseif all then
      D.text(f,300,43,400+D.B,L.gr_everything,"Title")
      D.text(f,300,66,400+D.B,L.gr_everyhint,"Small")
      listings(f,every)
    else header(f,t) listings(f,t) end
  end
  if guild and not active then   -- the form: nothing to choose from yet
    if S.groupSearch then S.groupSearch:Hide() end
  else filterBox(f) end
  local rows,last={}
  local info=active and select(3,ns.Guild.Info()) or {}
  local mine,wanted=info.search or {},info.goals or {}
  if joint then
    rows[1]=function(row)
      if all then D.fill(row,0,0,260+D.A,41,skin.COLOR.activeFill) end
      D.text(row,6,12,220+D.A,L.gr_everything,"Bold")
      local n=query=="*" and counts[every.key]
      if n then D.text(row,232+D.A,11,24,n,"Strong",n>0 and D.green or skin.COLOR.control,"RIGHT") end
      row:SetScript("OnClick",function()
        whole=true
        search(every,"Card")
        UI.Refresh()
      end)
    end
  end
  if active then
    rows[1]=function(row)
      local n=0
      for _,p in pairs(peers) do if p.search then n=n+1 end end
      if whole then D.fill(row,0,0,260+D.A,41,skin.COLOR.activeFill) end
      D.text(row,6,12,220+D.A,L.gg_who,"Bold")
      D.text(row,232+D.A,11,24,n,"Strong",n>0 and D.green or skin.COLOR.control,"RIGHT")
      row:SetScript("OnClick",function() whole=true UI.Refresh() end)
    end
  end
  local sorted,own={},0
  for _,v in ipairs(goals) do if wanted[v.m.id] then own=own+1 sorted[own]=v end end
  for _,v in ipairs(goals) do if not wanted[v.m.id] then sorted[#sorted+1]=v end end
  local top=#rows
  local at   -- the row of the open card
  first=nil
  for i,v in ipairs(sorted) do if fits(v) then
    local section
    local group=i<=own and 0 or v.section
    if last~=group then
      last=group
      section=group==0 and L.gg_mygoals.." "..own.."/10" or ({L.gr_ach,L.gr_hard,L.kind_world,L.kind_rare,L.gr_old})[group]
    end
    if section then
      rows[#rows+1]=function(row) D.text(row,6,15,254+D.A,section,"Strong",D.gold) end
    end
    local count=active and ns.Guild.Count(v.m.id,peers) or not guild and (query=="*" and v.cat==3 or time()-(counted[v.key] or time())<300) and counts[v.key] or nil
    local function choose()
      selected,whole,blocked,wait=v.key,false,false,nil
      if not guild then search(v,"Card") end
      UI.Refresh()
    end
    first=first or choose
    if v==t and not all then at=#rows+1 end
    rows[#rows+1]=function(row)
      local m=v.m
      function row._tip(tip) D.card(tip,m,title(v),mounts(v)) end
      if v==t and not all then D.fill(row,0,0,260+D.A,41,skin.COLOR.activeFill) end
      D.fill(row,6,6,30,30,nil,ns.MountIcon(m.id) or 134400)
      D.text(row,43,3,190+D.A,title(v),"Bold")
      D.text(row,43,20,190+D.A,mounts(v),"Body",D.purple)
      if count then D.text(row,232+D.A,11,24,count,"Strong",count~=0 and D.green or skin.COLOR.control,"RIGHT") end
      if mine[m.id] then D.fill(row,0,0,3,41,D.gold) end
      row:SetScript("OnClick",choose)
    end
  end end
  if #rows==top and filter~="" then
    rows[#rows+1]=function(row) D.text(row,6,12,248+D.A,L.gr_nofind,"Dim") end
  end
  D.list(f,"goals",5,64,260+D.A,386,42,rows,tostring(guild)..revealed..filter,filter=="" and at)
end
-- The game searches for groups only on a click or a key press, never by a timer. So every click that opens this page asks
-- anew when there is no answer yet or it is over a minute old. Call it only from OnClick and before anything is drawn:
-- after drawing the page the game has refused (12.1.7). So the first opening only shows the page.
function UI.GroupClick()
  if S.group and opened and not guild and not helping and openedAs==tostring(whole)..tostring(selected) then
    S.group:Show()   -- it listens to the game's answers only while shown
    search(opened,"Tab")
  end
end

-- For /mss test (SelfTest.lua): the same functions the buttons call.
UI.GroupProbe={refused=refused,create=create,byName=byName,state=function() return guild,whole,helping end,
  show=function(on,every,help) guild,whole,helping=on,every,help end}

-- The tour's example: the same drawing with its own search and card; the real ones come back untouched.
local draw=UI.Group
function UI.Group(sel,chars)
  local d=S.demo and S.demo.group
  if not d then return draw(sel,chars) end
  local a,b,c,e,g,h,i,j=selected,whole,query,updated,results,counts,blocked,wait
  selected,whole,query,updated,results,counts,blocked,wait=d.key,false,d.key,time(),{},d.counts,false,nil
  local ok,err=pcall(draw,sel,chars)
  selected,whole,query,updated,results,counts,blocked,wait=a,b,c,e,g,h,i,j
  if not ok then error(err,0) end
end
