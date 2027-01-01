local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local L, Skin = P.L, P.Skin
local SWITCH, ALT_TRAVEL, UNKNOWN_TRAVEL = 90, 240, 300
local minutes, everyone, generation = 30, false, 0

local function public(value)
  if issecretvalue and issecretvalue(value) then return nil end
  return value
end

-- The raid or dungeon the player is in. The map there belongs to no zone: outside of it is its entrance.
local function inside()
  local inst, _, diff = ns.RunsWhere()
  local e = inst and ns.ENTRANCES[inst]
  if e then return {map=e.map,x=e.x,y=e.y,continent=P.Mz.Continent(e.map),inst=inst,diff=diff} end
end

local function position()
  local here = inside()
  if here then return here end
  local map = public(C_Map.GetBestMapForUnit("player"))
  if not map then return end
  local pos = C_Map.GetPlayerMapPosition and C_Map.GetPlayerMapPosition(map, "player")
  local x,y
  if public(pos) then x,y = pos:GetXY() end
  return {map=map,x=public(x),y=public(y),continent=P.Mz.Continent(map)}
end

local function raid(t)
  return t.inst or t.item and t.item.im
end

local function isHere(start, t)
  if not start or not start.inst or t.inst ~= start.inst or not t.current then return false end
  local fits = not start.diff or not t.d or #t.d == 0
  for _,d in ipairs(t.d or {}) do fits = fits or d == start.diff end
  return true, fits
end

local function matrix(items)
  local ok, start = pcall(position)
  if not ok then start = nil end
  -- A run already begun takes what is left of it: the raid the player stands in must not drop out of a short evening.
  local run = ns.GetDB().runOpen
  local began = type(run) == "table" and start and run.inst == start.inst and run.owner == ns.GetPlayer().key and tonumber(run.start)
  began = began and began + (tonumber(run.away) or 0)   -- the time out of the game is not the raid's
  for _,t in ipairs(items) do
    local here, fits = isHere(start,t)
    if here and fits and began and t.seconds then
      t.here, t.seconds = true, math.min(t.seconds,math.max(60,t.seconds-(time()-began)))
    end
  end
  local function road(a,b)
    if a and a.char ~= b.char or not a and not b.current then
      -- back to the character played now: a login, and it still stands where it stood
      return SWITCH + (b.current and road(nil,b) or ALT_TRAVEL)
    end
    if not a then
      local here, fits = isHere(start,b)
      if here then return fits and 0 or 30 end
    end
    if a and raid(a) and raid(a) == raid(b) then return 30 end   -- out, the other difficulty or size, in again: also where the map is not known
    local from = a or start
    if not from or not from.map or not b.map then return UNKNOWN_TRAVEL end
    if from.map == b.map then
      if not from.x or not from.y then return 90 end
      return 30 + math.ceil(150 * math.sqrt((b.x-from.x)^2 + (b.y-from.y)^2))
    end
    -- Access.lua: Emerald Welcome opens the portal from Valdrakken.
    if from.map == 2112 and b.inst == 1207 and (ns.GetDB().access or {})[1207] then return 120 end
    if from.continent and from.continent == b.continent then return 180 end
    return 360
  end
  return road
end

local function zone(t)
  local e = ns.ENTRANCES[t.inst]
  if not e then return end
  t.map,t.x,t.y = e.map,e.x,e.y
  local ok, continent, name = pcall(function()
    return P.Mz.Continent(e.map), C_Map.GetMapInfo(e.map).name
  end)
  if ok then t.continent,t.zone = public(continent),public(name) end
end

-- A broad difficulty filter and a narrower one can share the narrower run.
local function common(a,b)
  if not a or #a == 0 then return b end
  if not b or #b == 0 then return a end
  local ids = {}
  for _,x in ipairs(a) do
    for _,y in ipairs(b) do
      if x == y then ids[#ids+1] = x end
    end
  end
  return ids
end

local function placeOf(t)
  local diff = t.part and (GetDifficultyInfo(({N=14,H=15,M=16})[t.part]) or t.part) or P.ShortDiff(t.diff or t.item.diff)
  return P.Safe(ns.Shown(t.item,"place")), P.Safe(diff or "")
end

-- The player's marks (right click on a row), in db.plan: pin - always in the plan, skip - not before the daily reset (when it ends).
-- A mark is put on the stop, not on a boss: the character, the place, the difficulty - whoever is still alive there.
local function saved()
  local db = ns.GetDB()
  if type(db.plan) ~= "table" then db.plan = {} end
  return db.plan
end
local function marks(name)
  local plan = ns.GetDB().plan
  local list = type(plan) == "table" and plan[name]
  return type(list) == "table" and list or {}
end
local function skips()
  local list, n = marks("skip"), 0
  for key,till in pairs(list) do
    if time() >= (tonumber(till) or 0) then list[key] = nil else n = n+1 end
  end
  return list, n
end
local function stopKey(c, item, inst, part)
  return c.who.key.."|"..tostring(item.kind).."|"..tostring(inst or item.im or item.boss).."|"..(part or ns.RaidSize(item) or "")
end
local function instanceOf(item)
  return (item.kind == "raid" or item.kind == "dungeon") and ns.ItemInstance(item) or nil
end

-- Besides the stops: what the plan has to leave out. closed - places behind a story where the character has not been yet (Access.lua:
-- whether the way is open the game does not say), one row a place for all of them; rest - mounts without an entrance or an estimate,
-- early - { "name - how many" } raids and dungeons it is too early for (Basics.lua), from - the lowest level that opens one of them,
-- any - somebody has a raid or a dungeon within reach, done or not, unwanted - how many raid and dungeon mounts the ticks of the settings leave out,
-- today - skipped till the daily reset, idle - pinned, but nothing is left there now, other - pins of characters not in this plan.
local function targets(all, tick)
  local out, got, chances, shut, repeats = {}, {}, {}, {}, {}
  local skipped = {closed={}, rest={}, today={}, idle={}, other=0, early={}, unwanted=0}
  local unwanted = {}
  local data, db = MountSheetSyncSheet or {}, ns.GetDB()
  local pins, skip = marks("pin"), skips()
  for _,id in ipairs(db.collection and db.collection.ids or {}) do
    got[id] = true
    if ns.SIDE_TWINS[id] then got[ns.SIDE_TWINS[id]] = true end
  end
  for id,d in pairs(type(db.drops) == "table" and db.drops or {}) do   -- in the bags, not learned yet: nobody needs it any more
    if type(d) == "table" and d.bag and time()-(tonumber(d.time) or 0) < 43200 and tonumber(id) then got[tonumber(id)] = true end
  end
  for id in pairs(type(db.bought) == "table" and db.bought or {}) do   -- "acquired": learned, or marked while in the bags
    if tonumber(id) then got[tonumber(id)] = true end
  end
  for _,m in ipairs(data.mounts or {}) do
    local p = tonumber(m.p)
    if p and p > 0 and p <= 1 then
      chances[m.kind.."|"..ns.Norm(m.mount)] = p
      if m.id then chances[m.id] = p end
    end
  end
  local sides, people = {}, {}
  for _,m in ipairs(db.collection and db.collection.mounts or {}) do
    if m.faction and not ns.SIDE_TWINS[m.id] then
      sides[m.id] = m.faction == 0 and "Horde" or "Alliance"
    end
  end
  for key,info in pairs(db.chars or {}) do people[info.guid or key] = info end
  local function takesPart(c) return c.current or everyone and c.who.key ~= "?" end
  local function untried(c, inst) return (ns.ACCESS[inst] or {}).been and not ns.HasBeen(people[c.who.key],inst) end
  local marked = next(pins) or next(skip)
  if marked then
    for _,c in ipairs(all) do
      for _,entry in ipairs(takesPart(c) and c.r.items or {}) do
        -- A run without a lockout is planned for one character: for the one the player has marked.
        local key = entry.repeatable and stopKey(c,entry.item,instanceOf(entry.item))
        if key and (pins[key] or skip[key]) and not untried(c,instanceOf(entry.item)) then
          local run = ns.AttemptKey(entry.item)
          repeats[run] = repeats[run] or c.who.key
        end
      end
    end
  end
  for char,c in ipairs(all) do
    if takesPart(c) then
      local from, count = ns.FirstLevel(c.r.early)
      if from then
        skipped.early[#skipped.early+1] = P.Safe(c.name).." - "..count
        skipped.from = math.min(skipped.from or from,from)
      end
      for _,e in ipairs(c.r.skipped or {}) do
        local key = e.unwanted and not e.done and not e.later and e.item.src ~= "reward" and (e.item.kind == "raid" or e.item.kind == "dungeon") and ns.RowKey(e.item)
        if key and not unwanted[key] then unwanted[key], skipped.unwanted = true, skipped.unwanted+1 end
      end
      for _,e in ipairs(c.r.items or {}) do   -- Timewalking is open to everybody from level 10: no place to plan
        skipped.any = skipped.any or (e.item.kind == "raid" or e.item.kind == "dungeon") and ns.DiffWords(e.item) ~= "Timewalking" and ns.LevelNeed(e.item) ~= nil
      end
      local groups, separate = {}, {}
      for _,entry in ipairs(c.r.items or {}) do
        if entry.item.sep and entry.item.im then separate[entry.item.im] = entry end
      end
      local hidden, info = ns.NotFarmed(c.who.key, tonumber(data.generated)), people[c.who.key] or {}
      local function chance(item)
        local p = tonumber(item.p) or ns.IsSure(item) and 1 or chances[item.id] or chances[item.kind.."|"..ns.Norm(item.mount)]
        return p and p > 0 and p <= 1 and p or nil
      end
      local function leaveOut(item, inst)
        if not ((ns.RunGuess(item) or inst and ns.RunAverage(inst,item.d)) and chance(item)) then
          skipped.rest[#skipped.rest+1] = item
        else
          local place, diff = placeOf({item=item})
          local key = place.."|"..diff   -- Antorus: one mount on every difficulty, the other on mythic only
          local t = shut[key]
          if not t then
            t = {item=item, inst=inst, none=1, mounts={}, bosses={}, who={}, had={}}
            shut[key], skipped.closed[#skipped.closed+1] = t,t
          end
          if not t.who[c.who.key] then t.who[c.who.key], t.who[#t.who+1] = true, P.Safe(c.name) end
          t.me = t.me or c.current
          local row = ns.AttemptKey(item)
          if not t.had[row] then
            t.had[row], t.none = true, t.none*(1-chance(item))
            t.mounts[#t.mounts+1], t.bosses[#t.bosses+1] = ns.Shown(item,"mount"), ns.Shown(item,"boss")
          end
        end
      end
      local function add(item, inst, part, d)
        local id = tonumber(item.id) or ns.Norm(item.mount)
        local p = chance(item)
        -- 10 and 25 of an old raid are two runs: each has its own mount (Sartharion). Which of them it is this week - below.
        local size = ns.RaidSize(item) or ""
        local key = item.kind..":"..tostring(inst or item.im or item.boss)..":"..(part or "")..size..(p and "" or "?")
        local t = groups[key]
        local run = inst or (item.kind == "raid" or item.kind == "dungeon") and item.im
        if t and run then
          local ids = common(t.d,d)
          if ids and #ids == 0 and d and #d > 0 then
            key = key..":"..table.concat(d,",")
            t = groups[key]
          else
            d = ids
          end
        end
        if not t then
          t = {char=char, current=c.current, name=P.Safe(c.name), colored=P.ClassColored(c.name,c.classFile), inst=inst, part=part, item=item,
               drops={}, mounts={}, bosses={}, none=1, index=#out+1, key=stopKey(c,item,inst,part), size=size ~= "" and size or nil}
          t.pin, t.skip = pins[t.key] and true or nil, skip[t.key] and true or nil
          zone(t)
          groups[key],out[#out+1] = t,t
        end
        if run then
          if d and item.d and #d == #item.d then t.diff = item.diff end
          -- Own runs first; until there is one, the estimate for the farthest of the bosses.
          local guess = ns.RunGuess(item)
          if guess then t.guess = math.max(t.guess or 0,guess) end
          local avg, n
          if inst then avg, n = ns.RunAverage(inst,d) end
          t.d, t.seconds, t.runs = d, avg or t.guess, avg and n or 0
        end
        if p then
          t.drops[id] = 1-(1-(t.drops[id] or 0))*(1-p)
          t.none = t.none*(1-p)
        end
        t.mounts[#t.mounts+1] = ns.Shown(item,"mount")
        local rule = ns.DropRule(item)
        if rule then t.rules = (t.rules and t.rules.."\n" or "")..rule end
        local boss, listed = ns.Shown(item,"boss"), nil
        for _,other in ipairs(t.bosses) do listed = listed or other == boss end   -- Malygos drops two mounts
        if not listed then t.bosses[#t.bosses+1] = boss end
      end
      for _,entry in ipairs(c.r.items or {}) do
        tick()
        local item = entry.item
        local side = not ns.SIDE_TWINS[item.id] and (item.faction or sides[item.id])
        local wanted = (not side or not info.faction or side == info.faction) and item.src ~= "reward" and not got[item.id]
          and not ns.IsNotFarmed(hidden,item)
        -- No lockout: one character repeats it as well as all of them, so one stop - the first one's.
        local owner = entry.repeatable and repeats[ns.AttemptKey(item)]
        if wanted and not entry.done and not entry.againAt and (not owner or owner == c.who.key) then
          local inst = instanceOf(item)
          if not untried(c,inst) then
            if entry.repeatable then repeats[ns.AttemptKey(item)] = c.who.key end
            if item.sep then
              for i,part in ipairs(ns.PARTS) do
                if not entry.killed[part] then add(item,inst,part,{13+i}) end
              end
            else
              local split = separate[item.im]
              if split then
                -- Mythic-only raid rows also list the dungeon IDs 8 and 23.
                -- One visit with the other boss where it still lives; where it is dead, this boss alone.
                local own, shared
                for i=3,1,-1 do
                  if #common(item.d,{13+i}) > 0 then
                    own = own or i
                    if not shared and not split.done and not split.killed[ns.PARTS[i]] then shared = i end
                  end
                end
                local i = shared or own
                if i then add(item,inst,ns.PARTS[i],{13+i}) end
              else
                add(item,inst,nil,item.d)
              end
            end
          else
            leaveOut(item,inst)
          end
        end
      end
    end
  end
  table.sort(out,function(a,b)
    if a.char ~= b.char then return a.char < b.char end
    if a.continent ~= b.continent then return (a.continent or -1) < (b.continent or -1) end
    if a.map ~= b.map then return (a.map or -1) < (b.map or -1) end
    return a.index < b.index
  end)
  -- An old raid has one lockout for both of its sizes: a week it is the one or the other. The pinned one, else the better chance, else the
  -- first; one skipped for today does not stand in the way. The other is named in the tip of the stop.
  local sizes, single = {}, {}
  for _,t in ipairs(out) do
    local raid = t.size and not t.skip and t.char.."|"..tostring(t.inst or t.item.im)
    local i = raid and sizes[raid]
    local other = i and single[i]
    if not other then
      single[#single+1] = t
      if raid then sizes[raid] = #single end
    else
      local same = (t.pin or false) == (other.pin or false)
      if same and t.none < other.none-1e-9 or not same and t.pin then single[i], t, other = t, other, t end
      other.either = t
    end
  end
  out = single
  if not marked then return out, skipped end
  local stay, present = {}, {}
  for _,t in ipairs(out) do
    present[t.key] = true
    if t.either then present[t.either.key] = true end   -- pinned too: its boss is alive
    local list = t.skip and skipped.today or stay
    list[#list+1] = t
  end
  for _,c in ipairs(all) do
    if takesPart(c) then
      local rows = {}
      for _,entry in ipairs(c.r.items or {}) do rows[#rows+1] = entry.item end
      for _,item in ipairs(c.r.marked or {}) do rows[#rows+1] = item end   -- the program has the kill already
      for _,item in ipairs(rows) do
        local inst = instanceOf(item)
        for i=0,#ns.PARTS do
          local part = ns.PARTS[i]
          local key = stopKey(c,item,inst,part)
          local t = present[key]
          if pins[key] and not t and not untried(c,inst) then
            t = {key=key, item=item, part=part, name=P.Safe(c.name), current=c.current, pin=true, idle=true, bosses={}, mounts={}}
            present[key], skipped.idle[#skipped.idle+1] = t,t
          end
          if type(t) == "table" then
            local boss, listed = ns.Shown(item,"boss"), nil
            for _,other in ipairs(t.bosses) do listed = listed or other == boss end
            if not listed then t.bosses[#t.bosses+1] = boss end
            t.mounts[#t.mounts+1] = ns.Shown(item,"mount")
          end
        end
      end
    else
      for key in pairs(pins) do
        if type(key) == "string" and key:sub(1,#c.who.key+1) == c.who.key.."|" then skipped.other = skipped.other+1 end
      end
    end
  end
  return stay, skipped
end

local function decimal(text)
  return ns.CurrentLanguage() ~= "enUS" and (text:gsub("%.",",")) or text
end

local function short(secs)
  return secs < 600 and decimal(string.format("%.1f",secs/60)) or tostring(math.floor(secs/60+0.5))
end

local GREY, GOLD, GREEN, LEFT_OUT = "|cff8c8c8c", "|cffffd200", "|cff7fdc7f", 15
local icon = P.MediaIcon
local PIN = icon("Pin","255:210:0")

local function stopName(t)
  local place, diff = placeOf(t)
  return place..(diff ~= "" and " "..diff or "")
end

local function withName(t)
  return stopName(t)..((everyone or not t.current) and " ("..t.name..")" or "")
end

-- "Karazhan (Eira), Ulduar (Eira), +2"
local function names(list)
  local out = {}
  for i=1,math.min(#list,2) do out[i] = withName(list[i]) end
  if #list > 2 then out[3] = "+"..(#list-2) end
  return table.concat(out,", ")
end

-- What some more time is worth: the same calculation with 10, 20, 30 minutes more - the first that raises the shown chance.
local function offer(r, items, road, budget, tick)
  if not budget or r.over or #r.order >= (r.known or 0) then return end
  local had = {}
  for _,t in ipairs(r.order) do had[t] = true end
  for extra=10,30,10 do
    local more = ns.Plan(items,road,budget+extra*60,tick)
    local before, after = ns.FormatChance(1,r.chance), ns.FormatChance(1,more.chance)
    if more.expected > r.expected and more.chance > r.chance and before ~= after then
      local new, gone, stays = {}, {}, {}
      for _,t in ipairs(more.order) do
        stays[t] = true
        if not had[t] then new[#new+1] = t end
      end
      for _,t in ipairs(r.order) do if not stays[t] then gone[#gone+1] = t end end
      local what = #gone > 0 and string.format(L.plan_instead,names(new),names(gone)) or names(new)
      local text = string.format(L.plan_more,extra,before,after,what)
      local tip = {string.format(L.plan_add,extra),text}
      for _,t in ipairs(new) do
        tip[#tip+1] = withName(t).." - "..(ns.FormatDropChance(1-t.none) or "?")
      end
      tip[#tip+1] = L.tip_plan_more
      return {band=true, text=GREEN..text.."|r", label=string.format(L.plan_add,extra)..": "..after, more=extra, tip=tip}
    end
  end
end

-- For the column: without what follows the boss ("/ Challenger's Cache"), as in "Remaining"; the tooltip has it whole.
local function bossesOf(t)
  local out = {}
  for i, boss in ipairs(t.bosses) do out[i] = P.ShortBoss(boss) end
  return out
end
local function room(cols, key)
  for _,c in ipairs(cols) do if c.key == key then return c.w end end
end

-- The rows below the route: who was left out and why, as {title, rows}. A right click brings a stop back or pins it.
local function outside(r, items, road, cols, skipped, tick)
  local out, count = {}, 0
  local function put(title, list, format, all)
    if #list == 0 then return end
    local closed = title == L.plan_closed or nil
    all = all or #list
    count = count+all
    title = title:find("%%d") and string.format(title,all) or title
    out[#out+1] = {cols=cols, text=title, values={place="|cffd8c98f"..title.."|r"}}
    for i,t in ipairs(list) do
      local v, tip = format(t)
      for key,text in pairs(v) do v[key] = GREY..text.."|r" end
      v.num = t.pin and PIN or ""
      out[#out+1] = P.PlanPlace({plan=true,out=true,quiet=true,closed=closed and {me=t.me},stop=t.key and t,cols=cols,stripe=i%2==0,tip=tip,values=v}, t.item)
      out[#out].ruleTip = t.rules
    end
    if all > #list then out[#out+1] = {cols=cols, values={place=GREY..string.format(L.plan_out_rest,all-#list).."|r"}} end
  end
  local function cells(t)
    local place, boss, mount = stopName(t), P.Safe(table.concat(t.bosses,", ")), P.Safe(table.concat(t.mounts,", "))
    local who = t.name and (everyone or not t.current) and t.name or nil
    local v = {place=(who and who..": " or "")..place, boss=P.NamesIn(bossesOf(t),room(cols,"boss")), mount=P.NamesIn(t.mounts,room(cols,"mount")), min="", chance=t.none and ns.FormatDropChance(1-t.none) or ""}
    return v, {place..(who and " - "..who or ""), boss, mount}
  end
  local function run(t)
    local v, tip = cells(t)
    if t.seconds then
      local way = road(nil,t)
      v.min = "~"..short(t.seconds+way)
      tip[#tip+1] = string.format(L.plan_leg,short(t.seconds),short(way))
    end
    if t.skip then tip[#tip+1] = L.tip_plan_skipped end
    return v, tip
  end
  put(L.plan_out_skip,skipped.today,run)
  local used, late, all = {}, {}, 0
  for _,t in ipairs(r.order) do used[t] = true end
  local function worth(t) return (1-t.none)/math.max(1,t.seconds) end   -- the best chance per minute first
  for _,t in ipairs(items) do   -- the first of them only, in one pass: with all the characters there are thousands
    if t.seconds and next(t.drops) and not used[t] then
      tick()
      all = all+1
      local at = #late+1
      while at > 1 and worth(t) > worth(late[at-1]) do at = at-1 end
      if at <= LEFT_OUT then
        table.insert(late,at,t)
        late[LEFT_OUT+1] = nil
      end
    end
  end
  put(L.plan_out_time,late,run,all)
  -- A click on such a row tells what opens the way (UI.Route.lua).
  put(L.plan_closed,skipped.closed,function(t)
    t.name = t.who[1]..(#t.who > 1 and " +"..(#t.who-1) or "")
    local v, tip = cells(t)
    if #t.who > 1 then tip[1] = stopName(t).." - "..table.concat(t.who,", ") end
    tip[#tip+1] = L.tip_plan_closed
    return v, tip
  end)
  put(L.plan_out_idle,skipped.idle,function(t)
    local v, tip = cells(t)
    tip[#tip+1] = L.tip_plan_idle
    return v, tip
  end)
  return out, count
end

-- The list of the tab out of its parts: "Not in the plan" opens by a click (remembered), by itself - only when there is no route.
local function compose(v)
  local list, plan = {}, ns.GetDB().plan
  local open = type(plan) == "table" and plan.out
  if type(open) ~= "boolean" then open = v.empty end
  v.open = open and true or false
  local function put(rows) for _,row in ipairs(rows) do list[#list+1] = row end end
  put(v.top)
  if v.count > 0 then
    -- it is about the whole plan, not about the last character: on the level of the names, but quiet
    local title = string.format(L.plan_out,v.count)
    list[#list+1] = {head=true, cols=v.cols, fold=function() UI.PlanFold() end, tip={title,L.tip_plan_out}, values={},
      text=icon(open and "ArrowDown" or "ArrowRight","179:170:149").." |cffb3aa95"..title.."|r"}
    if open then put(v.out) end
  end
  put(v.notes)
  if not S.demo then P.AddHiddenLine(list) end
  P.AddMovesLine(list,v.unwanted)
  return {list=list,plan=true,cols=v.cols,parts=v}
end

-- One row is one stop: where to go, whom to kill, how long it takes with the road, the chance.
local function view(r, items, road, tick, skipped, budget)
  local cols = P.PlanColumns({
    {key="num",w=36}, {key="place",flex=1,label="plan_where"}, {key="boss",flex=1,label="col_boss",rule=true},
    {key="mount",flex=1.35,label="col_mount"}, {key="min",w=50,right=true,label="col_min",tip="tip_plan_min"},
    {key="chance",w=106,right=true,bold=true,label="plan_chance",tip="tip_plan_chance"},
  }, S.listWidth)
  local list, tries, chars, last = {}, 0, 0, nil
  for i,t in ipairs(r.order) do
    tick()
    local place, diff = placeOf(t)
    local boss, mount = P.Safe(table.concat(t.bosses,", ")), P.Safe(table.concat(t.mounts,", "))
    local secs, switch = r.legs[i], 0
    tries = tries + #t.mounts
    if last ~= t.char then
      if last or not t.current then switch = SWITCH+ALT_TRAVEL end
      last, chars, secs = t.char, chars+1, secs-switch
      if everyone or switch > 0 then
        list[#list+1] = {head=true, cols=cols, text=t.colored or t.name, values=switch > 0 and
          {boss=GREY..L.plan_switch.."|r", min=GREY.."~"..short(switch).."|r"} or {}}
      end
    end
    local tip = {place..(diff ~= "" and " - "..diff or ""), boss, mount,
      string.format(L.plan_leg, short(t.seconds), short(math.max(0,secs-t.seconds))),
      t.runs > 0 and string.format(L.plan_runs,t.runs) or L.plan_guess}
    if t.here then tip[#tip+1] = L.tip_plan_here end
    if t.pin then tip[#tip+1] = L.tip_plan_pinned end
    if t.either then tip[#tip+1] = string.format(L.plan_either,ns.DiffOf(t.either.item),table.concat(t.either.mounts,", ")) end
    list[#list+1] = P.PlanPlace({plan=true,stop=t.key and t,cols=cols,stripe=i%2==0,tip=tip,values={
      num=tostring(i)..(t.pin and PIN or ""), place=place..(diff ~= "" and " "..GREY..diff.."|r" or ""), boss=P.NamesIn(bossesOf(t),room(cols,"boss")), mount="|cffc9a0ff"..P.NamesIn(t.mounts,room(cols,"mount")).."|r",
      min=t.runs > 0 and "~"..short(secs) or GREY.."~"..short(secs).."|r", chance=ns.FormatDropChance(1-t.none) or "?"}}, t.item)
    list[#list].ruleTip = t.rules   -- of every boss of the stop
  end
  local head, extra
  if r.over then
    -- The pinned stops alone take longer than there is time for.
    head = "|cffff9a4d"..string.format(L.plan_pins_over,math.ceil(r.seconds/60),math.ceil(r.over/60)).."|r"
    local add = math.ceil(r.over/300)*5
    extra = {band=true, text=GREEN..string.format(L.plan_add,add).."|r", label=string.format(L.plan_add,add), more=add, tip={string.format(L.plan_add,add),L.tip_plan_more}}
  elseif #r.order > 0 then
    head = string.format(L.plan_total,"|cffffd24a"..ns.FormatChance(1,r.chance).."|r",#r.order,tries,math.ceil(r.seconds/60),chars)
  else
    local best, cost
    for _,t in ipairs(items) do
      if t.seconds and next(t.drops) then
        local secs = t.seconds+road(nil,t)
        if not cost or secs < cost then best,cost = t,secs end
      end
    end
    if best then head = string.format(L.plan_empty,math.ceil((budget or minutes*60)/60),(placeOf(best)),math.ceil(cost/60))
    else
      local shown = 0
      for _,c in ipairs(ns.RosterList()) do if ns.IsListed(c.key) then shown = shown+1 end end
      head = skipped and skipped.from and not skipped.any and string.format(L.left_allearly,skipped.from) or skipped and #skipped.today > 0 and L.plan_all_skipped or (everyone or shown < 2) and L.plan_none or L.plan_other
    end
  end
  extra = extra or offer(r,items,road,budget,tick)
  if extra then table.insert(list,1,extra) end
  table.insert(list,1,{band=true,text=head})   -- the result: above the column names, it is no row of the route (UI.PlanBand)
  local notes, out, left = {}, {}, 0
  local function note(text) notes[#notes+1] = P.Line(GREY..text.."|r") end
  if skipped then
    out, left = outside(r,items,road,cols,skipped,tick)
    if skipped.other > 0 then note(string.format(L.plan_pins_other,skipped.other)) end
  end
  if skipped and #skipped.early > 0 then
    note(string.format(L.plan_early,table.concat(skipped.early,", ")))
    notes[#notes].tip = skipped.early
  end
  -- Bosses with an unknown wait or time only pad a plan: say how many mounts were left out, by kind.
  local seen, count = {}, {}
  local function leave(item, name)
    local kind = item.kind == "world" and "kind_world" or item.kind == "rare" and "kind_rare"
      or item.kind == "dungeon" and "kind_dungeon" or ns.NeedsGroup(item) and "kind_party" or "kind_raid"
    if not seen[name] then seen[name], count[kind] = true, (count[kind] or 0)+1 end
  end
  for _,part in ipairs({r.unknownTime,r.unknownChance}) do
    for _,t in ipairs(part) do
      for _,name in ipairs(t.mounts) do leave(t.item,name) end
    end
  end
  for _,item in ipairs(skipped and skipped.rest or {}) do leave(item,ns.Shown(item,"mount")) end
  local parts = {}
  for _,kind in ipairs({"kind_party","kind_raid","kind_dungeon","kind_world","kind_rare"}) do
    if count[kind] then parts[#parts+1] = L[kind].." - "..count[kind] end
  end
  if #parts > 0 then note(string.format(L.plan_rest,table.concat(parts,", "))) end
  return compose({top=list,out=out,count=left,notes=notes,cols=cols,empty=#r.order == 0,over=r.over,unwanted=skipped and skipped.unwanted})
end

P.PlanView = view   -- for the example of the tour

-- The evening's clock: from "Start" (or the first click for directions) the plan fits into what is left, also after a kill
-- and on another character (the saved settings are common to the account). Half an hour after the end it is forgotten.
-- "Pause" keeps what is left (plan.rest) until "Continue" or a click for directions; the next day it is forgotten too.
local FORGET, PAUSE = 1800, 12*3600
local clock = {}
local function finish()
  local plan = ns.GetDB().plan
  local at = type(plan) == "table" and minutes > 0 and tonumber(plan.finish) or nil
  if at and time() >= at+FORGET then plan.finish = nil return end
  return at
end
local function paused()
  local plan = ns.GetDB().plan
  local rest = type(plan) == "table" and minutes > 0 and tonumber(plan.rest) or nil
  if rest and time() >= (tonumber(plan.paused) or 0)+PAUSE then plan.rest, plan.paused = nil, nil return end
  return rest
end
local function save(at, rest)
  local plan = saved()
  if minutes == 0 then at, rest = nil, nil end
  plan.min, plan.all, plan.finish = minutes, everyone or nil, at
  plan.rest, plan.paused = rest, rest and time() or nil
  if clock.update then clock.update() end
  UI.PlanBadge()
end
function UI.PlanGo()
  if S.demo or minutes == 0 or finish() then return end
  save(time()+(paused() or minutes*60))
end
function UI.PlanPause()
  local at, rest = finish(), paused()
  if S.demo or not rest and not (at and at > time()) then return end
  save(rest and time()+rest or nil, not rest and at-time() or nil)
  UI.StartPlan(true)
  UI.Refresh()
end

--- The clock for the button at the minimap: seconds left (0 - over), when it ends (nil - paused) and when it is forgotten. nil - no clock.
function ns.PlanClock()
  local at, rest = finish(), paused()
  if at then return math.max(0,at-time()), at, at+FORGET end
  if rest then return rest, nil, (tonumber(ns.GetDB().plan.paused) or 0)+PAUSE end
end

-- A click on "Add 10 min": the evening gets longer; one that is over goes on from this moment.
function UI.PlanMore(extra)
  if S.demo then return end
  local at, rest = finish(), paused()
  if at and at <= time() then at = time()+extra*60
  else minutes, at, rest = minutes+extra, at and at+extra*60, rest and rest+extra*60 end
  save(at,rest)
  if clock.chips then clock.chips() end
  S.listBox:ScrollToBegin()
  UI.StartPlan(true)
  UI.Refresh()
end

-- "Pin" / "Skip today" and back (the menu of a row). The first skipped stop opens "Not in the plan": it is there now.
function UI.PlanMark(name, key, on)
  if S.demo or not key then return end
  local plan = saved()
  if type(plan[name]) ~= "table" then plan[name] = {} end
  if name == "skip" then
    plan.skip[key] = on and time()+(ns.UntilDaily() or 86400) or nil
    if on and plan.out == nil then plan.out = true end
  else
    plan.pin[key] = on and true or nil
  end
  UI.StartPlan(true)
end

function UI.PlanFold()
  local v = S.planView and S.planView.parts
  if S.demo or not v then return end
  saved().out = not v.open
  S.planView = compose(v)
  UI.Refresh()
end

-- The moment of the daily reset. The clock of the computer and the server's differ by seconds: only a jump is a new day.
local dailyAt
local function daily()
  local left = ns.UntilDaily()
  local at = left and time()+left
  if at and not (dailyAt and math.abs(at-dailyAt) < 3600) then dailyAt = at end
  return dailyAt or "?"
end

-- "Achievements" is on the screen: the row goes to the earned ones.
S.story = 0
local watch = CreateFrame("Frame")
ns.Listen(watch,"ACHIEVEMENT_EARNED")
watch:SetScript("OnEvent",function()
  S.story = S.story+1
  UI.RequestRefresh()
end)

-- What the plan was made from: after a kill, a new mount, a new list or a reset it is made again.
local function stamp()
  local db, data = ns.GetDB(), MountSheetSyncSheet or {}
  local kills, own, drops = db.kills or {}, type(db.collection) == "table" and db.collection or {}, 0
  for _ in pairs(type(db.drops) == "table" and db.drops or {}) do drops = drops+1 end
  local last, at = kills[#kills], finish()
  local _, skipped = skips()
  local made = S.planView and S.planView.parts
  local step = made and made.over and 60 or 300   -- pinned stops do not fit: the minutes that are missing have to be right
  return table.concat({tostring(at and at <= time()), at and math.ceil((at-time())/step) or paused() or "-", ns.HiddenText() or "", ns.rev, #kills, tostring(last and last.id), tostring(data.generated),
    tostring(ns.WeekEnd()), daily(), skipped, #(own.ids or {}), drops}, "|")
end

function UI.PlanCheck()
  if S.planView and S.planStamp ~= stamp() then UI.StartPlan(true) end
end

-- keep - the old list stays on the screen until the new one is ready: a mark must not throw the player to the top,
-- another time must not blink with an empty one (all the characters - a dozen frames).
function UI.StartPlan(keep)
  if clock.update then clock.update() end
  generation = generation+1
  S.planView, S.planStamp = keep and S.planView or nil, stamp()
  if P.TAB_KEYS[S.frame.selectedTab] ~= "plan" then return end
  local token, n = generation, 0
  local function tick()
    n = n+1
    if n%60 == 0 then coroutine.yield() end
  end
  local at = finish()
  local budget = at and at-time() or paused() or minutes > 0 and minutes*60 or nil
  local job = coroutine.create(function()
    if at and budget <= 0 then
      return {plan=true, list={{band=true, text=GOLD..string.format(L.plan_over,date("%H:%M",at)).."|r"},
        {band=true, text=GREEN..string.format(L.plan_add,10).."|r", label=string.format(L.plan_add,10), more=10, tip={string.format(L.plan_add,10),L.tip_plan_more}}}}
    end
    local items, skipped = targets(ns.GetAllRemaining(),tick)
    local road = matrix(items)
    return view(ns.Plan(items,road,budget,tick),items,road,tick,skipped,budget)
  end)
  local function step()
    if token ~= generation or not S.frame:IsShown() then return end
    local ok,result = coroutine.resume(job)
    if not ok then error(result) end
    if result then
      S.planView = result
      UI.Refresh()
    else C_Timer.After(0,step) end
  end
  C_Timer.After(0,step)
end

-- The line between the buttons and the column names: what the plan gives, and on the right what ten minutes more would give.
local BAND = 28
local band
function UI.PlanBand(view)
  if not view.plan then
    if band then band:Hide() end
    return 0
  end
  if not band then
    band = CreateFrame("Frame",nil,S.groupParent)
    band:SetPoint("TOPLEFT",6,-P.TOOLBAR_HEIGHT)
    band:SetPoint("RIGHT",-6,0)
    band:SetHeight(BAND)
    band.text = band:CreateFontString(nil,"OVERLAY","MSSFontBody")
    band.text:SetPoint("LEFT",4,0)
    band.text:SetJustifyH("LEFT")
    band.text:SetWordWrap(false)
    band.more = Skin.Chip(band,22)
    band.more.label:SetTextColor(0.498,0.863,0.498)   -- green: what it gives, not a filter that is on
    band.more:SetPoint("RIGHT",-4,0)
    band.more:SetScript("OnClick",function(self) UI.PlanMore(self.elem.more) end)
    band.more:SetScript("OnEnter",function(self)
      GameTooltip:SetOwner(self,"ANCHOR_LEFT")
      GameTooltip:SetText(self.elem.tip[1],1,0.82,0)
      for i=2,#self.elem.tip do GameTooltip:AddLine(self.elem.tip[i],1,1,1,true) end
      GameTooltip:Show()
    end)
    band.more:SetScript("OnLeave",function() GameTooltip:Hide() end)
    S.planBand = band
  end
  local head, extra
  for _,row in ipairs(view.list) do
    if row.band and row.more then extra = row elseif row.band then head = row end
  end
  clock.update()
  band.text:SetText(head and head.text or "")
  band.more.elem = extra
  band.more:SetShown(extra ~= nil)
  if extra then
    band.more:SetText(extra.label)
    band.more:SetWidth(band.more.label:GetStringWidth()+24)
  end
  band.text:SetPoint("RIGHT",extra and band.more or band,extra and "LEFT" or "RIGHT",-12,0)
  band:Show()
  return BAND
end

function UI.PlanButtons()
  local plan = ns.GetDB().plan
  if type(plan) == "table" then minutes, everyone = tonumber(plan.min) or minutes, plan.all == true end
  S.planBar = CreateFrame("Frame",nil,S.toolbar)
  S.planBar:SetAllPoints()
  local prev, updates = nil, {}
  function clock.chips() for _,fn in ipairs(updates) do fn() end end
  S.planChips = {}
  for _,v in ipairs({15,30,60,120,0,"plan_one","plan_all"}) do
    local b = Skin.Chip(S.planBar,22)
    if prev then b:SetPoint("LEFT",prev,"RIGHT",6,0) else b:SetPoint("LEFT",4,0) end
    prev = b
    S.planChips[#S.planChips+1] = b
    local function update()
      -- "Add 10 min" is shown on the nearest smaller time: "30+10 min"; a click on it goes back to 30.
      local added = type(v)=="number" and v > 0 and minutes > v and minutes < (({[15]=30,[30]=60,[60]=120})[v] or math.huge) and minutes-v
      b:SetText(type(v)=="string" and L[v] or v==0 and L.plan_free or tostring(v)..(added and "+"..added or "").." "..L.unit_min)
      b:SetWidth(b.label:GetStringWidth()+20)
      Skin.ChipState(b,added or v==minutes or v==(everyone and "plan_all" or "plan_one"))
    end
    update()
    updates[#updates+1],P.relabel[#P.relabel+1] = update,update
    b:SetScript("OnClick",function()
      -- A new time while the clock runs counts from now; without the clock (or after its end) it waits for the start.
      local at, rest = finish(), paused()
      if type(v)=="number" then
        minutes=v
        at, rest = at and at > time() and time()+v*60 or nil, rest and v*60
      else everyone=v=="plan_all" end
      save(at,rest)
      clock.chips()
      S.listBox:ScrollToBegin()
      UI.StartPlan(true)
      UI.Refresh()
    end)
  end
  local go = Skin.Button(S.planBar,90,24)   -- the main thing to do here, not one more filter
  go:SetPoint("RIGHT",-4,0)
  local hold = Skin.Button(S.planBar,64,24)
  hold:SetPoint("RIGHT",go,"LEFT",-6,0)
  hold:SetScript("OnClick",function() UI.PlanPause() end)
  local label = S.planBar:CreateFontString(nil,"OVERLAY","MSSFontGold")
  S.planGo, S.planHold, S.planUntil = go, hold, label
  local stops   -- what the button says: the clock may have been forgotten since it was drawn
  function clock.update()
    local at, rest = finish(), paused()
    stops = (at or rest) ~= nil
    go:SetShown(minutes > 0)
    go:SetText(stops and L.plan_stop or L.plan_start)
    hold:SetShown(rest ~= nil or at ~= nil and at > time())
    hold:SetText(rest and L.plan_resume or L.plan_pause)
    Skin.Quiet(hold,not rest)   -- before the width: the red one has a larger font
    hold:SetWidth(math.max(64,hold:GetFontString():GetStringWidth()+22))
    -- red while there is a route to start on; a plan still being made keeps the look it had
    local v = S.planView and S.planView.parts
    if v then clock.empty = v.empty end
    Skin.Quiet(go,stops or clock.empty or false)
    if S.syncButton then UI.SyncLook() end
    go:SetWidth(math.max(90,go:GetFontString():GetStringWidth()+24))
    label:SetText(at and string.format(L.plan_until,date("%H:%M",at)) or rest and string.format(L.plan_left,math.ceil(rest/60)) or "")
    -- a narrow window: the buttons come first, the time is on the button at the minimap too
    local room = S.fullWidth-36-16-go:GetWidth()-(hold:IsShown() and hold:GetWidth()+6 or 0)
    for _,b in ipairs(S.planChips) do room = room-b:GetWidth()-6 end
    label:SetShown(label:GetStringWidth() <= room)
    label:SetPoint("RIGHT",hold:IsShown() and hold or go,"LEFT",-8,0)
  end
  clock.update()
  P.relabel[#P.relabel+1] = clock.update
  P.AttachTooltip(go,"plan_clock","tip_plan_clock")
  P.AttachTooltip(hold,"plan_pause","tip_plan_pause")
  -- "Start" also leads: the way to the first place, or whom to log in on.
  local function lead()
    for _,e in ipairs(S.planView and S.planView.list or {}) do
      if e.plan and e.stop and not e.out then
        if not e.stop.current then ns.Print(string.format(L.plan_first_other,e.stop.name))
        elseif e.route then P.ShowRoute(e) end
        return
      end
    end
  end
  go:SetScript("OnClick",function()
    if stops then save(nil) else UI.PlanGo() lead() end
    UI.StartPlan(true)
    UI.Refresh()
  end)
end
