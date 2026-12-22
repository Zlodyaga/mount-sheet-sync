local _,ns=...
local G={}
ns.Guild=G
local frame=CreateFrame("Frame")
local prefix="MSSGroup1"
local state,owner,tag,me,valid
local joined   -- the guild was seen this session: "not in a guild" is then true, not a login that has not loaded yet
local pending,last,delay,rates=nil,0,1,{}
local function safe(v)
  if not (issecretvalue and issecretvalue(v)) then return v end
end
local function full(name)
  if safe(name) then
    if name:find("-",1,true) then return name end
    local realm=safe(GetNormalizedRealmName())
    if realm then return name.."-"..realm end
  end
end
local function identity()
  if not GetGuildInfo or not IsInGuild or not safe(IsInGuild()) then return end
  local name,_,_,realm=GetGuildInfo("player")
  if not safe(name) or (issecretvalue and issecretvalue(realm)) then return end
  realm=realm or safe(GetNormalizedRealmName())
  if realm then return name.."-"..realm end
end
local function roster()
  local members,classes={},{}
  for i=1,safe(GetNumGuildMembers()) or 0 do
    local name,_,_,_,_,_,_,_,online,_,class=GetGuildRosterInfo(i)
    name=full(name)
    if name and name~=me then classes[name]=safe(class) members[name]=safe(online) or false end
  end
  return members,classes
end
-- search = {[mount]=reason}; up to alpha 2 it was one mount with the reason beside it.
local function searches(v)
  if type(v.search)=="number" then v.search={[v.search]=v.reason or 1} end
  if v.search and not next(v.search) then v.search=nil end
  return v.search
end
local function clean(s)
  local now=time()
  searches(s)
  if now>=s.reset then s.reset=ns.WeekEnd() or now end
  if C_MountJournal and C_MountJournal.GetMountInfoByID then
    for id in pairs(s.goals) do
      if safe(select(11,C_MountJournal.GetMountInfoByID(id))) then s.goals[id]=nil end
    end
    for id in pairs(s.search or {}) do
      if safe(select(11,C_MountJournal.GetMountInfoByID(id))) then s.search[id]=nil end
    end
    searches(s)
  end
  if (s.untilTime or 0)<=now then s.search=nil end
  for name,p in pairs(s.peers) do
    if p.reset<=now then p.goals={} p.help=nil end
    searches(p)
    if p.untilTime<=now then p.search=nil end
    for id,d in pairs(p.drops) do if (d.day+7)*86400<=now then p.drops[id]=nil end end
    if not (p.help or p.search or next(p.goals) or next(p.drops)) then s.peers[name]=nil end
  end
end
local function catalog(id)
  if not valid then
    valid={}
    for _,list in ipairs({ns.CATALOG.items,ns.CATALOG.rewards,ns.CATALOG.mounts}) do
      for _,m in ipairs(list) do if m.id then valid[m.id]=m end end
    end
  end
  return valid[id]
end
G.Item=catalog
function G.Current()
  if state and state.on and me and tag==identity() then return state end
end
local function packet(kind)
  clean(state)
  local s=state
  local goals={}
  if s[1] then
    for id in pairs(s.goals) do
      if catalog(id) and #goals<10 then goals[#goals+1]=id end
    end
  end
  local search,why={},{}
  for id,reason in pairs(s[2] and s.search or {}) do
    if catalog(id) and #search<10 then search[#search+1],why[#why+1]=id,reason end
  end
  local msg=table.concat({"1",kind,table.concat(goals,","),#search>0 and table.concat(search,",") or 0,
    #search>0 and math.min(7200,s.untilTime-time()) or 0,#search>0 and table.concat(why,",") or 0,s[3] and 1 or 0,""},":")
  if s[4] then
    local sep=""
    for key,d in pairs(ns.GetDB().drops or {}) do
      local day=math.floor((type(d)=="table" and tonumber(d.time) or 0)/86400)
      local id=tonumber(key)
      if type(d)=="table" and d.owner==owner and catalog(id) and day<=math.floor(time()/86400) and (day+7)*86400>time() then
        local field=sep..id.."."..day..(s[5] and d.n and d.n>0 and "."..d.n or "")
        if #msg+#field<=240 then msg=msg..field sep="," end
      end
    end
  end
  return msg
end

local function queue(kind,wait)
  if pending then
    if kind=="D" or pending.kind=="D" or kind=="Q" then pending.kind=kind end
    return
  end
  local ticket={kind=kind}
  pending=ticket
  C_Timer.After(math.max(wait or 0,last+1-time(),0.1),function()
    if pending~=ticket then return end
    pending=nil
    local k=ticket.kind
    if not state or not me or identity()~=tag then return end
    if k=="D" and state.on or k~="D" and not state.on then return end
    if InCombatLockdown and InCombatLockdown() then queue(k,5) return end
    local msg=k=="D" and "1:D" or packet(k)
    last=time()
    local ok,res=pcall(C_ChatInfo.SendAddonMessage,prefix,msg,"GUILD")
    local e=(Enum or {}).SendAddonMessageResult or {}
    if not ok or (issecretvalue and issecretvalue(res)) or res~=nil and
       (res==e.AddonMessageThrottle or res==e.ChannelThrottle or res==e.AddOnMessageLockdown or res==e.InChatMessagingLockdown) then
      delay=math.min(60,delay*2)
      queue(k,delay)
    else
      delay=1
      if k=="D" then state.pendingDelete=nil end
    end
  end)
end
function G.Changed()
  if G.Current() then queue("S",1) end
end
local function refresh()
  local ui=ns.UI
  if ui and ui.state.group and ui.state.group:IsShown() and ui.state.frame:IsShown() then ui.RequestRefresh() end
end
local waiting,scheduled
local function request()
  waiting=true
  if C_GuildInfo and C_GuildInfo.GuildRoster then
    pcall(C_GuildInfo.GuildRoster)
  end
end
function G.Sync()
  local db=ns.GetDB()
  if not db or not GetGuildInfo or not UnitGUID then return end
  local guid=safe(UnitGUID("player"))
  if not guid then return end
  local guild=identity()
  if guild==tag and owner==guid and me then return end
  frame:UnregisterEvent("CHAT_MSG_ADDON")
  waiting=false
  pending,state,tag,owner,rates=nil,nil,guild,guid,{}
  me=full(UnitName("player"))
  if not tag then return end
  joined=true
  if db.guild then
    for _,s in pairs(db.guild) do clean(s) end
    state=db.guild[guid]
    if state and state.tag~=tag then db.guild[guid]=nil state=nil end
    if state and state.on and not (state[1] or state[2] or state[3] or state[4]) then state.on=false end
    if state and state.on and me then
      C_ChatInfo.RegisterAddonMessagePrefix(prefix)
      frame:RegisterEvent("CHAT_MSG_ADDON")
      request()
    elseif state and not state.on and state.pendingDelete and me then
      C_ChatInfo.RegisterAddonMessagePrefix(prefix)
      queue("D",1)   -- switched off, but /reload or logout came before the message
    end
  end
end
function G.Info()
  G.Sync()
  return tag,me,state
end
function G.Save(options)
  if options and not (options[1] or options[2] or options[3] or options[4]) then return false end
  G.Sync()
  if not tag or not me or not C_ChatInfo then return end
  local db=ns.GetDB()
  db.guild=db.guild or {}
  state=state or {tag=tag,peers={},goals={},reset=ns.WeekEnd() or time()}
  db.guild[owner]=state
  local active=state.on
  state.on=options~=nil
  if state.on then state.pendingDelete=nil elseif active then state.pendingDelete=true end
  for i=1,5 do state[i]=options and options[i] or false end
  state[5]=state[4] and state[5]
  if not state[1] then state.goals={} end
  if not state[2] then state.search=nil end
  if state.on then
    C_ChatInfo.RegisterAddonMessagePrefix(prefix)
    frame:RegisterEvent("CHAT_MSG_ADDON")
    if active then queue("S",1) else request() end
  elseif active then
    waiting=false
    frame:UnregisterEvent("CHAT_MSG_ADDON")
    state.peers={}
    queue("D",1)
  end
end

local function parse(msg)
  local k,goals,id,ttl,reason,help,drops=msg:match("^1:([QS]):([%d,]*):([%d,]+):(%d+):([%d,]+):([01]):([%d.,]*)$")
  if not k then return end
  ttl=tonumber(ttl)
  local search
  if id=="0" then
    if ttl~=0 or reason~="0" then return end
  else
    if ttl<1 or ttl>7200 then return end
    local why={}
    for v in (reason..","):gmatch("(.-),") do why[#why+1]=tonumber(v) or 0 end
    search={}
    local n=0
    for v in (id..","):gmatch("(.-),") do
      local mount=tonumber(v)
      n=n+1
      if not mount or not catalog(mount) or search[mount] or n>10 or why[n]~=1 and why[n]~=2 then return end
      search[mount]=why[n]
    end
    if n~=#why then return end
  end
  local p={goals={},drops={},help=help=="1",search=search,
    untilTime=time()+ttl,reset=ns.WeekEnd() or time()}
  local count=0
  if goals~="" then
    for v in (goals..","):gmatch("(.-),") do
      local n=tonumber(v)
      count=count+1
      if not catalog(n) or p.goals[n] or count>10 then return end
      p.goals[n]=true
    end
  end
  if drops~="" then
    for v in (drops..","):gmatch("(.-),") do
      local n,d,a=v:match("^(%d+)%.(%d+)%.(%d+)$")
      if not n then n,d=v:match("^(%d+)%.(%d+)$") end
      n,d,a=tonumber(n),tonumber(d),tonumber(a)
      if not catalog(n) or p.drops[n] or d>math.floor(time()/86400) or (d+7)*86400<=time() or a and a>100000 then return end
      p.drops[n]={day=d,n=a}
    end
  end
  return p,k
end
local function receive(pre,msg,channel,sender)
  if safe(pre)~=prefix or safe(channel)~="GUILD" or not safe(msg) or #msg>240 or not G.Current() then return end
  local name=full(sender)
  if not name or name==me or (msg~="1:D" and rates[name]==time()) then return end
  if msg=="1:D" and not state.peers[name] then return end
  if roster()[name]==nil then return end
  if msg=="1:D" then rates[name]=nil state.peers[name]=nil refresh() return end
  rates[name]=time()
  local p,k=parse(msg)
  if not p then return end
  if k=="Q" then queue("S",math.random(2,12)) end
  clean(state)
  local count=0
  for _ in pairs(state.peers) do count=count+1 end
  if count>=200 and not state.peers[name] then return end
  state.peers[name]=p
  refresh()
end
function G.People()
  if not G.Current() then return {},{} end
  clean(state)
  local online,classes=roster()
  local peers={}
  for name,p in pairs(state.peers) do
    if online[name] then peers[name]=p
    elseif online[name]==false then peers[name]={goals=p.goals,help=p.help,drops=p.drops} end
  end
  return peers,online,classes
end
function G.Count(id,peers,searchOnly)
  local n=0
  for _,p in pairs(peers or G.People()) do
    if p.search and p.search[id] or not searchOnly and p.goals[id] then n=n+1 end
  end
  return n
end
local expires,eligible=0,{}
function G.SearchCount(id)
  if not G.Current() then return 0 end
  for _,p in pairs(state.peers) do
    if p.untilTime>time() and searches(p) and p.search[id] then
      local n=G.Count(id,nil,true)
      if n==0 then return 0 end
      if time()>=expires then
        expires,eligible=time()+5,{}
        for _,c in ipairs(ns.GetAllRemaining()) do
          if c.current then
            for _,v in ipairs(ns.GroupGoals(c,true)) do eligible[v.m.id]=true end
          end
        end
      end
      return eligible[id] and n or 0
    end
  end
  return 0
end
frame:RegisterEvent("GUILD_ROSTER_UPDATE")
frame:RegisterEvent("PLAYER_LOGIN")
frame:RegisterEvent("PLAYER_GUILD_UPDATE")
frame:SetScript("OnEvent",function(_,event,...)
  if event=="CHAT_MSG_ADDON" then
    receive(...)
  elseif owner or (ns.GetDB() or {}).guild then
    -- Really left the guild (its name was known this session): consent does not come back with a new invite.
    if event=="PLAYER_GUILD_UPDATE" and joined and IsInGuild and safe(IsInGuild())==false then
      joined=nil
      if owner then (ns.GetDB().guild or {})[owner]=nil end
    end
    G.Sync()
    if event=="GUILD_ROSTER_UPDATE" then
      if waiting and G.Current() and (safe(GetNumGuildMembers()) or 0)>0 then
        waiting=false
        queue("Q",1)
      end
      if not scheduled then
        scheduled=true
        C_Timer.After(1,function() scheduled=false refresh() end)
      end
    else refresh() end
  end
end)
