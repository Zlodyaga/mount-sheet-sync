local _,ns=...
local UI,G=ns.UI,ns.Guild
local P=UI.private
local L=P.L
local draft,editing,scope,errorText={},false,nil
local reasons={}   -- [mount] = 1 "go together" / 2 "need help": every goal has its own choice
local function update()
  draft,editing,scope,errorText={},false,nil,nil
  UI.Refresh()
end
-- What was chosen for this guild before, also by another character: nothing to fill in again.
local function prefill()
  draft={}
  -- The first time the goals and the search are ticked: nothing goes out before the button, and later only what the player picks.
  for k,v in pairs(G.Choice() or {true,true}) do draft[k]=v end
end
local function short(name)
  local nick,realm=name:match("^([^-]+)%-(.+)$")
  return P.Safe(realm==GetNormalizedRealmName() and nick or name)
end
local function consent(f,D,tag,me,on)
  D.text(f,322,47,493,L.gg_title,"Title")
  D.text(f,322,71,493,L.gg_intro,"Name")
  D.text(f,322,101,493,draft.all and L.gg_identity_all or string.format(L.gg_identity,short(me)),"Strong",D.gold)
  for i=1,5 do
    local function toggle()
      draft[i]=not draft[i]
      if not draft[4] then draft[5]=false end
      errorText=nil
      UI.Refresh()
    end
    D.check(f,i==5 and 346 or 322,97+i*27,L["gg_"..i],draft[i],(i~=5 or draft[4]) and toggle or nil)
  end
  D.check(f,322,266,L.gg_all,draft.all,function() draft.all=not draft.all UI.Refresh() end)
  D.text(f,322,298,493,L.gg_warn,"Small")
  if errorText then D.text(f,322,325,480,errorText,"Warn") end
  D.button(f,322,347,190,on and L.gg_save or L.gg_on,function()
    draft.all=draft.all or false
    if G.Info()==tag and G.Save(draft)==false then
      errorText=L.gg_choose
      return UI.Refresh()
    end
    update()
  end,"main")
  D.button(f,522,347,134,on and L.gg_undo or L.gg_later,function()
    if not on then UI.SelectTab(1) end
    update()
  end)
  if on then
    D.button(f,322,388,240,(G.Choice() or {}).all and L.gg_stopchars or L.gg_stop,function()
      if G.Info()==tag then G.Save(nil) end
      update()
    end)
    D.text(f,322,416,493,L.gg_exp,"Small")
  end
end
-- Already in my group? The names of the game's list are full, its functions want them short on the same realm.
local function grouped(name)
  local n=Ambiguate and Ambiguate(name,"none") or name
  for _,fn in ipairs({UnitInParty or false,UnitInRaid or false}) do
    local ok,v=pcall(fn or type,n)
    if fn and ok and not (issecretvalue and issecretvalue(v)) and v then return true end
  end
end
local invited={}   -- [name]=when: the button rests for 10 seconds
local function invite(row,D,name)
  local fn=C_PartyInfo and C_PartyInfo.InviteUnit
  local inside=not UI.state.demo and grouped(name)
  local sent=not inside and time()-(invited[name] or 0)<10
  D.button(row,424+D.B,3,92,inside and L.gg_ingroup or sent and L.gg_invited or L.gg_invite,fn and not inside and not sent and function()
    invited[name]=pcall(fn,name) and time() or nil   -- the game itself says why not: a full group, not the leader, already elsewhere
    C_Timer.After(10,function() UI.RequestRefresh() end)
    UI.Refresh()
  end or nil)
end
local function person(row,D,name,online,class,detail,remaining)
  local c=(RAID_CLASS_COLORS or {})[class]
  local color=c and c.colorStr
  local label=short(name)
  if color then label="|c"..color..label.."|r" end
  D.fill(row,5,11,9,9,nil,P.Skin.DOT):SetVertexColor(unpack(online and D.green or P.Skin.COLOR.control))
  if not online then D.fill(row,7,13,5,5,nil,P.Skin.DOT):SetVertexColor(unpack(P.Skin.COLOR.panel)) end
  local half=math.floor(D.B/2)
  D.text(row,20,6,128+half,label)
  D.text(row,150+half,6,104+D.B-half,detail or "")
  D.text(row,252+D.B,6,70,remaining or (online and L.gg_online or L.gg_offline),"Small",nil,"RIGHT")
  if online then
    invite(row,D,name)
    D.button(row,328+D.B,3,92,L.gg_msg,function()
      if ChatFrameUtil and ChatFrameUtil.SendTell then pcall(ChatFrameUtil.SendTell,name)
      elseif ChatFrame_SendTell then pcall(ChatFrame_SendTell,name) end
    end)
  end
end
local function minutes(at)
  return math.max(1,math.ceil((at-time())/60))
end
-- A guildmate's message has one time for all his searches: with several it is not known which one it belongs to.
local function minutesOf(p)
  local n=0
  for _ in pairs(p.search or {}) do n=n+1 end
  return n==1 and minutes(p.untilTime).." "..L.unit_min or nil
end
-- Everybody who looks for a group, by target: no need to open the cards one by one.
local function overview(f,D,s,names,peers,online,classes,open,known)
  local rows,ids,seen={},{},{}
  local function collect(p)
    for id in pairs(p.search or {}) do
      if not seen[id] then seen[id]=true ids[#ids+1]=id end
    end
  end
  local mine=s[2] and s.search
  if mine then collect(s) end
  for _,name in ipairs(names) do collect(peers[name]) end
  local many={}
  for _,id in ipairs(ids) do many[id]=G.Count(id,peers,true) end
  table.sort(ids,function(a,b)
    if many[a]~=many[b] then return many[a]>many[b] end
    return a<b
  end)
  for _,id in ipairs(ids) do
    local item=known(id) or G.Item(id)
    if item then
      local boss=P.Safe(ns.Shown(item,"boss") or "-")
      local mount=P.Safe(ns.Shown(item,"mount") or "")
      rows[#rows+1]=function(row)
        D.fill(row,0,3,24,24,nil,ns.MountIcon(id) or 134400)
        D.text(row,32,6,480+D.B,boss.."  |cffc99cff"..mount.."|r","Strong",D.gold)
        if known(id) then row:SetScript("OnClick",function() open(id) end) end
      end
      if mine and mine[id] then
        rows[#rows+1]=function(row)
          local half=math.floor(D.B/2)
          D.text(row,20,6,128+half,L.gg_you)
          D.text(row,150+half,6,104+D.B-half,mine[id]==1 and L.gg_run or L.gg_reason)
          D.text(row,252+D.B,6,70,minutes(G.Ends(s,id)).." "..L.unit_min,"Small",nil,"RIGHT")
          D.button(row,424+D.B,3,92,L.gg_stopone,function()
            G.Find(id,nil)
            UI.Refresh()
          end)
        end
      end
      for _,name in ipairs(names) do
        local p=peers[name]
        if p.search and p.search[id] then
          rows[#rows+1]=function(row)
            person(row,D,name,online[name],classes[name],p.search[id]==1 and L.gg_run or L.gg_reason,minutesOf(p))
          end
        end
      end
    end
  end
  D.text(f,300,43,360+D.B,L.gg_who,"Title")
  local n=0
  for _ in pairs(mine or {}) do n=n+1 end
  local asking=not UI.state.demo and G.Asking()
  D.text(f,300,66,(n>0 and 250 or 415)+D.B,asking and L.gg_asking or n>0 and string.format(L.gg_mine,n) or s[2] and L.gg_how or L.gg_noseek,"Small")
  D.button(f,721+D.B,54,105,L.gr_refresh,not asking and G.Refresh or nil)
  if n>0 then
    D.button(f,555+D.B,54,160,L.gg_stopall,function()
      s.search=nil
      G.Changed()
      UI.Refresh()
    end)
  end
  return rows
end
-- The common part of both guild pages: no guild, the consent form, whom the guild sees. nil - there is no page to draw.
local function ready(f,D)
  local tag,me,s=G.Info()
  P.GroupFooter("")
  if not tag or not me then scope=nil D.empty(f,L.gg_none) return end
  local on=s and s.on
  if scope~=tag and not UI.state.demo then editing,scope,errorText=false,tag,nil prefill() end
  if not UI.state.demo and (not on or editing) then consent(f,D,tag,me,on) return end
  P.GroupFooter(string.format(L.gg_visible,short(me)).." |cffffd24a"..L.gg_edit.."|r",function()
    prefill()
    for i=1,5 do draft[i]=s[i] end
    editing=true
    UI.Refresh()
  end)
  if not UI.state.demo and not UI.state.testing then G.Open() end
  return s
end
-- "Help": whatever the others look for or need, also what I have already or do not farm.
local helpId
function UI.GuildHelp(D,peers,online,classes)
  local f=UI.state.group
  local s=ready(f,D)
  if not s then return {} end
  local cards,by={},{}
  local function put(id,name,kind)
    local item=G.Item(id)
    if not item then return end
    local c=by[id]
    if not c then
      c={id=id,item=item,seek={},need={},here=0}
      by[id],cards[#cards+1]=c,c
    end
    table.insert(c[kind],name)
    if online[name] then c.here=c.here+1 end
  end
  for name,p in pairs(peers) do
    for id in pairs(p.search or {}) do put(id,name,"seek") end
    for id in pairs(p.goals) do if not (p.search and p.search[id]) then put(id,name,"need") end end
  end
  table.sort(cards,function(a,b)
    if (#a.seek>0)~=(#b.seek>0) then return #a.seek>0 end
    if a.here~=b.here then return a.here>b.here end
    return a.id<b.id
  end)
  local function heading(m)   -- the raid first: that is where to go
    return P.Safe((not m.ach and (m.kind=="raid" or m.kind=="dungeon") and ns.Shown(m,"place")) or ns.Shown(m,"boss") or "-")
  end
  local t=by[helpId] or cards[1]
  local asking=not UI.state.demo and G.Asking()
  D.button(f,721+D.B,54,105,L.gr_refresh,not asking and G.Refresh or nil)
  if t then
    local m=t.item
    local diff=P.ShortDiff(m.diff)
    D.fill(f,298,43,48,48,nil,ns.MountIcon(t.id) or 134400)
    D.text(f,356,39,355+D.B,heading(m),"Title")
    D.text(f,356,58,355+D.B,P.Safe(ns.Shown(m,"mount") or ""),"Name",D.purple)
    D.text(f,356,76,355+D.B,(m.ach and D.place(m) or P.Safe(ns.Shown(m,"boss") or ""))..(not m.ach and diff~="" and " - "..diff or ""),"Small")
    local rows={}
    for _,kind in ipairs({"seek","need"}) do
      local list=t[kind]
      table.sort(list,function(a,b)
        if (online[a] or false)~=(online[b] or false) then return online[a] or false end
        return a<b
      end)
      if #list>0 then
        rows[#rows+1]=function(row) D.text(row,0,7,510+D.B,kind=="seek" and L.gg_seek or L.gh_need,"Strong",D.gold) end
      end
      for _,name in ipairs(list) do
        local p=peers[name]
        local why=kind=="seek" and p.search[t.id]
        rows[#rows+1]=function(row)
          person(row,D,name,online[name],classes[name],why and (why==1 and L.gg_run or L.gg_reason),why and minutesOf(p) or nil)
        end
      end
    end
    D.list(f,"people",298,122,518+D.B,282,30,rows,"help"..t.id)
  else
    local first,rest=L.gh_empty:match("^(.-%.)%s+(.+)$")
    D.empty(f,first or L.gh_empty)
    if rest then D.text(f,294,242,530+D.B,rest,"Small",nil,"CENTER") end
  end
  D.text(f,298,99,518+D.B,asking and L.gg_asking or t and L.gh_how or "","Small")
  D.fill(f,298,412,528+D.B,1)
  D.check(f,300,419,L.gg_3,s[3],function()
    -- the last thing shared: nothing is left to share, so sharing goes off
    if s[1] or s[2] or s[4] or not s[3] then G.Save({s[1],s[2],not s[3],s[4],s[5]}) else G.Save(nil) end
    update()
  end)
  local left,last={},nil
  for _,c in ipairs(cards) do
    local section=#c.seek>0 and L.gg_seek or L.gh_need
    if section~=last then
      last=section
      left[#left+1]=function(row) D.text(row,6,15,254+D.A,section,"Strong",D.gold) end
    end
    left[#left+1]=function(row)
      if c==t then D.fill(row,0,0,260+D.A,41,P.Skin.COLOR.activeFill) end
      D.fill(row,6,6,30,30,nil,ns.MountIcon(c.id) or 134400)
      D.text(row,43,3,190+D.A,heading(c.item),"Bold")
      D.text(row,43,20,190+D.A,P.Safe(ns.Shown(c.item,"mount") or ""),"Body",D.purple)
      D.text(row,232+D.A,11,24,#c.seek+#c.need,"Strong",c.here>0 and D.green or P.Skin.COLOR.control,"RIGHT")
      row:SetScript("OnClick",function() helpId=c.id UI.Refresh() end)
      function row._tip(tip) D.card(tip,c.item,heading(c.item)) end
    end
  end
  return left
end
function UI.Guild(t,D,peers,online,classes,whole,open,known)
  local f=UI.state.group
  local s=ready(f,D)
  if not s then return end
  local id=not whole and t and t.m.id
  local mine=id and s.search and s.search[id]
  if id and s[1] then
    local n=0
    for _ in pairs(s.goals) do n=n+1 end
    local goal=D.check(f,300,104,L.gg_goal.." "..n.."/10",s.goals[id],(s.goals[id] or n<10) and function()
      s.goals[id]=not s.goals[id] or nil
      G.Changed()
      UI.Refresh()
    end or nil)
    goal:SetHitRectInsets(0,-130,0,0)
  end
  if id and s[2] then
    local n=0
    for _ in pairs(s.search or {}) do n=n+1 end
    if mine then reasons[id]=mine end   -- stays chosen when the search ends
    local reason=reasons[id] or 1
    -- Both reasons in sight: one button that changed its own name looked like an action.
    D.text(f,300,136,170,L.gg_why,"Small")
    for i,v in ipairs({"gg_run","gg_reason"}) do
      D.button(f,476+(i-1)*160,131,152,L[v],function()
        reasons[id]=i
        if mine then s.search[id]=i G.Changed() end
        UI.Refresh()
      end,"chip",reason==i)
    end
    D.button(f,666+D.B,54,160,mine and L.gg_cancel or L.gg_find,(mine or n<10) and function()
      G.Find(id,not mine and reason or nil)
      UI.Refresh()
    end or nil,mine and "secondary" or "main")
    if n>0 then
      D.text(f,600+D.B,104,226,mine and string.format(L.gg_left,minutes(G.Ends(s,id)),n) or string.format(L.gg_count,n),"Small",nil,"RIGHT")
    end
  end
  local rows,drops,names={},{},{}
  local top=whole and 96 or id and s[2] and 162 or 130
  if id and t.m.ach then top=D.todo(f,t,top+6,6) end
  for name in pairs(peers) do names[#names+1]=name end
  table.sort(names)
  if whole then
    rows=overview(f,D,s,names,peers,online,classes,open,known)
    local first=true
    for _,name in ipairs(names) do
      if peers[name].help then
        if first then
          rows[#rows+1]=function(row) D.text(row,0,7,510+D.B,L.gg_help,"Strong",D.gold) end
          first=false
        end
        rows[#rows+1]=function(row) person(row,D,name,online[name],classes[name]) end
      end
    end
  else
    for i,key in ipairs({"gg_seek","gg_need","gg_help"}) do
      local first=true
      for _,name in ipairs(names) do
        local p=peers[name]
        local seeking=id and p.search and p.search[id]
        if i==1 and seeking or i==2 and id and p.goals[id] and not seeking or i==3 and p.help then
          if first then
            rows[#rows+1]=function(row) D.text(row,0,7,510+D.B,L[key],"Strong",D.gold) end
            first=false
          end
          local detail=i==1 and (seeking==1 and L.gg_run or L.gg_reason)
          local remaining=i==1 and minutesOf(p) or nil
          rows[#rows+1]=function(row) person(row,D,name,online[name],classes[name],detail,remaining) end
        end
      end
    end
  end
  for _,name in ipairs(names) do
    for mount,d in pairs(peers[name].drops) do drops[#drops+1]={name=name,mount=mount,d=d} end
  end
  -- One line of them is in sight: the newest first, and always in the same order.
  table.sort(drops,function(a,b)
    if a.d.day~=b.d.day then return a.d.day>b.d.day end
    if a.name~=b.name then return a.name<b.name end
    return a.mount<b.mount
  end)
  for i,v in ipairs(drops) do
    local name,mount,d=v.name,v.mount,v.d
    local label=C_MountJournal.GetMountInfoByID(mount) or tostring(mount)
    drops[i]=function(row)
        D.text(row,0,5,82,L.gg_drop..":","Strong",D.gold)
        D.text(row,83,5,111,short(name))
        D.text(row,197,5,154+D.B,P.Safe(label),"Name",D.purple)
        D.text(row,353+D.B,5,163,ns.ShortDate(d.day*86400,false,true)..(d.n and ", "..string.format(L.gg_try,d.n) or ""),"Small",nil,"RIGHT")
    end
  end
  if #rows>0 then D.list(f,"people",298,top,518+D.B,(#drops>0 and 405 or 440)-top,30,rows,id or "all")
  else D.empty(f,whole and (s[2] and L.gg_nobody or L.gg_nobody:match("^(.-%.)") or L.gg_nobody) or L.gg_empty,math.max(218,top+16)) end
  if #drops>0 then
    D.fill(f,298,412,528+D.B,1)
    D.list(f,"drops",298,418,518+D.B,29,28,drops)
  end
  return true
end
