local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local L, Skin = P.L, P.Skin
local SWITCH, ALT_TRAVEL, UNKNOWN_TRAVEL = 90, 240, 300
local minutes, everyone, generation = 30, false, 0

local function public(value)
  if not (issecretvalue and issecretvalue(value)) then return value end
end

local function position()
  local map = public(C_Map.GetBestMapForUnit("player"))
  if not map then return end
  local pos = C_Map.GetPlayerMapPosition and C_Map.GetPlayerMapPosition(map, "player")
  local x,y
  if public(pos) then x,y = pos:GetXY() end
  return {map=map,x=public(x),y=public(y),continent=P.Mz.Continent(map)}
end

local function matrix()
  local ok, start = pcall(position)
  if not ok then start = nil end
  return function(a,b)
    if a and a.char ~= b.char or not a and not b.current then
      return SWITCH + ALT_TRAVEL
    end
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

-- Besides the stops: what the plan has to leave out. closed - raids the story keeps shut for this character,
-- unseen - characters whose access nobody has checked yet, rest - mounts without an entrance or an estimate.
local function targets(all, tick)
  local out, got, chances, access, repeats = {}, {}, {}, {}, {}
  local skipped = {closed={}, unseen={}, rest={}}
  local data, db = MountSheetSyncSheet or {}, ns.GetDB()
  for _,id in ipairs(db.collection and db.collection.ids or {}) do
    got[id] = true
    if ns.SIDE_TWINS[id] then got[ns.SIDE_TWINS[id]] = true end
  end
  for _,m in ipairs(data.mounts or {}) do
    local p = tonumber(m.p)
    if p and p > 0 and p <= 1 then
      chances[m.kind.."|"..ns.Norm(m.mount)] = p
      if m.id then chances[m.id] = p end
    end
  end
  local sides, factions = {}, {}
  for _,m in ipairs(db.collection and db.collection.mounts or {}) do
    if m.faction and not ns.SIDE_TWINS[m.id] then
      sides[m.id] = m.faction == 0 and "Horde" or "Alliance"
    end
  end
  for key,info in pairs(db.chars or {}) do factions[info.guid or key] = info.faction end
  for char,c in ipairs(all) do
    if c.current or everyone and c.who.key ~= "?" then
      local groups, separate = {}, {}
      for _,entry in ipairs(c.r.items or {}) do
        if entry.item.sep and entry.item.im then separate[entry.item.im] = entry end
      end
      local hidden, shut = ns.NotFarmed(c.who.key, tonumber(data.generated)), {}
      local function chance(item)
        local p = tonumber(item.p) or chances[item.id] or chances[item.kind.."|"..ns.Norm(item.mount)]
        return p and p > 0 and p <= 1 and p or nil
      end
      local function leaveOut(item, inst)
        if not ((ns.RunGuess(item) or inst and ns.RunAverage(inst,item.d)) and chance(item)) then
          skipped.rest[#skipped.rest+1] = item
        elseif c.current then
          local place, diff = placeOf({item=item})
          local key = place.."|"..diff   -- Antorus: one mount on every difficulty, the other on mythic only
          local t = shut[key]
          if not t then
            t = {item=item, none=1, mounts={}, bosses={}}
            shut[key], skipped.closed[#skipped.closed+1] = t,t
          end
          t.none = t.none*(1-chance(item))
          t.mounts[#t.mounts+1], t.bosses[#t.bosses+1] = ns.Shown(item,"mount"), ns.Shown(item,"boss")
        elseif not (ns.ACCESS[inst] or {}).account and not (db.personalAccess and db.personalAccess[c.who.key]) and not shut.unseen then
          shut.unseen, skipped.unseen[#skipped.unseen+1] = true, P.Safe(c.name)
        end
      end
      local function add(item, inst, part, d)
        local id = tonumber(item.id) or ns.Norm(item.mount)
        local p = chance(item)
        local key = item.kind..":"..tostring(inst or item.im or item.boss)..":"..(part or "")..(p and "" or "?")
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
          t = {char=char, current=c.current, name=P.Safe(c.name), inst=inst, part=part, item=item,
               drops={}, mounts={}, bosses={}, none=1, index=#out+1}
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
        local boss, listed = ns.Shown(item,"boss"), nil
        for _,other in ipairs(t.bosses) do listed = listed or other == boss end   -- Malygos drops two mounts
        if not listed then t.bosses[#t.bosses+1] = boss end
      end
      for _,entry in ipairs(c.r.items or {}) do
        tick()
        local item = entry.item
        local side = not ns.SIDE_TWINS[item.id] and (item.faction or sides[item.id])
        local faction = factions[c.who.key]
        local wanted = (not side or not faction or side == faction) and item.src ~= "reward" and not got[item.id]
          and not ns.IsNotFarmed(hidden,item)
        -- No lockout: one character repeats it as well as all of them, so one stop - the first one's.
        local other = entry.repeatable and repeats[ns.AttemptKey(item)]
        if wanted and not entry.done and not entry.againAt and not other then
          local inst = (item.kind == "raid" or item.kind == "dungeon") and ns.ItemInstance(item) or nil
          if inst and access[inst] == nil then access[inst] = ns.AccessCheck(inst) or {} end
          local gate = access[inst]
          local allowed = not gate or gate.open ~= false
          if gate and gate.open ~= nil and not c.current and not (ns.ACCESS[inst] or {}).account then
            local known = db.personalAccess and db.personalAccess[c.who.key]
            allowed = known and known[inst]
          end
          if allowed then
            if entry.repeatable then repeats[ns.AttemptKey(item)] = true end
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
  return out, skipped
end

local function decimal(text)
  return ns.CurrentLanguage() ~= "enUS" and (text:gsub("%.",",")) or text
end

local function short(secs)
  return secs < 600 and decimal(string.format("%.1f",secs/60)) or tostring(math.floor(secs/60+0.5))
end

-- One row is one stop: where to go, whom to kill, how long it takes with the road, the chance.
local function view(r, items, road, tick, skipped, budget)
  local cols = P.PlanColumns({
    {key="num",w=30}, {key="place",flex=1.25,label="plan_where"}, {key="boss",flex=0.9,label="col_boss"},
    {key="mount",flex=1.1,label="col_mount"}, {key="min",w=62,label="col_min",tip="tip_plan_min"},
    {key="chance",w=112,label="plan_chance",tip="tip_plan_chance"},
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
        list[#list+1] = P.Line("|cffffd200"..t.name.."|r"..(switch > 0 and "  |cff8c8c8c"..
          string.format(L.plan_switch,short(switch)).."|r" or ""))
      end
    end
    local tip = {place..(diff ~= "" and " - "..diff or ""), boss, mount,
      string.format(L.plan_leg, short(t.seconds), short(math.max(0,secs-t.seconds))),
      t.runs > 0 and string.format(L.plan_runs,t.runs) or L.plan_guess}
    list[#list+1] = P.PlanPlace({plan=true,cols=cols,stripe=i%2==0,tip=tip,values={
      num=tostring(i), place=place..(diff ~= "" and " |cff8c8c8c"..diff.."|r" or ""), boss=boss, mount=mount,
      min=t.runs > 0 and "~"..short(secs) or "|cff8c8c8c~"..short(secs).."|r", chance=ns.FormatDropChance(1-t.none) or "?"}}, t.item)
  end
  local head
  if #r.order > 0 then
    head = string.format(L.plan_total,#r.order,tries,math.ceil(r.seconds/60),chars,ns.FormatChance(1,r.chance))
  else
    local best, cost
    for _,t in ipairs(items) do
      if t.seconds and next(t.drops) then
        local secs = t.seconds+road(nil,t)
        if not cost or secs < cost then best,cost = t,secs end
      end
    end
    if best then head = string.format(L.plan_empty,math.floor((budget or minutes*60)/60),(placeOf(best)),math.ceil(cost/60))
    else
      local shown = 0
      for _,c in ipairs(ns.RosterList()) do if ns.IsListed(c.key) then shown = shown+1 end end
      head = (everyone or shown < 2) and L.plan_none or L.plan_other
    end
  end
  table.insert(list,1,P.Line(head))
  local function note(text) list[#list+1] = P.Line("|cff8c8c8c"..text.."|r") end
  -- A click on such a row tells the next step of the story (UI.Route.lua).
  if skipped and #skipped.closed > 0 then
    list[#list+1] = P.Line("|cffffd200"..L.plan_closed.."|r")
    for i,t in ipairs(skipped.closed) do
      local place, diff = placeOf(t)
      local values = {num="", place=place..(diff ~= "" and " "..diff or ""), min="",
        boss=P.Safe(table.concat(t.bosses,", ")), mount=P.Safe(table.concat(t.mounts,", ")), chance=ns.FormatDropChance(1-t.none) or "?"}
      local tip = {values.place, values.boss, values.mount, L.plan_closed}
      for key,text in pairs(values) do values[key] = "|cff8c8c8c"..text.."|r" end
      list[#list+1] = P.PlanPlace({plan=true,closed=true,cols=cols,stripe=i%2==0,tip=tip,values=values}, t.item)
    end
  end
  if skipped and #skipped.unseen > 0 then 
    note(string.format(L.plan_unseen,table.concat(skipped.unseen,", ")))
    list[#list].tip = skipped.unseen   -- a long list does not fit into the line
  end
  -- Bosses with an unknown wait or time only pad a plan: say how many mounts were left out, by kind.
  local seen, count = {}, {}
  local function leave(item, name)
    local kind = item.kind == "world" and "kind_world" or item.kind == "rare" and "kind_rare"
      or item.kind == "dungeon" and "kind_dungeon" or "plan_current"
    if not seen[name] then seen[name], count[kind] = true, (count[kind] or 0)+1 end
  end
  for _,part in ipairs({r.unknownTime,r.unknownChance}) do
    for _,t in ipairs(part) do
      for _,name in ipairs(t.mounts) do leave(t.item,name) end
    end
  end
  for _,item in ipairs(skipped and skipped.rest or {}) do leave(item,ns.Shown(item,"mount")) end
  local parts = {}
  for _,kind in ipairs({"plan_current","kind_dungeon","kind_world","kind_rare"}) do
    if count[kind] then parts[#parts+1] = L[kind].." - "..count[kind] end
  end
  if #parts > 0 then note(string.format(L.plan_rest,table.concat(parts,", "))) end
  return {list=list,plan=true,cols=cols}
end

P.PlanView = view   -- for the example of the tour

-- The evening's clock: from "Start" (or the first click for directions) the plan fits into what is left, also after a kill
-- and on another character (the saved settings are common to the account). Half an hour after the end it is forgotten.
local FORGET = 1800
local clock = {}
local function finish()
  local plan = ns.GetDB().plan
  local at = type(plan) == "table" and minutes > 0 and tonumber(plan.finish) or nil
  if at and time() >= at+FORGET then plan.finish = nil return end
  return at
end
local function save(at)
  ns.GetDB().plan = {min=minutes, all=everyone or nil, finish=minutes > 0 and at or nil}
  if clock.update then clock.update() end
end
function UI.PlanGo()
  if S.demo or minutes == 0 or finish() then return end
  save(time()+minutes*60)
end

-- What the plan was made from: after a kill or a new list it is made again.
local function stamp()
  local kills, data = ns.GetDB().kills or {}, MountSheetSyncSheet or {}
  local last = kills[#kills]
  local at = finish()
  return tostring(at and at-time() < 60).."|"..(ns.HiddenText() or "").."|"..#kills.."|"..tostring(last and last.id).."|"..tostring(data.generated).."|"..tostring(ns.WeekEnd())
end

function UI.PlanCheck()
  if S.planView and S.planStamp ~= stamp() then UI.StartPlan() end
end

function UI.StartPlan()
  if clock.update then clock.update() end
  generation = generation+1
  S.planView, S.planStamp = nil, stamp()
  if P.TAB_KEYS[S.frame.selectedTab] ~= "plan" then return end
  local token, n = generation, 0
  local function tick()
    n = n+1
    if n%60 == 0 then coroutine.yield() end
  end
  local at = finish()
  local budget = at and at-time() or minutes > 0 and minutes*60 or nil
  local job = coroutine.create(function()
    if at and budget < 60 then
      return {plan=true, list={P.Line("|cffffd200"..string.format(L.plan_over,date("%H:%M",at)).."|r")}}
    end
    local items, skipped = targets(ns.GetAllRemaining(),tick)
    local road = matrix()
    local v = view(ns.Plan(items,road,budget,tick),items,road,tick,skipped,budget)
    P.AddHiddenLine(v.list)
    return v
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

function UI.PlanButtons()
  local saved = ns.GetDB().plan
  if type(saved) == "table" then minutes, everyone = tonumber(saved.min) or minutes, saved.all == true end
  S.planBar = CreateFrame("Frame",nil,S.toolbar)
  S.planBar:SetAllPoints()
  local prev, updates = nil, {}
  S.planChips = {}
  for _,v in ipairs({15,30,60,120,0,"plan_one","plan_all"}) do
    local b = Skin.Chip(S.planBar,22)
    if prev then b:SetPoint("LEFT",prev,"RIGHT",6,0) else b:SetPoint("LEFT",4,0) end
    prev = b
    S.planChips[#S.planChips+1] = b
    local function update()
      b:SetText(type(v)=="string" and L[v] or v==0 and L.plan_free or tostring(v).." "..L.unit_min)
      b:SetWidth(b.label:GetStringWidth()+20)
      Skin.ChipState(b,v==minutes or v==(everyone and "plan_all" or "plan_one"))
    end
    update()
    updates[#updates+1],P.relabel[#P.relabel+1] = update,update
    b:SetScript("OnClick",function()
      -- A new time while the clock runs counts from now; without the clock (or after its end) it waits for the start.
      local at = finish()
      if type(v)=="number" then
        minutes=v
        at = at and at > time() and time()+v*60 or nil
      else everyone=v=="plan_all" end
      save(at)
      for _,fn in ipairs(updates) do fn() end
      S.listBox:ScrollToBegin()
      UI.StartPlan()
      UI.Refresh()
    end)
  end
  local go = Skin.Chip(S.planBar,22)
  go:SetPoint("RIGHT",-4,0)
  local label = S.planBar:CreateFontString(nil,"OVERLAY","MSSFontGold")
  label:SetPoint("RIGHT",go,"LEFT",-8,0)
  S.planGo, S.planUntil = go, label
  function clock.update()
    local at = finish()
    go:SetShown(minutes > 0)
    go:SetText(at and L.plan_stop or L.plan_start)
    go:SetWidth(go.label:GetStringWidth()+20)
    Skin.ChipState(go,at ~= nil)
    label:SetText(at and string.format(L.plan_until,date("%H:%M",at)) or "")
  end
  clock.update()
  P.relabel[#P.relabel+1] = clock.update
  P.AttachTooltip(go,"plan_clock","tip_plan_clock")
  go:SetScript("OnClick",function()
    if finish() then save(nil) else UI.PlanGo() end
    UI.StartPlan()
    UI.Refresh()
  end)
end
