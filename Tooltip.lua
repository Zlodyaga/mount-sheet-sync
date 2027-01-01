--[[
Mount Sheet Sync — подсказки о маунтах
============================================
При наведении на рара (UnitClassification «rare» / «rareelite») со строки «Мировых боссов» — у скольких персонажей
он на этой неделе ещё не убит и его маунт: попытки и шанс за все попытки. Боссам подсказки юнита нет: в рейдах и
подземельях игра прячет аддонам имена НИП даже до боя (проверено 30.10.2026), сравнить их нельзя.
В Атласе приключений — значок-подкова под вкладками страницы босса (справа), на странице рейда / подземелья — маунты
всех его боссов; строки — в подсказке значка; на вкладке «Модель» значка нет.
Данные — из списка таблицы (ns.BossHint, Remaining.lua); без таблицы программы 2.8+ подсказки нет. «Секретные»
значения не сравниваем. /mss tip — в чат, что аддон видит при наведении.
Рар узнаётся по имени и, если игра отдаёт GUID, по номеру существа: у тёзок (три завоевателя Зандалари) маунты разные;
маунт именно этого существа уже собран — строка «уже в коллекции».
]]

local _, ns = ...
local L = ns.L

local ICON = "|TInterface\\AddOns\\MountSheetSync\\Media\\Icon:0|t "
local MAX_LINES = 3

local function Secret(v)
  return issecretvalue ~= nil and issecretvalue(v)
end

-- Строки подсказки для босса с таким именем (пусто — ничего не показываем): сначала «ещё не убит у N
-- персонажей», потом по строке на маунт.
function ns.BossHintLines(name, maxLines, kind, npc)
  if type(name) ~= "string" or Secret(name) or name == "" or not ns.BossHint then
    return {}
  end
  local ok, hints = pcall(ns.BossHint, name, npc)
  if not ok or type(hints) ~= "table" or #hints == 0 then
    return {}
  end
  local lines, left = {}, 0
  local shown = 0
  for _, h in ipairs(hints) do
    if kind and h.kind ~= kind and not (kind == "world" and h.kind == "rare") then
      -- только строки этого вида (подсказка юнита — мировые: рары)
    elseif shown < (maxLines or MAX_LINES) then
      shown = shown + 1
      left = math.max(left, h.left or 0)
      local mount = "|cffc9a0ff" .. tostring(h.name):gsub("|", "||") .. "|r"
      local n = h.n or 0
      local tail = h.have and ("|cff8cff8c" .. L.boss_hint_have .. "|r")
        or n > 0 and string.format(L.boss_hint, n, ns.FormatChance(n, h.p)) or L.boss_hint_none
      local where = h.finder and L["boss_hint_finder_" .. h.finder]
      lines[#lines + 1] = ICON .. mount .. " — " .. tail .. (where and " |cff9d9d9d(" .. where .. ")|r" or "")
      local seeking=h.id and ns.Guild and ns.Guild.SearchCount(h.id) or 0
      if seeking>0 then lines[#lines+1]=string.format(L.gg_hint,seeking) end
    end
  end
  if left > 0 then
    table.insert(lines, 1, "|cff9d9d9d" .. string.format(L.boss_hint_left, left) .. "|r")
  end
  return lines
end

---------------------------------------------------------------------------
-- Подсказка юнита
---------------------------------------------------------------------------
-- /mss tip — в чат, почему подсказка о боссе появилась или нет (проверка в игре; не сохраняется).
local function Debug(text, ...)
  if ns.tipDebug and DEFAULT_CHAT_FRAME then
    DEFAULT_CHAT_FRAME:AddMessage("|cff33ff99Mount Sheet Sync|r tooltip: " .. string.format(text, ...))
  end
end

-- Обычная строка, которую можно сравнивать (не «секретная» и не пустая).
local function Plain(v)
  if Secret(v) or v == nil or type(v) ~= "string" or v == "" then
    return nil
  end
  return v
end

local MAX_INSTANCE_LINES = 24

-- Маунты всех боссов подземелья (journalInstanceID): имя босса заголовком, под ним его строки.
local function InstanceLines(instanceID, limit)
  local lines = {}
  if EJ_GetEncounterInfoByIndex and instanceID then
    local index = 1
    while #lines < limit and index <= 40 do
      local name, _, guideID, _, _, _, fightID = EJ_GetEncounterInfoByIndex(index, instanceID)
      local hidden = Secret(name)   -- скрыто одно имя или игра его ещё не загрузила - остальные боссы не пропадают
      if not hidden and (type(name) ~= "string" or name == "") then
        if not Secret(guideID) and not guideID and not Secret(fightID) and not fightID then
          break
        end
        hidden = true
      end
      local boss = hidden and {} or ns.BossHintLines(name, 6)
      if #boss > 0 then
        lines[#lines + 1] = "|cffffd100" .. name:gsub("|", "||") .. "|r"
        for _, line in ipairs(boss) do
          lines[#lines + 1] = line
        end
      end
      index = index + 1
    end
  end
  return lines
end

local function OnUnitTooltip(tooltip, data)
  if not tooltip or ns.LoadChoice("tip") == "off" and InCombatLockdown and InCombatLockdown() then
    return
  end
  local name, unit
  if tooltip.GetUnit then
    name, unit = tooltip:GetUnit()
  end
  if Secret(unit) then
    unit = nil
  end
  -- имя: из подсказки, из юнита или из первой строки данных подсказки — что игра отдаст не «секретным»
  local candidates = { name }
  if unit and UnitName then
    candidates[#candidates + 1] = UnitName(unit)
  end
  local lines = type(data) == "table" and not Secret(data.lines) and data.lines
  if type(lines) == "table" and type(lines[1]) == "table" then
    candidates[#candidates + 1] = lines[1].leftText
  end
  local plain
  for _, c in ipairs(candidates) do
    plain = Plain(c)
    if plain then
      break
    end
  end
  if not plain then
    Debug("the game hides this name (secret value)")
    return
  end
  if unit and UnitIsPlayer then
    local isPlayer = UnitIsPlayer(unit)
    if not Secret(isPlayer) and isPlayer then
      return
    end
  end
  -- рары и мировые боссы под открытым небом (с 3.0.7; у мирового босса игра отдаёт класс «worldboss», как и у боссов
  -- рейдов — поэтому в подземельях и рейдах его не берём: там имена спрятаны и сравнить их нельзя)
  local class = unit and UnitClassification and UnitClassification(unit)
  local inside = false
  if IsInInstance then
    local flag = IsInInstance()
    inside = not Secret(flag) and flag and true or false
  end
  local fits = not Secret(class) and (class == "rare" or class == "rareelite" or (class == "worldboss" and not inside))
  if not fits then
    Debug("«%s» is not a rare or a world boss (%s) — no hint", plain, Secret(class) and "secret" or tostring(class))
    return
  end
  -- номер существа: у тёзок (три завоевателя Зандалари) маунты разные, по имени их не различить
  local npc
  local guid = unit and UnitGUID and UnitGUID(unit)
  if Plain(guid) then
    npc = tonumber(guid:match("^%a+%-%d+%-%d+%-%d+%-%d+%-(%d+)%-"))
  end
  local hint = ns.BossHintLines(plain, nil, "world", npc)
  if #hint == 0 then
    local data0 = MountSheetSyncSheet
    Debug("«%s» — no uncollected mount with a chance (list from the sheet: %s)", plain,
      type(data0) == "table" and type(data0.mounts) == "table" and (#data0.mounts .. " rows") or "none")
    return
  end
  Debug("«%s» — %d lines", plain, #hint)
  for _, line in ipairs(hint) do
    tooltip:AddLine(line, 1, 1, 1, true)
  end
end

if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType
  and Enum.TooltipDataType.Unit then
  pcall(TooltipDataProcessor.AddTooltipPostCall, Enum.TooltipDataType.Unit, function(tooltip, data)   -- отказ не должен лишить и Атласа ниже
    local ok, err = pcall(OnUnitTooltip, tooltip, data)
    if not ok then
      Debug("error: %s", tostring(err))
    end
  end)
end

---------------------------------------------------------------------------
-- Атлас приключений: значок слева от выбора сложности, строки — в его подсказке
---------------------------------------------------------------------------
local journalButton
local journalLines, journalMake = {}, nil   -- journalMake() - строки открытой страницы заново
local journalHooked = false
local journalInfo

-- Значок виден, если про босса есть что сказать и открыта не вкладка «Модель».
local function JournalRefresh()
  if not journalButton then
    return
  end
  local model = journalInfo and journalInfo.model
  local onModel = model and model.IsShown and model:IsShown()
  journalButton:SetShown(#journalLines > 0 and not onModel)
end

local function JournalButton(info)
  if journalButton then
    return journalButton
  end
  local b = CreateFrame("Button", nil, info)
  b:SetSize(22, 22)
  -- под последней вкладкой справа (Модель); в клиенте без вкладок — у правого верхнего края страницы
  local tab = info.modelTab or info.lootTab or info.bossTab or info.overviewTab
  if tab then
    b:SetPoint("TOP", tab, "BOTTOM", 0, -8)
  else
    b:SetPoint("TOPRIGHT", info, "TOPRIGHT", -12, -12)
  end
  if info.model and info.model.HookScript then
    info.model:HookScript("OnShow", JournalRefresh)
    info.model:HookScript("OnHide", JournalRefresh)
  end
  local icon = b:CreateTexture(nil, "ARTWORK")
  icon:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
  icon:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 0, 0)
  icon:SetTexture("Interface\\AddOns\\MountSheetSync\\Media\\Icon")
  b:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:SetText("Mount Sheet Sync")
    journalLines = journalMake and journalMake() or journalLines   -- страница могла стоять открытой долго
    if #journalLines == 0 then   -- последний маунт уже получен
      GameTooltip:Hide()
      return JournalRefresh()
    end
    for _, line in ipairs(journalLines) do
      GameTooltip:AddLine(line, 1, 1, 1, true)
    end
    GameTooltip:Show()
  end)
  b:SetScript("OnLeave", function()
    GameTooltip:Hide()
  end)
  journalButton = b
  return b
end

-- Новые строки для значка: пустой список прячет значок (другой рейд или босс без маунтов — не старая подсказка).
local function JournalShow(make)
  local info = EncounterJournal and EncounterJournal.encounter and EncounterJournal.encounter.info
  if not info then
    return
  end
  journalInfo = info
  journalMake, journalLines = make, make()
  if #journalLines == 0 and not journalButton then
    return
  end
  JournalButton(info)
  JournalRefresh()
end

local function OnEncounter(encounterID)
  if not EJ_GetEncounterInfo then
    return
  end
  JournalShow(function() return ns.BossHintLines(EJ_GetEncounterInfo(encounterID), 6) end)
end

-- Страница рейда / подземелья (ещё до выбора босса): маунты всех его боссов, по боссу заголовком.
local function OnInstance(instanceID)
  JournalShow(function() return InstanceLines(instanceID, MAX_INSTANCE_LINES) end)
end

local function HookJournal()
  if journalHooked or type(EncounterJournal_DisplayEncounter) ~= "function" or not hooksecurefunc then
    return
  end
  journalHooked = true
  hooksecurefunc("EncounterJournal_DisplayEncounter", function(encounterID)
    pcall(OnEncounter, encounterID)
  end)
  if type(EncounterJournal_DisplayInstance) == "function" then
    hooksecurefunc("EncounterJournal_DisplayInstance", function(instanceID)
      pcall(OnInstance, instanceID)
    end)
  end
end

-- Атлас грузится по требованию: ждём его загрузки (или он уже загружен).
local watcher = CreateFrame("Frame")
watcher:RegisterEvent("ADDON_LOADED")
watcher:SetScript("OnEvent", function(self, _, name)
  if name == "Blizzard_EncounterJournal" then
    pcall(HookJournal)
  end
  if journalHooked then
    self:UnregisterEvent("ADDON_LOADED")
  end
end)
pcall(HookJournal)
if journalHooked then
  watcher:UnregisterEvent("ADDON_LOADED")
end
