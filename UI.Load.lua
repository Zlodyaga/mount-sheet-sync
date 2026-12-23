--[[
Mount Sheet Sync — «Настройки > Оптимизация»: что выбрал игрок, сколько это стоит, замер на его компьютере
В сохранениях db.load — только отличия от обычного: group = 3 | 0.25 (как часто рисовать новое в «Группе», с),
fight = 3 (задержка окна в бою, с), tip = "off" (без строк в подсказке существа в бою), ready = true (окно заранее).
db.loadCost — последний замер, мс. На запись убийств, попыток и отметок ничто отсюда не влияет.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local Load = {}
UI.Load = Load

local NORMAL = { group = 1, fight = 0, tip = "on", ready = false }
local ALLOWED = { group = { [3] = true, [0.25] = true }, fight = { [3] = true }, tip = { off = true }, ready = { [true] = true } }
Load.PRESETS = {
  { key = "light", load = { group = 3, fight = 3, tip = "off" } },
  { key = "normal", load = {} },
  { key = "full", load = { group = 0.25, ready = true } },
}
Load.LIMIT = 30                                        -- мс работы за секунду (3 % времени): дальше может быть заметно
local TYPICAL = { group = 4, fight = 10, tip = 0.4 }   -- до замера: цены на обычном компьютере
local CREATURES = 5                                    -- новых существ под курсором за секунду боя

function ns.LoadChoice(key)
  local db = ns.GetDB()
  local value = db and type(db.load) == "table" and db.load[key]
  if value and ALLOWED[key][value] then return value end
  return NORMAL[key]   -- нет в сохранениях или испорчено
end

-- Идёт бой: на сколько отложить перерисовку окна.
function ns.FightDelay()
  return InCombatLockdown and InCombatLockdown() and ns.LoadChoice("fight") or 0
end

local function applied()
  UI.Repace()   -- отложенное до выбора больше не ждёт
end

function Load.Choose(key, value)
  local db = ns.GetDB()
  local load = type(db.load) == "table" and db.load or {}
  if value == NORMAL[key] then load[key] = nil else load[key] = value end
  db.load = next(load) ~= nil and load or nil
  applied()
end

function Load.Preset(index)
  local load = {}
  for k, v in pairs(Load.PRESETS[index].load) do load[k] = v end
  ns.GetDB().load = next(load) ~= nil and load or nil
  applied()
end

-- Номер набора, с которым совпадает выбор; nil — свой.
function Load.Current()
  for i, preset in ipairs(Load.PRESETS) do
    local same = true
    for key, normal in pairs(NORMAL) do
      local want = preset.load[key]
      if want == nil then want = normal end
      same = same and ns.LoadChoice(key) == want
    end
    if same then return i end
  end
end

-- Нагрузка в бою при открытой «Группе», мс за секунду: новое в найденных группах, новое убийство, подсказки.
local function parts(cost, group, fight, tip)
  return { cost.group / group, fight > 0 and cost.fight / fight or cost.fight, tip == "on" and cost.tip or 0 }
end

-- Последний замер; испорченный — как будто его не было.
function Load.Cost()
  local cost = ns.GetDB() and ns.GetDB().loadCost
  if type(cost) ~= "table" then return nil end
  for _, key in ipairs({ "group", "fight", "tip", "at" }) do
    local n = cost[key]
    if type(n) ~= "number" or not (n >= 0 and n < 1e11) then return nil end
  end
  return cost
end

-- Куски полосы, её длина (самый дорогой набор или черта с запасом) и замерено ли.
function Load.Bar()
  local saved = Load.Cost()
  local cost = saved or TYPICAL
  local now = parts(cost, ns.LoadChoice("group"), ns.LoadChoice("fight"), ns.LoadChoice("tip"))
  local most = parts(cost, 0.25, 0, "on")
  local sum, top = now[1] + now[2] + now[3], most[1] + most[2] + most[3]
  local light = Load.PRESETS[1].load
  local save = parts(cost, light.group, light.fight, light.tip)
  local helps = save[1] + save[2] + save[3] < sum - 0.01   -- «Экономить» убавит
  return now, math.max(top, Load.LIMIT) * 1.1, sum, saved ~= nil, saved and saved.at, helps
end

---------------------------------------------------------------------------
-- Замер: настоящие списки игрока, «Группа» — со 100 выдуманными группами (пустая обманула бы). По одному шагу за кадр.
---------------------------------------------------------------------------
local STEPS, GROUPS = 8, 100   -- первый шаг — разгон, не считается
local job

local function median(list)
  table.sort(list)
  return math.floor(list[math.ceil(#list / 2)] * 100 + 0.5) / 100
end

local function groupTab()
  for i, key in pairs(P.TAB_KEYS) do
    if key == "group" then return i end
  end
end

local function sample()
  local example = P.TourExample()
  local first = example.ns.GroupResults()
  local many = {}
  for i = 1, GROUPS do many[i] = first[(i - 1) % #first + 1] end
  local own = {}
  for _, k in ipairs({ "GroupGoals", "Activities", "GroupRead" }) do own[k] = example.ns[k] end
  own.GroupResults = function() return many end
  return { group = example.group, ns = own, guild = {}, history = {} }   -- остальное — игрока
end

-- Пока идёт замер, панель закрыта: выдуманные группы не мелькают, и на них нельзя нажать.
local cover
local function Cover(on)
  if not cover then
    cover = CreateFrame("Frame", nil, S.groupParent)
    cover:SetAllPoints()
    cover:EnableMouse(true)
    local back = cover:CreateTexture(nil, "BACKGROUND")
    back:SetAllPoints()
    back:SetColorTexture(P.Skin.COLOR.window[1], P.Skin.COLOR.window[2], P.Skin.COLOR.window[3])
    cover.text = cover:CreateFontString(nil, "OVERLAY", "MSSFontTitle")
    cover.text:SetPoint("CENTER")
  end
  cover:SetFrameLevel(S.groupParent:GetFrameLevel() + 200)
  cover.text:SetText(P.L.speed_measuring)
  cover:SetShown(on)
end

local function stop(ok)
  local j = job
  job = nil
  S.demo, S.measuring = nil, nil
  UI.GroupProbe.show(j.guild, j.whole, j.help)
  Cover(false)
  S.shownList = nil
  P.ShowTabState(j.tab)
  if j.open then
    if P.TAB_KEYS[j.tab] == "plan" then UI.StartPlan() end
    UI.Refresh()
  else
    S.frame:Hide()
  end
  if ok then
    ns.GetDB().loadCost = { group = median(j.group), fight = median(j.fight), tip = median(j.tip), at = time() }
  end
  j.done(ok)
end

local function timed(list, fn)
  local from = debugprofilestop()
  fn()
  list[#list + 1] = debugprofilestop() - from
end

local function step()
  local j = job
  if not j then return end
  if InCombatLockdown and InCombatLockdown() or not S.frame:IsShown() or not j.wanted() or S.demo then
    return stop(false)
  end
  if ns.GetDB().tab ~= j.saved then   -- игрок открыл другую вкладку: там его и оставить
    j.tab = S.frame.selectedTab
    return stop(false)
  end
  j.n = j.n + 1
  S.demo = j.example
  local ok = pcall(function()
    timed(j.group, UI.Refresh)
    timed(j.tip, function()
      for i = 1, CREATURES do ns.BossHintLines("Mount Sheet Sync " .. j.n .. "-" .. i, nil, "world") end
    end)
    ns.rev = ns.rev + 1   -- как после нового убийства: списки считаются заново
    timed(j.fight, UI.Refresh)
  end)
  S.demo = nil
  if not ok then return stop(false) end
  if j.n == 1 then j.group, j.tip, j.fight = {}, {}, {} end
  if j.n >= STEPS then return stop(true) end
  C_Timer.After(0, step)
end

-- wanted() — игрок ещё ждёт (раздел открыт); done(true | false) — вышло или прервано, прежний замер тогда остаётся.
function Load.Measure(wanted, done)
  if job then return false end
  if not debugprofilestop or InCombatLockdown and InCombatLockdown() then return false end
  UI.TourStop()
  local open = S.frame and S.frame:IsShown() and true or false
  if not UI.CreateOnce() then return false end
  S.measuring = true   -- окно откроется без итогов недели и приветствия
  job = { n = 0, open = open, tab = S.frame.selectedTab, wanted = wanted, done = done, group = {}, tip = {}, fight = {} }
  local ok, example = pcall(sample)
  if not ok then
    job, S.measuring = nil, nil
    return false
  end
  job.example, job.saved = example, ns.GetDB().tab
  job.guild, job.whole, job.help = UI.GroupProbe.state()
  UI.GroupProbe.show(false, false, false)   -- страница поиска, не «Гильдия» и не «Помощь»
  if not open then S.frame:Show() end
  P.ShowTabState(groupTab())
  S.shownList = nil
  Cover(true)
  C_Timer.After(0, step)
  return true
end

function Load.Measuring()
  return job ~= nil
end

---------------------------------------------------------------------------
-- Окно заранее: создать скрытым после входа, вне боя, чтобы первое открытие было короче (/mss perf покажет насколько)
---------------------------------------------------------------------------
local function prepare()
  if S.frame or not ns.LoadChoice("ready") then return end
  if InCombatLockdown and InCombatLockdown() then
    C_Timer.After(10, function() prepare() end)
    return
  end
  local from = debugprofilestop and debugprofilestop()
  if not UI.CreateOnce() then return end
  S.prepared = true
  if from and ns.GetDB().perf then
    ns.Print(string.format("perf: window prepared in %.0f ms", debugprofilestop() - from))
  end
  C_Timer.After(0, function() ns.SafeCall(ns.GetAllRemaining) end)   -- списки — уже в следующем кадре
end

function ns.PrepareWindow()
  if not ns.LoadChoice("ready") then return end   -- включили уже в игре — со следующего входа
  C_Timer.After(15, function() ns.SafeCall(prepare) end)
end
