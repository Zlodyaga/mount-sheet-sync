local _,ns=...
local G={}
ns.Guild=G
local frame=CreateFrame("Frame")
local prefix="MSSGroup1"
local state,owner,tag,me,valid
local leaving,lastTag   -- the check whether the guild was really left (the number of seenGuild); the last guild seen
local seenGuild=0       -- grows whenever a guild is seen: a check started before that is void
local joined   -- the guild was seen this session: "not in a guild" is then true, not a login that has not loaded yet
local pending,last,delay,rates=nil,-10,1,{}   -- last: by GetTime(), it has the parts of a second
-- The game's guild list is old until it is asked for, so it cannot say who is here. A message can: it comes from a member who
-- is online. heard[name] - when; met[name] - has written this session; listAt - when the game last gave a fresh list:
-- one older than the message knows nothing about the sender.
local HEARD=60
local heard,met,listAt={},{},0
local function safe(v)
  if issecretvalue and issecretvalue(v) then return nil end
  return v
end
local function full(name)
  if safe(name) then
    local nick,realm=name:match("^([^-]+)%-(.+)$")
    if nick then return nick.."-"..realm:gsub("[%s%-]","") end   -- the list and the messages may write the realm differently
    local realm=safe(GetNormalizedRealmName())
    if realm then return name.."-"..realm end
  end
end
local unsure   -- since when the realm of the guild is awaited
local function guildName(t) return type(t)=="string" and t:match("^(.*)%-[^-]*$") or nil end
local function identity()
  if not GetGuildInfo or not IsInGuild or not safe(IsInGuild()) then return end
  local name,_,_,realm=GetGuildInfo("player")
  if not safe(name) or (issecretvalue and issecretvalue(realm)) then return end
  local own=safe(GetNormalizedRealmName())
  -- A guild of a connected realm: right after login the game may not name its realm yet. No realm and a saved guild of the
  -- same name elsewhere - wait, rather than take it for another guild (or another one for it).
  local mine=((ns.GetDB() or {}).guild or {})[safe(UnitGUID("player")) or 0]
  -- The same for a character that is new here when the choice is for all of them: the guild may be a namesake elsewhere.
  local all=own and not mine and ((ns.GetDB() or {}).guildChoice or {})[name.."-"..own]
  if not realm and own and (all and all.all or mine and mine.tag~=name.."-"..own and guildName(mine.tag)==name) then
    if not unsure then unsure=time() C_Timer.After(21,function() G.Sync() ns.UI.RequestRefresh() end) end
    if time()-unsure<20 then return end
  end
  if realm or own then return name.."-"..(realm or own),realm~=nil end
end
-- The game's list is read again only when it says so (or after 5 seconds): in a big guild every message would go through all
-- of it. Whom we have heard is laid over a copy.
local list
local function game()
  local n=safe(GetNumGuildMembers()) or 0
  if list and list.me==me and list.n==n and GetTime()-list.at<5 then return list end
  list={me=me,n=n,at=GetTime(),online={},classes={}}
  for i=1,n do
    local name,_,_,_,_,_,_,_,online,_,class=GetGuildRosterInfo(i)
    name=full(name)
    if name and name~=me then list.classes[name]=safe(class) list.online[name]=safe(online) or false end
  end
  return list
end
local function roster()
  local members,classes={},game().classes
  for name,on in pairs(list.online) do members[name]=on end
  for name,at in pairs(heard) do
    if time()-at<HEARD or at>=listAt then members[name]=true else heard[name]=nil end
  end
  return members,classes
end
-- search = {[mount]=reason}; up to alpha 2 it was one mount with the reason beside it.
local function searches(v)
  if type(v.search)=="number" then v.search={[v.search]=v.reason or 1} end
  if v.search and not next(v.search) then v.search=nil end
  return v.search
end
-- When my search ends: each has its own time. Up to alpha 7 one time was common to all of them.
function G.Ends(s,id) return s.ends and s.ends[id] or s.untilTime or 0 end
local function expire(s,now)
  local ends,gone={},false
  for id in pairs(s.search or {}) do
    local at=G.Ends(s,id)
    if at>now then ends[id]=at else s.search[id],gone=nil,true end
  end
  s.ends=ends
  searches(s)
  return gone
end
local function owned(id)   -- the twin of the other faction is the same mount
  local twin=ns.SIDE_TWINS[id]
  return safe(select(11,C_MountJournal.GetMountInfoByID(id))) or twin and safe(select(11,C_MountJournal.GetMountInfoByID(twin)))
end
local function clean(s)
  local now=time()
  searches(s)
  if now>=s.reset then s.reset=ns.WeekEnd() or now end
  if C_MountJournal and C_MountJournal.GetMountInfoByID then
    for id in pairs(s.goals) do
      if owned(id) then s.goals[id]=nil end
    end
    for id in pairs(s.search or {}) do
      if owned(id) then s.search[id]=nil end
    end
    searches(s)
  end
  expire(s,now)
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
    for id,twin in pairs(ns.SIDE_TWINS) do valid[id]=valid[id] or valid[twin] end
  end
  return valid[id]
end
G.Item=catalog
local function row(id) local m=catalog(id) return m and m.id end   -- a twin (286) is counted under the row it has here (287)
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
  -- One time for all in the message, the latest: older versions read nothing else. Whatever ends sooner is taken
  -- back by a message of its own (watch).
  local search,why,ends={},{},0
  for id,reason in pairs(s[2] and s.search or {}) do
    if catalog(id) and #search<10 then search[#search+1],why[#why+1],ends=id,reason,math.max(ends,G.Ends(s,id)) end
  end
  local msg=table.concat({"1",kind,table.concat(goals,","),#search>0 and table.concat(search,",") or 0,
    #search>0 and math.min(7200,ends-time()) or 0,#search>0 and table.concat(why,",") or 0,s[3] and 1 or 0,""},":")
  if s[4] then
    local sep=""
    for key,d in pairs(ns.GetDB().drops or {}) do
      local day=math.floor((type(d)=="table" and tonumber(d.time) or 0)/86400)
      local id=tonumber(key)
      if type(d)=="table" and d.owner==owner and catalog(id) and day<=math.floor(time()/86400) and (day+7)*86400>time() then
        local field=sep..row(id).."."..day..(s[5] and d.n and d.n>0 and "."..d.n or "")
        if #msg+#field<=240 then msg=msg..field sep="," end
      end
    end
  end
  return msg
end

local GAP=1.5   -- seconds between two messages: the others read one of a member per second of their clock and drop the next
-- hold - the game asked to wait: nothing goes out sooner. Otherwise what the player has just done takes the waiting answer along.
local function queue(kind,wait,hold)
  local now=GetTime()
  wait=math.max(wait or 0,last+GAP-now,0.1)
  if pending then
    if kind=="D" or pending.kind=="D" or kind=="Q" then pending.kind=kind end
    if pending.hold or now+wait>=pending.at then return end
    kind=pending.kind
  end
  local ticket={kind=kind,at=now+wait,hold=hold}
  pending=ticket
  C_Timer.After(wait,function()
    if pending~=ticket then return end
    pending=nil
    local k=ticket.kind
    if not state or not me or identity()~=tag then return end
    if k=="D" and state.on or k~="D" and not state.on then return end
    if InCombatLockdown and InCombatLockdown() then queue(k,5,true) return end
    local msg=k=="D" and "1:D" or packet(k)
    last=GetTime()
    local ok,res=pcall(C_ChatInfo.SendAddonMessage,prefix,msg,"GUILD")
    local e=(Enum or {}).SendAddonMessageResult or {}
    if not ok or (issecretvalue and issecretvalue(res)) or res~=nil and
       (res==e.NotInGuild or res==e.AddonMessageThrottle or res==e.ChannelThrottle or res==e.AddOnMessageLockdown or res==e.InChatMessagingLockdown) then
      delay=math.min(60,delay*2)
      queue(k,delay,true)
    else
      delay=1
      if k=="D" then state.pendingDelete=nil end
    end
  end)
end
local watching
local refresh
-- Wakes up when the next of my searches ends and tells the guild.
local function watch()
  local s=G.Current()
  local at
  for id in pairs(s and searches(s) or {}) do at=math.min(at or math.huge,G.Ends(s,id)) end
  if at and watching==at and at>time() then return end
  watching=at   -- a timer set for another moment finds it changed and does nothing
  if not at then return end
  C_Timer.After(math.max(1,at-time()+1),function()
    if watching~=at then return end
    watching=nil
    local mine=G.Current()
    -- the open page may have dropped it before us (clean): the guild is told either way
    if mine and time()>=at then expire(mine,time()) queue("S",1) refresh() end
    watch()
  end)
end
function G.Find(id,reason)
  local s=G.Current()
  if not s then return end
  s.search,s.ends=s.search or {},s.ends or {}
  s.search[id],s.ends[id]=reason,reason and time()+7200 or nil
  searches(s)
  G.Changed()
end
function G.Changed()
  if G.Current() then queue("S",1) watch() end
end
local function shown()
  local ui=ns.UI
  return ui and ui.state.group and ui.state.group:IsShown() and ui.state.frame:IsShown()
end
function refresh()
  if shown() then ns.UI.RequestRefresh() end
end
-- What others do comes in bursts (a raid forms, the whole guild answers): once a second is enough.
local function later()
  if shown() then ns.UI.RefreshSoon() end
end
-- Ask the game for a fresh guild list. It answers at most once in 10 seconds, whoever asked, and silently ignores the rest:
-- ask again until the list comes, a few times.
local scheduled,stale,retry
local function request(tries)
  stale=true
  if retry then return end
  if C_GuildInfo and C_GuildInfo.GuildRoster then pcall(C_GuildInfo.GuildRoster) end
  retry=true
  C_Timer.After(11,function()
    retry=nil
    if stale and G.Current() and (tries or 0)<5 then request((tries or 0)+1) end
  end)
end
-- The guild page is on the screen: who is online, every minute; everybody's searches again, every five.
local seenAt,queried=0,0
function G.Open()
  if not G.Current() then return end
  if time()-seenAt>=60 then seenAt=time() request() end
  if time()-queried>=300 then queried=time() queue("Q",1) end
end
-- The "Refresh" button: ask at once, and say for how long the answers may still be coming.
local ASK,asked=10,0
function G.Asking() return time()-asked<ASK end
function G.Refresh()
  if not G.Current() or G.Asking() then return end
  seenAt,queried,asked=time(),time(),time()
  request()
  pending=nil   -- an answer waiting for its turn goes together with the question
  queue("Q",0)
  C_Timer.After(ASK,function() refresh() end)
  refresh()
end
-- The guild was left: a new invite does not switch the exchange on, the form is only filled in.
local function forget(t)
  local c=(ns.GetDB().guildChoice or {})[t or 0]
  if c then c.all=nil end
end
function G.Sync()
  local db=ns.GetDB()
  if not db or not GetGuildInfo or not UnitGUID then return end
  local guid=safe(UnitGUID("player"))
  if not guid then return end
  local guild,sure=identity()
  if guild==tag and owner==guid and me then return end
  frame:UnregisterEvent("CHAT_MSG_ADDON")
  pending,state,tag,owner,rates,heard,met=nil,nil,guild,guid,{},{},{}
  me=full(UnitName("player"))
  if not tag then return end
  lastTag,seenGuild=tag,seenGuild+1
  joined=true
  if db.guild then
    for _,s in pairs(db.guild) do clean(s) end
    state=db.guild[guid]
    if state and state.tag~=tag then
      -- Another guild, and the game is sure of it: the old consent is over. Otherwise it is only not used here.
      if sure or guildName(state.tag)~=guildName(tag) then db.guild[guid]=nil forget(state.tag) end
      state=nil
    end
  end
  local choice=G.Choice()
  if choice and choice.all and me then
    db.guild=db.guild or {}
    state=state or {tag=tag,peers={},goals={},reset=ns.WeekEnd() or time()}
    db.guild[guid]=state
    if not state.on then state.auto=true end   -- joined by "for all my characters", not by the player on this one
    state.on,state.pendingDelete=true,nil
    for i=1,5 do state[i]=choice[i] end
  elseif not choice and state and state.on then   -- chosen before 3.2.3
    db.guildChoice=db.guildChoice or {}
    db.guildChoice[tag]={state[1],state[2],state[3],state[4],state[5]}
  end
  if state then
    if state and state.on and not (state[1] or state[2] or state[3] or state[4]) then state.on=false end
    if state and state.on and me then
      C_ChatInfo.RegisterAddonMessagePrefix(prefix)
      frame:RegisterEvent("CHAT_MSG_ADDON")
      request()
      queried=time()
      queue("Q",2)
      watch()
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
-- What was chosen for this guild, by any character of the account: the form of the next one is filled in already.
-- all - the player ticked "for all my characters": they join by themselves.
function G.Choice()
  return (ns.GetDB().guildChoice or {})[tag or 0]
end
function G.Save(options)
  if options and not (options[1] or options[2] or options[3] or options[4]) then return false end
  G.Sync()
  if not tag or not me or not C_ChatInfo then return end
  local db=ns.GetDB()
  db.guild=db.guild or {}
  db.guildChoice=db.guildChoice or {}
  local old=G.Choice()
  -- The tick "for all" taken off: whoever joined only by it leaves too, and asks to delete the data at the next login.
  if options and options.all==false and old and old.all then
    for guid,s in pairs(db.guild) do
      if guid~=owner and s.tag==tag and s.on and s.auto then s.on,s.pendingDelete,s.auto,s.search,s.ends=false,true,nil,nil,nil end
    end
  end
  if options then
    local c={all=old and old.all}
    if options.all~=nil then c.all=options.all or nil end
    for i=1,5 do c[i]=options[i] or false end
    c[5]=c[4] and c[5]
    db.guildChoice[tag]=c
  elseif old and old.all then   -- off for all of them; the others ask to delete their data when they log in
    old.all=nil
    for guid,s in pairs(db.guild) do
      if guid~=owner and s.tag==tag and s.on then s.on,s.pendingDelete,s.search,s.ends=false,true,nil,nil end
    end
  end
  state=state or {tag=tag,peers={},goals={},reset=ns.WeekEnd() or time()}
  db.guild[owner]=state
  local active=state.on
  state.on=options~=nil
  if not options or options.all~=nil then state.auto=nil end   -- the form, not the tick of the page "Help"
  if state.on then state.pendingDelete=nil elseif active then state.pendingDelete=true end
  for i=1,5 do state[i]=options and options[i] or false end
  state[5]=state[4] and state[5]
  -- the goals stay with the player when they are no longer shared: packet() sends them only with state[1]
  if not state[2] then state.search,state.ends=nil,nil end
  if state.on then
    C_ChatInfo.RegisterAddonMessagePrefix(prefix)
    frame:RegisterEvent("CHAT_MSG_ADDON")
    if active then queue("S",1) else request() queried=time() queue("Q",1) end
  elseif active then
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
      if not mount or search[mount] or n>10 or why[n]~=1 and why[n]~=2 then return end
      if catalog(mount) then search[row(mount)]=why[n] end   -- a newer version knows more mounts: skip those, keep the rest
    end
    if n~=#why then return end
    if not next(search) then search=nil end
  end
  local p={goals={},drops={},help=help=="1",search=search,
    untilTime=time()+ttl,reset=ns.WeekEnd() or time()}
  local count=0
  if goals~="" then
    for v in (goals..","):gmatch("(.-),") do
      local n=tonumber(v)
      count=count+1
      if not n or p.goals[n] or count>10 then return end
      if catalog(n) then p.goals[row(n)]=true end
    end
  end
  if drops~="" then
    for v in (drops..","):gmatch("(.-),") do
      local n,d,a=v:match("^(%d+)%.(%d+)%.(%d+)$")
      if not n then n,d=v:match("^(%d+)%.(%d+)$") end
      n,d,a=tonumber(n),tonumber(d),tonumber(a)
      if not n or p.drops[n] or a and a>100000 then return end
      -- the clocks of two computers differ a little: around midnight a drop may be of "tomorrow" or just over a week old
      local today=math.floor(time()/86400)
      if catalog(n) and d<=today+1 and (d+7)*86400>time() then p.drops[row(n)]={day=math.min(d,today),n=a} end
    end
  end
  return p,k
end
local function receive(pre,msg,channel,sender)
  if safe(pre)~=prefix or safe(channel)~="GUILD" or not safe(msg) or #msg>240 or not G.Current() then return end
  local name=full(sender)
  if not name or name==me or (msg~="1:D" and rates[name]==time()) then return end
  if msg=="1:D" and not state.peers[name] then return end
  if msg=="1:D" then rates[name],met[name]=nil,nil state.peers[name]=nil later() return end
  local p,k=parse(msg)
  if not p then return end   -- damaged, or of a kind only newer versions know: the next one in this second still counts
  rates[name]=time()
  local members=roster()
  heard[name]=time()
  if not members[name] then request() end   -- not in the list yet, or "offline" there
  -- Whoever writes for the first time may not have heard us: he has just come, or his question got lost.
  -- In a big guild the answers are spread over 12 seconds.
  if k=="Q" or not met[name] then
    local n=0
    for _,on in pairs(members) do if on then n=n+1 end end
    queue("S",math.random(1,math.min(12,2+math.floor(n/5))))
  end
  met[name]=true
  clean(state)
  local count=0
  for _ in pairs(state.peers) do count=count+1 end
  if count>=200 and not state.peers[name] then return end
  state.peers[name]=p
  later()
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
frame:RegisterEvent("GROUP_ROSTER_UPDATE")   -- "Invite" turns into "In group"
frame:SetScript("OnEvent",function(_,event,...)
  if event=="GUILD_ROSTER_UPDATE" or event=="PLAYER_GUILD_UPDATE" then list=nil end
  if event=="CHAT_MSG_ADDON" then
    receive(...)
  elseif event=="GROUP_ROSTER_UPDATE" then
    later()
  elseif owner or (ns.GetDB() or {}).guild then
    -- Really left the guild (its name was known this session): consent does not come back with a new invite.
    -- Only when it is still so in 10 seconds: during a loading screen the game says "no guild" too.
    if event=="PLAYER_GUILD_UPDATE" and joined and owner and leaving~=seenGuild and IsInGuild and safe(IsInGuild())==false then
      leaving=seenGuild
      local who,left,seen=owner,lastTag,seenGuild
      C_Timer.After(10,function()
        if seen~=seenGuild then return end
        leaving=nil
        if owner~=who or safe(IsInGuild())~=false then return end
        joined=nil
        local db=ns.GetDB()
        if db.guild then db.guild[who]=nil end
        forget(left)
      end)
    end
    G.Sync()
    if event=="GUILD_ROSTER_UPDATE" then
      -- true - the game only says that something has changed, the list itself is still old
      if not safe((...)) then stale,listAt=nil,time()
      elseif shown() and G.Current() then request() end
      if not scheduled then
        scheduled=true
        C_Timer.After(1,function() scheduled=false refresh() end)
      end
    else refresh() end
  end
end)
