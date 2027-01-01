local _, ns = ...
local H, WEEK = {}, 604800
ns.History = H
local cache
local function row(rows,key,name)
  local r = rows[key]
  if not r then
    r = {name=name, kills=0, secs=0, runs=0, drops=0}
    rows[key] = r
  end
  return r
end

local function merge(dst,src)
  for key,v in pairs(src) do
    local r = row(dst,key,v.name)
    for _,k in ipairs({"kills","secs","runs","drops"}) do r[k]=r[k]+v[k] end
  end
end

local function rotate(h)
  local finish = ns.WeekEnd()
  if finish and h.finish ~= finish then
    h.finish = finish
    for w,rows in pairs(h.weeks) do
      if w < finish-52*WEEK then
        merge(h.total,rows)
        h.weeks[w]=nil
      end
    end
    cache=nil
  end
  return h.finish
end

local function bucket(db,t,key,name,week)
  local h=db.history
  local finish=rotate(h)
  cache=nil
  h.since=math.min(h.since,t)
  local rows,used=h.total,false
  if week and h.weeks[week] then
    rows,used=h.weeks[week],week
  elseif finish then
    week=week or finish+math.floor((t-finish)/WEEK+1)*WEEK
    if week>=finish-52*WEEK then
      rows,used=h.weeks[week] or {},week
      h.weeks[week]=rows
    end
  end
  return row(rows,key or name or "?",name or "?"),used
end

-- Time per mount compares only what was counted since the history began: older drops have no
-- measured runs behind them (Runs.lua keeps a limited list), so they would make the time too short.
local function timed(db,t,k,n)
  local h=db.history
  if h.start and t>=h.start then h[k]=math.max(0,(h[k] or 0)+n) end
end

-- The row a run or a drop was counted in, to take it back: never below zero, whatever the
-- week was when it was counted (no reset time yet) or since then (old weeks merge into total).
local function counted(db,k,t,key,name,week)
  local h=db.history
  local v=week~=false and bucket(db,t,key,name,week)
  if not v or v[k]<1 then
    cache=nil
    v=row(h.total,key or name or "?",name or "?")
  end
  return v
end

local kinds={world=true,raid=true,party=true,scenario=true,manual=true}
function H.Kill(db,r,sign)
  if kinds[r.kind] and not r.coin and not r.again and not r.hand and tonumber(r.time) then
    local v=bucket(db,r.time,r.charKey,r.char,r.weekEnd)
    v.kills=math.max(0,v.kills+(sign or 1))
  end
end

function H.Run(db,r,sign)
  if ns.RunCounted(r) and tonumber(r.start) and tonumber(r.secs) then
    local v
    if sign<0 then
      v=counted(db,"runs",r.start,r.owner,r.char,r.week)
    else
      v,r.week=bucket(db,r.start,r.owner,r.char)
    end
    v.runs=math.max(0,v.runs+sign)
    v.secs=math.max(0,v.secs+sign*r.secs)
    timed(db,r.start,"secs",sign*r.secs)
  end
end

-- The drop noted for this mount is no longer counted: it is noted anew, or was no drop at all (ns.SetBought).
function H.Undrop(db,id)
  local old=db.drops[tostring(id)]
  if old and tonumber(old.time) and old.time>0 then
    local v=counted(db,"drops",old.time,old.owner,old.char)
    v.drops=math.max(0,v.drops-1)
    timed(db,old.time,"drops",-1)
  end
end

function H.Drop(db,id,t,key,name)
  H.Undrop(db,id)
  local v=bucket(db,t,key,name)
  v.drops=v.drops+1
  timed(db,t,"drops",1)
end

-- Old runs and drops carry only a name: whose it is, when just one character has it.
local function named(db)
  local owners={}
  for _,c in pairs(db.chars or {}) do
    if c.name then
      if owners[c.name]==nil then owners[c.name]=c.guid or false else owners[c.name]=false end
    end
  end
  return owners
end

-- Rows counted under a bare name join the character's own row; the records remember the owner,
-- so a later correction finds the same row.
-- Once: whatever is counted from here on has its owner, and a character forgotten or renamed later
-- must not hand the old rows to a namesake.
local function adopt(db)
  if db.history.owned then return end
  db.history.owned=true
  local owners=named(db)
  for _,list in pairs(db.runs or {}) do
    for _,r in ipairs(list) do r.owner=r.owner or owners[r.char] or nil end
  end
  for _,d in pairs(type(db.drops)=="table" and db.drops or {}) do d.owner=d.owner or owners[d.char] or nil end
  local function join(rows)
    local alone={}
    for key,v in pairs(rows) do
      if key==v.name and owners[key] then alone[key]=v end
    end
    for key,v in pairs(alone) do
      rows[key]=nil
      merge(rows,{[owners[key]]=v})
    end
  end
  join(db.history.total)
  for _,rows in pairs(db.history.weeks) do join(rows) end
end

function H.Init(db)
  cache=nil
  -- the saves are also edited by hand: a broken drop or a history without its parts would stop everything that counts them
  db.drops=type(db.drops)=="table" and db.drops or {}
  for id,d in pairs(db.drops) do
    if type(d)=="table" then d.time=tonumber(d.time) or 0 else db.drops[id]=nil end
  end
  local h=db.history
  if type(h)=="table" and type(h.weeks)=="table" and type(h.total)=="table" then
    rotate(db.history)
    adopt(db)
    return
  end
  db.history={since=time(),start=time(),weeks={},total={}}
  rotate(db.history)
  for _,r in ipairs(db.kills) do H.Kill(db,r) end
  local owners=named(db)
  for _,list in pairs(db.runs or {}) do
    for _,r in ipairs(list) do
      r.owner=r.owner or owners[r.char] or nil
      H.Run(db,r,1)
    end
  end
  -- Drops from before db.drops live only in the log, which is trimmed: keep the ones «Dropped» shows.
  local farmed={}
  for _,m in ipairs(ns.CATALOG.mounts) do
    if m.id and m.p and m.p>0 and m.p<1 then
      farmed[m.id]=true
      if ns.SIDE_TWINS[m.id] then farmed[ns.SIDE_TWINS[m.id]]=true end
    end
  end
  for i=#db.kills,1,-1 do
    local r=db.kills[i]
    local id=r.kind=="mount" and tonumber(r.mountID)
    if id and farmed[id] and not r.bought and (tonumber(r.time) or 0)>0 and not db.drops[tostring(id)] then
      db.drops[tostring(id)]={time=r.time,char=r.char,owner=r.charKey}
    end
  end
  for _,d in pairs(db.drops) do
    d.owner=d.owner or owners[d.char] or nil
    if d.time>0 then
      local v=bucket(db,d.time,d.owner,d.char)
      v.drops=v.drops+1
    end
  end
  adopt(db)   -- old kills may carry only a name too
end

local function gameName(id)   -- the row has left the list since then
  local name=C_MountJournal and C_MountJournal.GetMountInfoByID and C_MountJournal.GetMountInfoByID(tonumber(id) or 0)
  return not (issecretvalue and issecretvalue(name)) and name or nil
end

function H.Date(t) return ns.FullDate(t) end

function H.Summary(week)
  local db=ns.GetDB()
  local h=db.history
  local finish=rotate(h)
  local now=time()
  local lang=ns.CurrentLanguage()
  if cache and cache.week==week and cache.lang==lang and now<cache.untilTime then return cache end
  local s={week=week,lang=lang,untilTime=now+60,chars={},kills=0,secs=0,runs=0,drops=0,
    mounts={},current=0,recent=0,unknown=0,best=0,since=h.since,
    nodrops=(h.drops or 0)==0,avg=(h.secs or 0)>0 and (h.drops or 0)>0 and h.secs/h.drops or nil}
  local rows,people={},{}
  for _,c in pairs(db.chars or {}) do if c.guid then people[c.guid]=c end end
  if not week then merge(rows,h.total) end
  for w,list in pairs(h.weeks) do
    if not week or w==week then merge(rows,list) end
    if w==finish then for _,r in pairs(list) do s.current=s.current+r.drops end end
  end
  for key,r in pairs(rows) do
    if r.kills+r.runs+r.drops>0 then
      local c=people[key]
      if c then r.class,r.name,r.realm=c.classFile,c.name or r.name,c.realm end   -- renamed since it was counted: the name of today
      s.chars[#s.chars+1]=r
      for _,k in ipairs({"kills","secs","runs","drops"}) do s[k]=s[k]+r[k] end
    end
  end
  local same={}
  for _,r in ipairs(s.chars) do same[r.name]=(same[r.name] or 0)+1 end
  for _,r in ipairs(s.chars) do
    if same[r.name]>1 and r.realm then r.name=r.name.."-"..r.realm end   -- namesakes of two realms
  end
  table.sort(s.chars,function(a,b) return a.name<b.name end)
  local days,last,names={},{},{}
  for _,m in ipairs(ns.GetDrops() or {}) do
    names[m.id]=m.name
    if m.time<=0 and not m.bought then s.unknown=s.unknown+1 end
  end
  for id,d in pairs(db.drops or {}) do
    local t=tonumber(d.time) or 0
    if t>0 and (not week or t>=week-WEEK and t<week) then
      if t>now-30*86400 and t<=now then
        s.recent=s.recent+1
        s.untilTime=math.min(s.untilTime,t+30*86400)
      end
      local day=H.Date(t)
      days[day],last[day]=(days[day] or 0)+1,math.max(last[day] or 0,t)
      local name=names[tonumber(id)] or gameName(id) or ("#"..id)
      if week then s.mounts[#s.mounts+1]=name end
      local n=tonumber(d.n)
      if n and n>0 then
        local m={n=n,name=name}
        if not s.fast or n<s.fast.n or n==s.fast.n and name<s.fast.name then s.fast=m end
        if not s.long or n>s.long.n or n==s.long.n and name<s.long.name then s.long=m end
      end
    end
  end
  for day,n in pairs(days) do   -- the same number twice: the later day
    if n>s.best or n==s.best and last[day]>last[s.day] then s.best,s.day=n,day end
  end
  table.sort(s.mounts)
  cache=s
  return s
end

-- A sparse week may contain only an excluded run. Ignore zero balances.
function H.Last(auto)
  local db=ns.GetDB()
  local h=db.history
  local finish=rotate(h)
  if not finish or auto and db.weeklyReport==false then return end
  local latest
  for w,list in pairs(h.weeks) do
    if w<finish and (not latest or w>latest) then
      for _,r in pairs(list) do
        if r.kills+r.drops+r.runs>0 then latest=w break end
      end
    end
  end
  if latest and (not auto or latest>(h.shown or 0)) then return latest end
end

function H.Mounts(n,L)
  local form=n==1 and L.hist_one or L.hist_many
  if ns.CurrentLanguage()=="ruRU" and (n%100<11 or n%100>14) then
    if n%10==1 then form=L.hist_one
    elseif n%10>=2 and n%10<=4 then form=L.hist_few end
  end
  return n.." "..form
end
