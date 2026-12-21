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
  local rows=h.total
  if finish then
    week=week or finish+math.floor((t-finish)/WEEK+1)*WEEK
    if week>=finish-52*WEEK then
      rows=h.weeks[week] or {}
      h.weeks[week]=rows
    end
  end
  return row(rows,key or name or "?",name or "?")
end

-- Time per mount compares only what was counted since the history began: older drops have no
-- measured runs behind them (Runs.lua keeps a limited list), so they would make the time too short.
local function timed(db,t,k,n)
  local h=db.history
  if h.start and t>=h.start then h[k]=(h[k] or 0)+n end
end

local kinds={world=true,raid=true,party=true,scenario=true,manual=true}
function H.Kill(db,r)
  if kinds[r.kind] and not r.coin and tonumber(r.time) then
    local v=bucket(db,r.time,r.charKey,r.char,r.weekEnd)
    v.kills=v.kills+1
  end
end

function H.Run(db,r,sign)
  if ns.RunCounted(r) and tonumber(r.start) and tonumber(r.secs) then
    local v=bucket(db,r.start,r.owner,r.char)
    v.runs=v.runs+sign
    v.secs=v.secs+sign*r.secs
    timed(db,r.start,"secs",sign*r.secs)
  end
end

function H.Drop(db,id,t,key,name)
  local old=db.drops[tostring(id)]
  if old and tonumber(old.time) and old.time>0 then
    local v=bucket(db,old.time,old.owner,old.char)
    v.drops=v.drops-1
    timed(db,old.time,"drops",-1)
  end
  local v=bucket(db,t,key,name)
  v.drops=v.drops+1
  timed(db,t,"drops",1)
end

function H.Init(db)
  cache=nil
  if db.history then rotate(db.history) return end
  db.history={since=time(),start=time(),weeks={},total={}}
  rotate(db.history)
  for _,r in ipairs(db.kills) do H.Kill(db,r) end
  -- Old runs carry only a name. Resolve it only when unambiguous and
  -- remember the choice on the run so later edits hit the same bucket.
  local owners={}
  for _,c in pairs(db.chars or {}) do
    if c.guid and c.name then
      if owners[c.name]==nil then owners[c.name]=c.guid else owners[c.name]=false end
    end
  end
  for _,list in pairs(db.runs or {}) do
    for _,r in ipairs(list) do
      r.owner=r.owner or owners[r.char] or nil
      H.Run(db,r,1)
    end
  end
  for _,d in pairs(db.drops or {}) do
    if tonumber(d.time) and d.time>0 then
      local v=bucket(db,d.time,d.owner,d.char)
      v.drops=v.drops+1
    end
  end
end

function H.Date(t)
  local l=ns.CurrentLanguage()
  return date(l=="enUS" and "%m/%d/%Y" or (l=="ruRU" or l=="deDE") and "%d.%m.%Y" or "%d/%m/%Y",t)
end

function H.Summary(week)
  local db=ns.GetDB()
  local h=db.history
  local finish=rotate(h)
  local now=time()
  local lang=ns.CurrentLanguage()
  if cache and cache.week==week and cache.lang==lang and now<cache.untilTime then return cache end
  local s={week=week,lang=lang,untilTime=now+60,chars={},kills=0,secs=0,runs=0,drops=0,
    mounts={},current=0,recent=0,unknown=0,best=0,since=h.since,
    avg=(h.secs or 0)>0 and (h.drops or 0)>0 and h.secs/h.drops or nil}
  local rows,classes={},{}
  for _,c in pairs(db.chars or {}) do if c.guid then classes[c.guid]=c.classFile end end
  if not week then merge(rows,h.total) end
  for w,list in pairs(h.weeks) do
    if not week or w==week then merge(rows,list) end
    if w==finish then for _,r in pairs(list) do s.current=s.current+r.drops end end
  end
  for key,r in pairs(rows) do
    if r.kills+r.runs+r.drops>0 then
      r.class=classes[key]
      s.chars[#s.chars+1]=r
      for _,k in ipairs({"kills","secs","runs","drops"}) do s[k]=s[k]+r[k] end
    end
  end
  table.sort(s.chars,function(a,b) return a.name<b.name end)
  local days,names={},{}
  for _,m in ipairs(ns.GetDrops() or {}) do
    names[m.id]=m.name
    if m.time<=0 then s.unknown=s.unknown+1 end
  end
  for id,d in pairs(db.drops or {}) do
    local t=tonumber(d.time) or 0
    if t>0 and (not week or t>=week-WEEK and t<week) then
      if t>now-30*86400 and t<=now then
        s.recent=s.recent+1
        s.untilTime=math.min(s.untilTime,t+30*86400)
      end
      local day=H.Date(t)
      days[day]=(days[day] or 0)+1
      if days[day]>s.best then s.best,s.day=days[day],day end
      local name=names[tonumber(id)] or ("#"..id)
      if week then s.mounts[#s.mounts+1]=name end
      local n=tonumber(d.n)
      if n and n>0 then
        local m={n=n,name=name}
        if not s.fast or n<s.fast.n then s.fast=m end
        if not s.long or n>s.long.n then s.long=m end
      end
    end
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
