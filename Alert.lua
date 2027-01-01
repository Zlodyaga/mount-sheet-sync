--[[
Mount Sheet Sync — оповещение о выпавшем маунте

Панель вверху экрана в оформлении окна: строка маунта, как в списке, медленно зачёркивается слева направо, счётчик
«Осталось собрать» становится на единицу меньше, справа — с какой попытки выпал. Два своих звука (Media\Drop.ogg — в
момент появления, Media\Strike.ogg — на зачёркивание; записи с Freesound, лицензия CC0).

Показывается только для маунтов из списка (у которых есть шанс и счётчик попыток). Выключается в настройках:
db.alert == false — без панели, db.alertSound == false — без звука. Проверка без маунта: /mss drop.
]]

local _, ns = ...
local L = ns.L
local Skin = ns.Skin
local COLOR = Skin.COLOR

local MEDIA = "Interface\\AddOns\\MountSheetSync\\Media\\"
local SOUND_DROP, SOUND_STRIKE = MEDIA .. "Drop.ogg", MEDIA .. "Strike.ogg"
local WIDTH, HEIGHT = 440, 74
-- время от появления панели, в секундах
local FADE_IN, STRIKE_AT, STRIKE_TIME, HOLD, FADE_OUT = 0.3, 0.9, 1.1, 5, 0.8
local TEST_MOUNT = 363   -- Непобедимый: для /mss drop

local frame, shownAt, current
local waiting = {}

local function Play(file)
  local db = ns.GetDB and ns.GetDB()
  if db and db.alertSound == false then
    return
  end
  if PlaySoundFile then
    pcall(PlaySoundFile, file, "SFX")
  end
end

-- плавно в начале и в конце: черта не «выстреливает»
local function Ease(x)
  x = math.max(0, math.min(1, x))
  return x * x * (3 - 2 * x)
end

local function Create()
  local f = CreateFrame("Button", "MountSheetSyncAlertFrame", UIParent)
  f:SetSize(WIDTH, HEIGHT)
  f:SetPoint("TOP", UIParent, "TOP", 0, -150)
  f:SetFrameStrata("HIGH")
  f:SetClampedToScreen(true)
  Skin.Fill(f, "Round6", COLOR.goldLine, 0, 1)
  Skin.Fill(f, "Round6", COLOR.window, 1, 2)
  local bar = f:CreateTexture(nil, "BACKGROUND", nil, 3)
  bar:SetColorTexture(COLOR.title[1], COLOR.title[2], COLOR.title[3])
  bar:SetPoint("TOPLEFT", 2, -2)
  bar:SetPoint("BOTTOMRIGHT", f, "TOPRIGHT", -2, -24)

  f.head = f:CreateFontString(nil, "OVERLAY", "MSSFontGold")
  f.head:SetPoint("TOPLEFT", 12, -7)
  f.head:SetText("Mount Sheet Sync")
  f.left = f:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  f.left:SetPoint("TOPRIGHT", -12, -7)

  f.icon = f:CreateTexture(nil, "ARTWORK")
  f.icon:SetSize(34, 34)
  f.icon:SetPoint("TOPLEFT", 12, -32)
  f.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)

  f.name = f:CreateFontString(nil, "OVERLAY", "MSSFontTitle")
  f.name:SetPoint("LEFT", f.icon, "RIGHT", 10, 0)
  f.name:SetJustifyH("LEFT")
  f.name:SetWordWrap(false)

  f.tries = f:CreateFontString(nil, "OVERLAY", "MSSFontDim")
  f.tries:SetPoint("RIGHT", f, "TOPRIGHT", -12, -49)
  f.tries:SetJustifyH("RIGHT")
  f.name:SetPoint("RIGHT", f.tries, "LEFT", -10, 0)   -- длинное название не заходит на попытки

  -- черта: растёт от левого края имени. На своём кадре уровнем выше: в одном слое с надписью игра рисует
  -- текстуру под буквами, и черта оказывалась за названием
  f.lineHolder = CreateFrame("Frame", nil, f)
  f.lineHolder:SetAllPoints(f)
  f.lineHolder:SetFrameLevel(f:GetFrameLevel() + 2)
  f.line = f.lineHolder:CreateTexture(nil, "OVERLAY")
  f.line:SetColorTexture(COLOR.gold[1], COLOR.gold[2], COLOR.gold[3])
  f.line:SetHeight(2)
  f.line:SetPoint("LEFT", f.name, "LEFT", -2, -1)
  f.line:SetWidth(1)
  f.line:Hide()

  f:RegisterForClicks("AnyUp")
  f:SetScript("OnClick", function(self)
    self:Hide()
  end)
  f:SetScript("OnHide", function(self)
    if not self:IsShown() and #waiting > 0 then   -- не просто спрятан весь интерфейс
      C_Timer.After(0, function()
        if #waiting > 0 and not self:IsShown() then
          ns.ShowDrop(table.remove(waiting, 1))
        end
      end)
    end
  end)
  f:Hide()
  return f
end

local function LeftText(n, changed)
  if not n then
    return ""
  end
  return string.format(L.alert_left, (changed and "|cffffd24a" or "|cffe4dfd2") .. tostring(n) .. "|r")
end

local function OnUpdate(self)
  local t = GetTime() - shownAt
  local info = current
  if t < FADE_IN then
    self:SetAlpha(t / FADE_IN)
  elseif t < STRIKE_AT + STRIKE_TIME + HOLD then
    self:SetAlpha(1)
  end
  if t >= STRIKE_AT and not info.striking then
    info.striking = true
    self.line:Show()
    if not info.quiet then
      Play(SOUND_STRIKE)
    end
  end
  if info.striking and not info.struck then
    local full = self.name:GetStringWidth() + 4
    local part = Ease((t - STRIKE_AT) / STRIKE_TIME)
    self.line:SetWidth(math.max(1, full * part))
    if part >= 1 then
      info.struck = true
      self.left:SetText(LeftText(info.left and math.max(0, info.left - 1), true))
      self.name:SetTextColor(0.66, 0.62, 0.55)
    end
  end
  local out = t - (STRIKE_AT + STRIKE_TIME + HOLD)
  if out >= FADE_OUT then
    self:Hide()
  elseif out > 0 then
    self:SetAlpha(1 - out / FADE_OUT)
  end
end

-- Сообщение о выпавшем маунте в группу и в гильдию (3.0.7): каждое — своей галочкой (db.tellGroup, db.tellGuild),
-- по умолчанию выключены. Только при настоящем выпадении (не /mss drop). Текст — на языке аддона, без цветов.
-- Возвращает, в сколько каналов ушло.
function ns.TellDrop(name, n)
  local db = ns.GetDB and ns.GetDB()
  local send = (C_ChatInfo and C_ChatInfo.SendChatMessage) or SendChatMessage
  if type(db) ~= "table" or not (db.tellGroup or db.tellGuild) or not send or type(name) ~= "string" or name == "" then
    return 0
  end
  n = tonumber(n) or 0
  local text = n > 0 and string.format(L.tell_drop_n, name, n) or string.format(L.tell_drop, name)
  local sent = 0
  if db.tellGroup and IsInGroup and IsInGroup() then
    local channel = IsInRaid and IsInRaid() and "RAID" or "PARTY"
    if LE_PARTY_CATEGORY_INSTANCE and IsInGroup(LE_PARTY_CATEGORY_INSTANCE) then
      channel = "INSTANCE_CHAT"   -- группа поиска: «группа» дойдёт только до своих, с кем вошёл, «рейд» - ни до кого
    end
    if pcall(send, text, channel) then
      sent = sent + 1
    end
  end
  if db.tellGuild and IsInGuild and IsInGuild() and pcall(send, text, "GUILD") then
    sent = sent + 1
  end
  return sent
end

--- Показать оповещение. info = { name, icon, n (попыток), p (шанс 0..1), left (сколько было в списке несобранных), quiet (без звука) }.
--- Два маунта сразу: второй - когда уйдёт панель первого (проба /mss drop никого не ждёт и заменяется сразу).
function ns.ShowDrop(info)
  if type(info) ~= "table" or not info.name then
    return false
  end
  local db = ns.GetDB and ns.GetDB()
  if db and db.alert == false and not info.test then
    return false
  end
  -- Rarity показывает своё оповещение о том же маунте: по желанию игрока наше тогда молчит
  if db and db.alertRarity and not info.test and C_AddOns and C_AddOns.IsAddOnLoaded and C_AddOns.IsAddOnLoaded("Rarity") then
    return false
  end
  frame = frame or Create()
  if frame:IsShown() and not info.test and not current.test then
    waiting[#waiting + 1] = info
    return true
  end
  current = { left = tonumber(info.left), test = info.test, quiet = info.quiet }
  shownAt = GetTime()
  frame.name:SetText(tostring(info.name))
  frame.name:SetTextColor(COLOR.gold[1], COLOR.gold[2], COLOR.gold[3])
  frame.icon:SetTexture(info.icon or 134400)   -- 134400 — знак вопроса игры
  frame.left:SetText(LeftText(current.left, false))
  local n, chance = tonumber(info.n), ns.FormatDropChance(info.p)
  local tries = n and n > 0 and string.format(L.alert_attempts, n) or ""
  frame.tries:SetText(chance and tries ~= "" and (tries .. ", " .. chance) or chance or tries)
  -- длинному названию («Восстановленный ветролет гоблина-триллиардера») панель шире, а не многоточие
  frame:SetWidth(math.max(WIDTH, math.ceil(frame.name:GetUnboundedStringWidth() + frame.tries:GetUnboundedStringWidth()) + 80))
  frame.line:SetWidth(1)
  frame.line:Hide()
  frame:SetAlpha(0)
  frame:SetScript("OnUpdate", OnUpdate)
  frame:Show()
  if not info.quiet then
    Play(SOUND_DROP)
  end
  return true
end

-- С кого маунт мог выпасть: кого из его строк этот персонаж убил последним за сутки (добычу забирают и не сразу). У Синего дракона строк
-- две (Малигос и сундук Окулуса), и счёт у каждой свой. nil — никого: предмет купили, подарили, достали из банка. Второе значение — сколько
-- раз за эти сутки. till — когда маунт появился: убитый позже ни при чём, если только его не нашёл скан (L-, W-: их время — время скана).
-- А добычу, о которой говорит скрытое задание (Shadowlands.lua), игра отмечает и на несколько секунд позже предмета: SOON.
local SOON = 6
local function LastKilled(rows, till)
  local M, kills, from, me = ns.Match, ns.GetDB().kills, time() - 86400, ns.GetPlayer().key
  local known, hit, n = M.KnownIds(MountSheetSyncSheet or {}), nil, 0
  for i = #kills, 1, -1 do
    local rec = kills[i]
    if (tonumber(rec.time) or 0) < from then
      break
    end
    local late = till and (tonumber(rec.time) or 0) > till + SOON and not tostring(rec.id):find("^[LW]%-")
    if rec.charKey == me and not rec.again and not late and rec.kind ~= "mount" then   -- again — вписано по списку сохранений, добычи не было
      for _, e in ipairs(hit and { hit } or rows) do
        if M.Gives(e.raw or e, rec, M.RecordName(rec), known) then
          hit, n = e, n + 1
          break
        end
      end
    end
  end
  return hit, n
end

-- Маунтов в списке: у одного бывает две строки (два босса). dropped - выпавший: его считаем, и если таких игрок не собирает
-- (его потом вычтет анимация).
local function Mounts(list, dropped)
  local seen, n = {}, 0
  for _, e in ipairs(list) do
    local id = tonumber(e.id) or e.name or e
    if not seen[id] and (ns.Wanted(e) or id == dropped) then   -- «осталось собрать» — из тех, кого игрок собирает
      seen[id], n = true, n + 1
    end
  end
  return n
end

--- Что известно о маунте до того, как он станет собранным: строка вкладки «Попытки» и сколько в ней несобранных.
--- Звать до ns.CollectionAdd: собранные из этого списка пропадают.
--- before — прошлый ответ, если тогда босса ещё не нашли (OnMountItem, SettleMount): маунт уже изучен, и в списке его может не быть.
function ns.DropInfo(mountID, before)
  if before then
    local e, n = nil, 0
    if not before.killed then
      e, n = LastKilled(before.rows, before.at)
    end
    if e then   -- тогда за сутки не было ни одного: все найденные — новые
      before.killed, before.n, before.row = true, (tonumber(e.n) or 0) + n, ns.AttemptKey(e.raw or e)
    end
    return before
  end
  if not mountID or not ns.GetAttemptsList then
    return nil
  end
  local list = ns.GetAttemptsList(mountID)   -- к этому времени игра уже числит маунт собранным: оставить его в списке
  local rows = {}
  for _, e in ipairs(list) do
    -- у другой фракции выпадает двойник (ns.SIDE_TWINS) — строка та же
    local id = tonumber(e.id)
    if id and (id == tonumber(mountID) or ns.SIDE_TWINS[tonumber(mountID) or 0] == id) then
      rows[#rows + 1] = e
    end
  end
  local killed = LastKilled(rows)
  local e = killed or rows[1]
  return e and { name = e.name, n = e.n, p = e.p, left = Mounts(list, tonumber(e.id)), row = ns.AttemptKey(e.raw or e), killed = killed ~= nil, rows = rows, at = time() } or nil
end

--- /mss drop — оповещение с выдуманным выпадением: посмотреть и послушать, ничего не записывается.
function ns.TestDrop()
  local name, icon
  if C_MountJournal and C_MountJournal.GetMountInfoByID then
    local ok, n, _, i = pcall(C_MountJournal.GetMountInfoByID, TEST_MOUNT)
    if ok and type(n) == "string" and not (issecretvalue and issecretvalue(n)) then
      name, icon = n, i
    end
  end
  local list = ns.GetAttemptsList and ns.GetAttemptsList() or {}
  return ns.ShowDrop({ name = name or L.alert_test_name, icon = icon, n = 147, p = 0.01, left = math.max(Mounts(list), 1), test = true })
end
