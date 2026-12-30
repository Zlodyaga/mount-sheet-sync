-- Seconds throughout. road(previous, next) is a lazy cost matrix, nil = start.
local _, ns = ...
local COMFORT_LOSS = 0.10
local MIN_SAVING = 60
local MAX_SCANS = 100000

local function gain(t, miss)
  local sum = 0
  for id, p in pairs(t.drops) do sum = sum + (miss[id] or 1) * p end
  return sum
end

local function evaluate(order, road, tick)
  local miss, expected, travel, seconds, none, legs, tries, pins = {}, 0, 0, 0, 1, {}, 0, 0
  for i,t in ipairs(order) do
    if tick and i%10 == 0 then tick() end
    if t.pin then pins = pins + 1 end
    local d = road(order[i-1], t)
    legs[i] = d + t.seconds
    travel, seconds = travel + d, seconds + legs[i]
    expected = expected + gain(t, miss)
    for id,p in pairs(t.drops) do
      tries = tries + 1
      miss[id] = (miss[id] or 1) * (1-p)
      none = none * (1-p)
    end
  end
  return {order=order, legs=legs, travel=travel, seconds=seconds, expected=expected, chance=1-none, tries=tries, pins=pins}
end

-- The character played now goes first: any other place in the evening costs one more login, and the order of the others costs nothing.
local function playedFirst(order)
  local out, rest = {}, {}
  for _,t in ipairs(order) do
    local list = t.current and out or rest
    list[#list+1] = t
  end
  for _,t in ipairs(rest) do out[#out+1] = t end
  return out
end

-- The pinned stops alone, each character once, on the shortest road: exact up to six, the nearest next beyond that.
local function pinned(stops, road, tick)
  local best, least
  local function visit(path, used, cost)
    if tick then tick() end
    if #path == #stops then
      if not least or cost < least then best, least = {unpack(path)}, cost end
      return
    end
    local last, stay = path[#path], false
    for i,t in ipairs(stops) do stay = stay or last and not used[i] and t.char == last.char end
    local near, step
    for i,t in ipairs(stops) do
      if not used[i] and (not stay or t.char == last.char) then
        local d = road(last, t)
        if #stops > 6 then
          if not near or d < step then near, step = i, d end
        elseif not least or cost + d < least then
          used[i], path[#path+1] = true, t
          visit(path, used, cost + d)
          used[i], path[#path] = nil, nil
        end
      end
    end
    if near then
      used[near], path[#path+1] = true, stops[near]
      return visit(path, used, cost + step)
    end
  end
  visit({}, {}, 0)
  return playedFirst(best)
end

-- What the pinned stops not visited yet still take after this one.
local function rest(must, from, visited, road)
  local cost, last = 0, from
  for _,t in ipairs(must) do
    if t ~= from and not visited[t] then cost, last = cost + road(last, t) + t.seconds, t end
  end
  return cost
end

-- Each character is played once: everything with one, then the next. Returns the stops that still fit; a pinned one always stays.
local function together(order, road, limit, tick)
  local chars, by, out, left = {}, {}, {}, limit
  for i,t in ipairs(playedFirst(order)) do
    if tick and i%40 == 0 then tick() end
    local c = t.char or 0
    if not by[c] then by[c], chars[#chars+1] = {}, c end
    local list = by[c]
    list[#list+1] = t
  end
  local must, gone = {}, {}
  for _,c in ipairs(chars) do
    for _,t in ipairs(by[c]) do if t.pin then must[#must+1] = t end end
  end
  for _,c in ipairs(chars) do
    for i,t in ipairs(by[c]) do
      if tick and i%12 == 0 then tick() end
      local cost = t.seconds + road(out[#out], t)
      if t.pin or cost + (#must > 0 and rest(must, t, gone, road) or 0) <= left then
        out[#out+1], left, gone[t] = t, left-cost, true
      end
    end
  end
  return out
end

-- Time left between two stops: another one goes where the detour is the shortest, the best chance for its minutes first.
local function fill(order, known, road, limit, tick)
  local used, miss, left, scans = {}, {}, limit, 0
  local function count(t)
    used[t] = true
    for id,p in pairs(t.drops) do miss[id] = (miss[id] or 1)*(1-p) end
  end
  for i,t in ipairs(order) do left = left-t.seconds-road(order[i-1],t) count(t) end
  while scans < MAX_SCANS do
    local first, last = {}, {}
    for i,t in ipairs(order) do
      local c = t.char or 0
      first[c], last[c] = first[c] or i, i
    end
    local pick, at, cost, score = nil, nil, nil, 0
    for _,t in ipairs(known) do
      scans = scans+1
      if tick and scans%80 == 0 then tick() end
      if not used[t] and t.seconds < left then
        -- within what its character does; a character who is not in the plan yet - after the others, the one played now - before them
        local c = t.char or 0
        local new = t.current and 1 or #order+1
        for i=first[c] or new,last[c] and last[c]+1 or new do
          local a,b = order[i-1],order[i]
          local d = t.seconds+road(a,t)+(b and road(t,b)-road(a,b) or 0)
          if d <= left then
            local value = gain(t,miss)/math.max(1,d)
            if value > score then pick,at,cost,score = t,i,d,value end
          end
        end
      end
    end
    if not pick then return end
    table.insert(order,at,pick)
    left = left-cost
    count(pick)
  end
end

-- t.pin - a stop the player has pinned: a condition, not a wish. Another one is taken only while all the pinned still fit after it;
-- if they do not fit by themselves, the plan is just them and r.over says by how many seconds.
function ns.Plan(targets, road, limit, tick)
  limit = limit or math.huge
  local known, time, chance, must = {}, {}, {}, {}
  for _,t in ipairs(targets) do
    if not t.seconds then time[#time+1] = t end
    if not next(t.drops) then chance[#chance+1] = t
    elseif t.seconds then
      known[#known+1] = t
      if t.pin then must[#must+1] = t end
    end
  end
  if #must > 0 then
    must = pinned(must, road, tick)
    local r = evaluate(must, road, tick)
    if r.seconds > limit then
      r.over, r.unknownTime, r.unknownChance = r.seconds-limit, time, chance
      return r
    end
  end
  local best, options = 0, {}
  local function offer(order)
    local r = evaluate(order, road, tick)
    if r.seconds <= limit and r.pins == #must then
      best = math.max(best, r.expected)
      options[#options+1] = r
    end
  end
  local function greedy(weight)
    local order, used, miss, left, scans, gone, pins = {}, {}, {}, limit, 0, {}, #must
    local function fits(t, d)   -- also the pinned ones after it
      return d+t.seconds <= left and (pins == 0 or d+t.seconds+rest(must,t,gone,road) <= left)
    end
    while scans < MAX_SCANS do
      local pick, cost, score = nil, nil, -1
      for i,t in ipairs(known) do
        scans = scans + 1
        if tick and scans % 80 == 0 then tick() end
        if not used[i] then
          local d = road(order[#order], t)
          if fits(t,d) then
            local value = gain(t, miss) / math.max(1, t.seconds + weight*d)
            if value > score then pick, cost, score = i, d+t.seconds, value end
          end
        end
      end
      if not pick then break end
      local t = known[pick]
      used[pick], left, order[#order+1], gone[t] = true, left-cost, t, true
      if t.pin then pins = pins-1 end
      for id,p in pairs(t.drops) do miss[id] = (miss[id] or 1)*(1-p) end
    end
    if scans >= MAX_SCANS then
      -- Input grouped by character and zone. Finish even an unlimited plan in one pass.
      for i,t in ipairs(known) do
        if tick and i%80 == 0 then tick() end
        if not used[i] then
          local d = road(order[#order], t)
          if fits(t,d) then
            order[#order+1], left, gone[t] = t, left-d-t.seconds, true
            if t.pin then pins = pins-1 end
          end
        end
      end
    end
    order = together(order, road, limit, tick)
    -- Adjacent exchange changes only the three incident edges.
    for i=1,#order-1 do
      if tick and i%10 == 0 then tick() end
      local a,b,c,d = order[i-1],order[i],order[i+1],order[i+2]
      if b.char == c.char and road(a,c)+road(c,b)+(d and road(b,d) or 0) <
         road(a,b)+road(b,c)+(d and road(c,d) or 0) then
        order[i],order[i+1] = c,b
      end
    end
    if limit < math.huge then fill(order, known, road, limit, tick) end
    offer(order)
  end
  -- Compare with the best single visit: a cheap detour can otherwise
  -- consume the last minute needed for a much more valuable raid.
  if limit < math.huge then
    local single, value, empty = nil, 0, {}
    local last, spare = must[#must], limit - (#must > 0 and evaluate(must, road).seconds or 0)
    if #must > 0 then offer(must) end
    for i,t in ipairs(known) do
      if tick and i%80 == 0 then tick() end
      if not t.pin and t.seconds + road(last,t) <= spare then
        local v = gain(t, empty)
        if v > value then single, value = t,v end
      end
    end
    if single then
      local order = {unpack(must)}
      order[#order+1] = single
      order = together(order, road, limit, tick)
      fill(order, known, road, limit, tick)
      offer(order)
    end
  else
    offer(known)
  end
  greedy(1)
  greedy(3)
  -- Check alternative starts and subsets exactly for small lists.
  if #known <= 5 and limit < math.huge then
    local function visit(path, used, left)
      offer(path)
      local at, closed = path[#path], {}
      for _,t in ipairs(path) do if t.char ~= at.char then closed[t.char] = true end end
      for i,t in ipairs(known) do
        if not used[i] and not (t.char and closed[t.char]) then
          local cost = t.seconds + road(path[#path], t)
          if cost <= left then
            local copy = {unpack(path)}
            copy[#copy+1], used[i] = t,true
            visit(copy,used,left-cost)
            used[i] = nil
          end
        end
      end
    end
    visit({}, {}, limit)
  end
  if #options == 0 then offer({}) end
  local result, shortest
  for _,r in ipairs(options) do
    if r.expected == best and (not result or r.seconds < result.seconds) then result = r end
  end
  for _,r in ipairs(options) do
    -- Comfort may swap stops, not drop tries there is time for.
    if r.expected >= best*(1-COMFORT_LOSS) and r.tries >= result.tries and
       (not shortest or r.travel < shortest.travel or
        r.travel == shortest.travel and r.expected > shortest.expected) then shortest = r end
  end
  if shortest.travel + MIN_SAVING <= result.travel then result = shortest end
  result.unknownTime, result.unknownChance, result.known = time, chance, #known
  return result
end
