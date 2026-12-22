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
  local miss, expected, travel, seconds, none, legs, tries = {}, 0, 0, 0, 1, {}, 0
  for i,t in ipairs(order) do
    if tick and i%10 == 0 then tick() end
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
  return {order=order, legs=legs, travel=travel, seconds=seconds, expected=expected, chance=1-none, tries=tries}
end

-- Each character is played once: everything with one, then the next. Returns the stops that still fit.
local function together(order, road, limit)
  local chars, by, out, left = {}, {}, {}, limit
  for _,t in ipairs(order) do
    local c = t.char or 0
    if not by[c] then by[c], chars[#chars+1] = {}, c end
    local list = by[c]
    list[#list+1] = t
  end
  for _,c in ipairs(chars) do
    for _,t in ipairs(by[c]) do
      local cost = t.seconds + road(out[#out], t)
      if cost <= left then out[#out+1], left = t, left-cost end
    end
  end
  return out
end

function ns.Plan(targets, road, limit, tick)
  limit = limit or math.huge
  local known, time, chance = {}, {}, {}
  for _,t in ipairs(targets) do
    if not t.seconds then time[#time+1] = t end
    if not next(t.drops) then chance[#chance+1] = t
    elseif t.seconds then known[#known+1] = t end
  end
  local best, options = 0, {}
  local function offer(order)
    local r = evaluate(order, road, tick)
    if r.seconds <= limit then
      best = math.max(best, r.expected)
      options[#options+1] = r
    end
  end
  local function greedy(weight)
    local order, used, miss, left, scans = {}, {}, {}, limit, 0
    while scans < MAX_SCANS do
      local pick, cost, score = nil, nil, -1
      for i,t in ipairs(known) do
        scans = scans + 1
        if tick and scans % 80 == 0 then tick() end
        if not used[i] then
          local d = road(order[#order], t)
          if d+t.seconds <= left then
            local value = gain(t, miss) / math.max(1, t.seconds + weight*d)
            if value > score then pick, cost, score = i, d+t.seconds, value end
          end
        end
      end
      if not pick then break end
      local t = known[pick]
      used[pick], left, order[#order+1] = true, left-cost, t
      for id,p in pairs(t.drops) do miss[id] = (miss[id] or 1)*(1-p) end
    end
    if scans >= MAX_SCANS then
      -- Input grouped by character and zone. Finish even an unlimited plan in one pass.
      for i,t in ipairs(known) do
        if tick and i%80 == 0 then tick() end
        if not used[i] then
          local cost = t.seconds + road(order[#order], t)
          if cost <= left then order[#order+1], left = t, left-cost end
        end
      end
    end
    order = together(order, road, limit)
    -- Adjacent exchange changes only the three incident edges.
    for i=1,#order-1 do
      if tick and i%10 == 0 then tick() end
      local a,b,c,d = order[i-1],order[i],order[i+1],order[i+2]
      if b.char == c.char and road(a,c)+road(c,b)+(d and road(b,d) or 0) <
         road(a,b)+road(b,c)+(d and road(c,d) or 0) then
        order[i],order[i+1] = c,b
      end
    end
    offer(order)
  end
  -- Compare with the best single visit: a cheap detour can otherwise
  -- consume the last minute needed for a much more valuable raid.
  if limit < math.huge then
    local single, value, empty = nil, 0, {}
    for i,t in ipairs(known) do
      if tick and i%80 == 0 then tick() end
      if t.seconds + road(nil,t) <= limit then
        local v = gain(t, empty)
        if v > value then single, value = t,v end
      end
    end
    if single then offer({single}) end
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
  result.unknownTime, result.unknownChance = time, chance
  return result
end
