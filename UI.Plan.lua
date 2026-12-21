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

local function targets(all, tick)
  local out, got, chances, access = {}, {}, {}, {}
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
      local hidden = ns.NotFarmed(c.who.key, tonumber(data.generated))
      local function add(item, inst, part, d)
        local id = tonumber(item.id) or ns.Norm(item.mount)
        local p = tonumber(item.p) or chances[item.id] or chances[item.kind.."|"..ns.Norm(item.mount)]
        if not p or p <= 0 or p > 1 then p = nil end
        local key = item.kind..":"..tostring(inst or item.im or item.boss)..":"..(part or "")..(p and "" or "?")
        local t = groups[key]
        if t and inst then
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
        if inst then
          if d and item.d and #d == #item.d then t.diff = item.diff end
          t.d, t.seconds = d, ns.RunAverage(inst,d)
        end
        if p then
          t.drops[id] = 1-(1-(t.drops[id] or 0))*(1-p)
          t.none = t.none*(1-p)
        end
        t.mounts[#t.mounts+1] = ns.Shown(item,"mount")
        t.bosses[#t.bosses+1] = ns.Shown(item,"boss")
      end
      for _,entry in ipairs(c.r.items or {}) do
        tick()
        local item = entry.item
        local side = not ns.SIDE_TWINS[item.id] and (item.faction or sides[item.id])
        local faction = factions[c.who.key]
        if (not side or not faction or side == faction) and not entry.done and not entry.again and item.src ~= "reward" and not got[item.id]
           and not ns.IsNotFarmed(hidden,item) then
          local inst = (item.kind == "raid" or item.kind == "dungeon") and ns.ItemInstance(item) or nil
          if inst and access[inst] == nil then access[inst] = ns.AccessCheck(inst) or {} end
          local gate = access[inst]
          local allowed = not gate or gate.open ~= false
          if gate and gate.open ~= nil and not c.current and not (ns.ACCESS[inst] or {}).account then
            local known = db.personalAccess and db.personalAccess[c.who.key]
            allowed = known and known[inst]
          end
          if allowed then
            if item.sep then
              for i,part in ipairs(ns.PARTS) do
                if not entry.killed[part] then add(item,inst,part,{13+i}) end
              end
            else
              local split = separate[item.im]
              if split then
                -- Mythic-only raid rows also list the dungeon IDs 8 and 23.
                for i=3,1,-1 do
                  local part = ns.PARTS[i]
                  if not split.done and not split.killed[part] and #common(item.d,{13+i}) > 0 then
                    add(item,inst,part,{13+i})
                    break
                  end
                end
              else
                add(item,inst,nil,item.d)
              end
            end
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
  return out
end

local function view(r,tick)
  local cols = P.PlanColumns({
    {key="num",w=38}, {key="boss",flex=1,label="col_boss"},
    {key="mount",flex=1.2,label="col_mount"}, {key="char",w=125,label="plan_char"},
    {key="min",w=68,label="col_min"}, {key="chance",w=74,label="col_drop_chance"},
  }, S.listWidth)
  local avg = string.format("%.3f",r.expected):gsub("0$","")
  if r.expected > 0 and r.expected < 0.0005 then avg = "<0.001" end
  local function decimal(text) return ns.CurrentLanguage() ~= "enUS" and (text:gsub("%.",",")) or text end
  avg = decimal(avg)
  local list = {P.Line(string.format(L.plan_total,math.ceil(r.seconds/60),avg,ns.FormatChance(1,r.chance)))}
  if #r.order == 0 then list[1] = P.Line(L.plan_empty) end
  local function rows(items, title)
    if title and #items > 0 then list[#list+1] = P.Line("|cffffd200"..title.."|r") end
    local last
    for i,t in ipairs(items) do
      tick()
      local place = P.Safe(ns.Shown(t.item,"place"))
      local label = t.zone or place
      if not title and label ~= last then
        list[#list+1] = P.Line("|cffffd200"..label.."|r")
        last = label
      end
      local boss = P.Safe(table.concat(t.bosses,", "))
      local mount = P.Safe(table.concat(t.mounts,", "))
      local secs = t.seconds
      if not title then secs = r.legs[i] end
      local diff = t.part and (GetDifficultyInfo(({N=14,H=15,M=16})[t.part]) or t.part) or P.ShortDiff(t.diff or t.item.diff)
      local tip = {place,boss,diff,mount,t.name}
      if not title and (i == 1 and not t.current or i > 1 and items[i-1].char ~= t.char) then
        tip[#tip+1] = string.format(L.plan_switch, decimal(string.format("%.1f",(SWITCH+ALT_TRAVEL)/60)))
      end
      list[#list+1] = P.PlanPlace({plan=true,cols=cols,stripe=i%2==0,tip=tip,
        values={num=not title and tostring(i) or "", boss=diff.." "..boss, mount=mount,char=t.name,
          min=secs and "~"..(secs<600 and decimal(string.format("%.1f",secs/60)) or math.floor(secs/60+0.5)) or "?",
          chance=ns.FormatDropChance(1-t.none) or "?"}}, t.item)
    end
  end
  rows(r.order)
  rows(r.unknownTime,L.plan_time)
  -- A target without a time and without a chance is listed once, under the time.
  local shown, rest = {}, {}
  for _,t in ipairs(r.unknownTime) do shown[t] = true end
  for _,t in ipairs(r.unknownChance) do
    if not shown[t] then rest[#rest+1] = t end
  end
  rows(rest,L.plan_chance)
  return {list=list,plan=true,cols=cols}
end

function UI.StartPlan()
  generation = generation+1
  S.planView = nil
  if P.TAB_KEYS[S.frame.selectedTab] ~= "plan" then return end
  local token, n = generation, 0
  local function tick()
    n = n+1
    if n%60 == 0 then coroutine.yield() end
  end
  local job = coroutine.create(function()
    local items = targets(ns.GetAllRemaining(),tick)
    return view(ns.Plan(items,matrix(),minutes > 0 and minutes*60 or nil,tick),tick)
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
  S.planBar = CreateFrame("Frame",nil,S.toolbar)
  S.planBar:SetAllPoints()
  local prev, updates = nil, {}
  for _,v in ipairs({15,30,60,120,0,"plan_one","plan_all"}) do
    local b = Skin.Chip(S.planBar,22)
    if prev then b:SetPoint("LEFT",prev,"RIGHT",6,0) else b:SetPoint("LEFT",4,0) end
    prev = b
    local function update()
      b:SetText(type(v)=="string" and L[v] or v==0 and L.plan_free or tostring(v).." "..L.unit_min)
      b:SetWidth(b.label:GetStringWidth()+20)
      Skin.ChipState(b,v==minutes or v==(everyone and "plan_all" or "plan_one"))
    end
    update()
    updates[#updates+1],P.relabel[#P.relabel+1] = update,update
    b:SetScript("OnClick",function()
      if type(v)=="number" then minutes=v else everyone=v=="plan_all" end
      for _,fn in ipairs(updates) do fn() end
      S.listBox:ScrollToBegin()
      UI.StartPlan()
      UI.Refresh()
    end)
  end
end
