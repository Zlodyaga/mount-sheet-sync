--[[
Mount Sheet Sync — попытки из Rarity (3.0.7)

Rarity (и его продолжение Rarity: Collector's Edition — тот же глобальный объект Rarity) хранит попытки игрока по
названию предмета, а номера заклинания и предмета маунта — в своей встроенной базе, которую AceDB раскладывает в
Rarity.db.profile.groups. Берём оттуда только число попыток (данные самого игрока); код и база Rarity не копируются.
Маунт находим через C_MountJournal.GetMountFromSpell / GetMountFromItem и переносим число в нашу строку «Попыток»,
если у Rarity больше. Маунт, у которого строк несколько (падает с разных боссов), пропускаем: у Rarity одно число на все
источники, делить его не на чем — такое игрок правит сам на вкладке «Попытки».

/mss rarity — показать, что перенесётся; /mss rarity ok — перенести (как правка числа: ns.SetAttempts).
]]

local _, ns = ...
local L = ns.L

local SHOW = 15   -- строк в предпросмотре, остальное — «…и ещё N»

local function RarityMounts()
  local R = _G.Rarity
  local profile = type(R) == "table" and type(R.db) == "table" and R.db.profile
  local groups = type(profile) == "table" and profile.groups
  return type(groups) == "table" and type(groups.mounts) == "table" and groups.mounts or nil
end

local function MountOf(item)
  if not C_MountJournal then
    return nil
  end
  local id
  if tonumber(item.spellId) and C_MountJournal.GetMountFromSpell then
    id = C_MountJournal.GetMountFromSpell(tonumber(item.spellId))
  end
  if not tonumber(id) and tonumber(item.itemId) and C_MountJournal.GetMountFromItem then
    id = C_MountJournal.GetMountFromItem(tonumber(item.itemId))
  end
  return tonumber(id)
end

--- Что перенести из Rarity: { { entry = строка ns.GetAttemptsList(), from = наше число, to = у Rarity } } и сколько
--- маунтов пропущено (несколько строк). nil — Rarity не включён.
function ns.RarityPlan()
  local items = RarityMounts()
  if not items or not ns.GetAttemptsList then
    return nil
  end
  local byMount = {}
  for _, e in ipairs(ns.GetAttemptsList()) do
    local id = tonumber(e.id)
    if id then
      byMount[id] = byMount[id] or {}
      table.insert(byMount[id], e)
    end
  end
  -- у Rarity на один маунт бывает несколько записей (старая и новая под другим названием) — берём наибольшее число
  local best = {}
  for _, item in pairs(items) do
    local n = type(item) == "table" and tonumber(item.attempts)
    if n and n > 0 then
      local ok, id = pcall(MountOf, item)
      id = ok and id and not byMount[id] and ns.SIDE_TWINS[id] or id   -- мамонт Альянса — та же строка, что у Орды
      if ok and id and byMount[id] and n <= 100000 and math.floor(n) > (best[id] or 0) then   -- больше ns.SetAttempts не примет
        best[id] = math.floor(n)
      end
    end
  end
  local plan, shared = {}, {}
  for id, n in pairs(best) do
    local rows = byMount[id]
    if #rows > 1 then
      shared[#shared + 1] = { entry = rows[1], to = n }
    elseif n > (tonumber(rows[1].n) or 0) then
      plan[#plan + 1] = { entry = rows[1], from = tonumber(rows[1].n) or 0, to = n }
    end
  end
  for _, list in ipairs({ plan, shared }) do
    table.sort(list, function(a, b)
      return tostring(a.entry.name) < tostring(b.entry.name)
    end)
  end
  return plan, shared
end

--- С какой попытки выпали собранные маунты, по Rarity: { [номер маунта] = попыток }. Даты находки Rarity не хранит.
function ns.RarityFinds()
  local items = RarityMounts()
  local out = {}
  if not items then
    return out
  end
  for _, item in pairs(items) do
    local finds = type(item) == "table" and type(item.finds) == "table" and item.finds or nil
    local last = finds and finds[#finds]
    local n = type(last) == "table" and (tonumber(last.totalAttempts) or tonumber(last.attempts))
      or (type(item) == "table" and item.found and tonumber(item.lastAttempts))
    if n and n > 0 then
      local ok, id = pcall(MountOf, item)
      if ok and id then
        out[id] = math.max(out[id] or 0, math.floor(n))   -- записей на маунт бывает две: большее число, как в ns.RarityPlan
        if ns.SIDE_TWINS[id] then
          out[ns.SIDE_TWINS[id]] = out[id]
        end
      end
    end
  end
  return out
end

function ns.RarityAvailable()
  return RarityMounts() ~= nil
end

--- Один раз на учётную запись, при входе: «у Rarity больше попыток у N маунтов — перенести можно…».
function ns.RarityHint()
  local db = ns.GetDB()
  if not db or db.quiet or db.rarityHinted then
    return
  end
  local plan = ns.RarityPlan()
  if plan and #plan > 0 then
    db.rarityHinted = true
    ns.Print(string.format(L.rarity_hint, #plan))
  end
end

-- Первые SHOW строк списка в чат.
local function PrintList(list, line)
  for i, p in ipairs(list) do
    if i > SHOW then
      ns.Print(string.format(L.rarity_more, #list - SHOW))
      break
    end
    ns.Print(line(p))
  end
end

--- /mss rarity [ok]. window - спросит окно, команду «ok» не предлагать. Отдаёт, сколько маунтов в списке; nil — Rarity нет.
function ns.RarityImport(apply, window)
  local plan, shared = ns.RarityPlan()
  if not plan then
    ns.Print(L.rarity_none)
    return
  end
  if #plan == 0 then
    if #shared == 0 then
      ns.Print(L.rarity_nothing)
    end
  elseif not apply then
    ns.Print(string.format(L.rarity_plan, #plan))
    PrintList(plan, function(p)
      return string.format("  %s (%s): %d > %d", tostring(p.entry.name), tostring(p.entry.boss or "?"), p.from, p.to)
    end)
  else
    local done = 0
    for _, p in ipairs(plan) do
      if ns.SetAttempts(p.entry.raw, p.to, true) then
        done = done + 1
      end
    end
    if ns.standalone and done > 0 then   -- список без программы — один раз на все маунты
      ns.BuildStandalone()
      ns.Changed()
    end
    ns.Print(string.format(ns.standalone and L.rarity_done_here or L.rarity_done, done))
  end
  if #shared > 0 then
    ns.Print(string.format(L.rarity_shared, #shared))
    PrintList(shared, function(p)
      return string.format("  %s: Rarity - %d", tostring(p.entry.name), p.to)
    end)
  end
  if #plan > 0 and not apply and not window then
    ns.Print(L.rarity_confirm)
  end
  return #plan
end
