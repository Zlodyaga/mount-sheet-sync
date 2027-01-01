--[[
Mount Sheet Sync — ядро
=============================
Записывает убийства боссов на текущем персонаже и новые маунты, чтобы программа
Mount Sheet Sync (MountSheetSync.exe в трее Windows) отметила их в Google-таблице маунтов:
«Да» в «Пытался на этой неделе?» и «Да» в «Собрано?».

Аддоны WoW не могут выходить в интернет, поэтому записи хранятся в
SavedVariables. Игра сохраняет файл
    WTF\Account\<АККАУНТ>\SavedVariables\MountSheetSync.lua
при выходе из игры, выходе на выбор персонажа или /reload.

Откуда берутся записи:
  * ENCOUNTER_END (успешный бой) и BOSS_KILL (в т. ч. мировые боссы);
  * сохранения подземелий и мировых боссов этой недели — так попадают
    и убийства, сделанные до установки аддона;
  * ручная отметка и «Сброс недели» из окна аддона (UI.lua);
  * NEW_MOUNT_ADDED — в коллекции появился маунт.
Персонажи и коллекция маунтов для новой таблицы — в Collection.lua.

Команды: /mss (окно), /mss help, /mss sync, /mss left, /mss list,
         /mss add <босс>, /mss scan, /mss reset, /mss chars, /mss forget <имя>,
         /mss quiet, /mss minimap, /mss settings, /mss lang <язык>, /mss clear
Тексты — на языке из Locales.lua (ns.L).
]]

local ADDON_NAME, ns = ...

local VERSION = "3.3.0"
local DUPLICATE_WINDOW = 60           -- ENCOUNTER_END и BOSS_KILL об одном бое, сек; короче самого быстрого повтора подземелья

local PREFIX = "|cff4fc3f7Mount Sheet Sync:|r "
local CMD = "|cffffd200"

-- В Midnight (12.x) часть данных может прийти «секретным» значением,
-- которое аддону нельзя читать. Такие значения просто пропускаем.
local issecretvalue = issecretvalue or function() return false end

local KIND_BY_INSTANCE_TYPE = {
  raid = "raid",
  party = "party",
  scenario = "scenario",
  none = "world",
}

local L = ns.L
local db                 -- = MountSheetSyncDB
local lastKillAt = {}
local hintShown = false
local errorShown = false
local scanQueued = false
local killScanUntil = 0   -- GetTime(): до этого момента скан сохранений — сразу после убийства (пишем попытку)
local manualScanPending = false

ns.VERSION = VERSION
ns.BUILD = VERSION   -- у альфы release.yml дописывает сюда «-alpha2»: по номеру версии две альфы в отчёте не различить
-- Сайт проекта: там программа Mount Sheet Sync (список «Осталось» и таблицу ведёт она). Аддон показывает адрес
-- только там, где без программы чего-то нет (пустая вкладка «Осталось», ответ на /mss left), — не в чат сам по себе.
ns.PROGRAM_URL = "https://zlodyaga.github.io/"
ns.ISSUES_URL = "https://github.com/Zlodyaga/mount-sheet-sync/issues"

-- Запущена ли программа: пока она работает, она раз в минуту переписывает Program.lua
-- (MountSheetSyncProgram.seen — время записи, 0 — программа закрылась). Игра читает файл при входе и /reload,
-- так что ответ верен на момент загрузки интерфейса и до следующего /reload не меняется.
--   "online"  — программа работает и подключена к таблице;
--   "nosheet" — работает, но таблица ещё не настроена;
--   "offline" — программы нет (или она закрыта): убийства запоминаются и уйдут в таблицу, когда она запустится;
--   "oldaddon" / "oldprogram" — программа работает, но ей нужен аддон новее (MountSheetSyncProgram.addon) или
--   аддону — программа новее (MIN_PROGRAM): у программы и аддона свои выпуски, они могут разойтись.
local PROGRAM_FRESH = 150   -- секунд: программа пишет раз в минуту, с запасом на паузу
local MIN_PROGRAM = "2.10.2"  -- с какой версии программы аддону хватает всего, что он умеет (3.0.7: правка попыток, «Фармлю» другому персонажу, собранное раньше)
local loadedAt = time()
local programState

-- «2.10.0» > «2.9.3»; пробные раньше выпуска: 2.9.0-alpha1 < 2.9.0-beta1 < 2.9.0 (как Updater.IsNewer в программе).
local function VersionParts(v)
  local nums = {}
  local text = tostring(v or "")
  for n in (text:match("^v?([%d%.]+)") or ""):gmatch("%d+") do
    nums[#nums + 1] = tonumber(n)
  end
  local stage, sn = text:match("%-(%a+)(%d*)")
  local rank = 2
  if stage then
    stage = stage:lower()
    rank = stage == "alpha" and 0 or stage == "beta" and 1 or 2
  end
  return nums, rank, tonumber(sn) or 0
end

function ns.VersionLess(a, b)
  local na, ra, sa = VersionParts(a)
  local nb, rb, sb = VersionParts(b)
  for i = 1, math.max(#na, #nb) do
    local x, y = na[i] or 0, nb[i] or 0
    if x ~= y then
      return x < y
    end
  end
  if ra ~= rb then
    return ra < rb
  end
  return sa < sb
end

function ns.ProgramState()
  if not programState then
    local p = MountSheetSyncProgram
    local seen = type(p) == "table" and tonumber(p.seen) or nil
    if not seen or seen <= 0 or loadedAt - seen > PROGRAM_FRESH then
      programState = "offline"
    elseif p.sheet == false then
      programState = "nosheet"
    elseif type(p.addon) == "string" and ns.VersionLess(VERSION, p.addon) then
      programState = "oldaddon"
    elseif type(p.version) == "string" and ns.VersionLess(p.version, MIN_PROGRAM) then
      programState = "oldprogram"
    else
      programState = "online"
    end
  end
  return programState
end

-- Программа не отправит убийства прямо сейчас (её нет или нет таблицы).
function ns.ProgramOffline()
  local s = ns.ProgramState()
  return s == "offline" or s == "nosheet"
end

local function Print(msg)
  DEFAULT_CHAT_FRAME:AddMessage(PREFIX .. msg)
end
ns.Print = Print

local function SafeCall(fn, ...)
  local ok, err = pcall(fn, ...)
  if not ok then
    ns.lastError = { text = tostring(err), time = time() }   -- для «Сведений для отчёта об ошибке»
  end
  if not ok and not errorShown then
    errorShown = true
    Print("|cffff5555" .. L.error .. "|r " .. tostring(err))
  end
  return ok
end
ns.SafeCall = SafeCall

-- Подписка на события игры. Событие, которое патч убрал, игра встречает ошибкой: без неё остались бы и все, что идут следом, - до
-- обновления аддон молчал бы целиком. Такое пропускаем, /mss check его назовёт.
ns.refused = {}
function ns.Listen(to, ...)
  for i = 1, select("#", ...) do
    local event = select(i, ...)
    if not pcall(to.RegisterEvent, to, event) then
      ns.refused[event] = true
    end
  end
end

-- Сообщить окну, что журнал изменился. ns.rev — в ключах кэшей списков: правка, которой не видно по длине журнала и
-- последней записи, тоже их сбрасывает.
ns.rev = 0
-- ns.listRev — только «кто что фармит» и состав списка: убийства его не трогают (индекс «Попыток», Attempts.lua).
ns.listRev = 0
function ns.ListTouched()
  ns.listRev = ns.listRev + 1
end
local function Changed()
  ns.rev = ns.rev + 1
  if ns.ListsAhead then
    ns.ListsAhead()   -- списки персонажей — заранее, пока окно закрыто (Remaining.lua)
  end
  if ns.OnChange then
    SafeCall(ns.OnChange)
  end
end
ns.Changed = Changed

-- Строка без символов, которые помешали бы разбору файла сохранений:
-- управляющих, фигурных скобок, кавычек, обратной косой черты и «|».
-- Классы %s/%c намеренно не используются: они зависят от локали и
-- могут задеть байты кириллицы в UTF-8.
local function Clean(value)
  if issecretvalue(value) or value == nil then
    return nil
  end
  value = tostring(value)
  value = value:gsub("[%z\1-\31\127{}\"\\|]", " ")
  value = value:gsub("  +", " ")
  value = value:match("^ *(.-) *$")
  if value == "" then
    return nil
  end
  return value
end

local function ToNumber(value)
  if issecretvalue(value) or value == nil then
    return nil
  end
  return tonumber(value)
end

local function RoundTime(t)
  return math.floor(t / 600 + 0.5) * 600
end

local function SecondsUntilReset()
  local api = C_DateAndTime and C_DateAndTime.GetSecondsUntilWeeklyReset
  if not api then
    return nil
  end
  local ok, seconds = pcall(api)
  seconds = ok and ToNumber(seconds) or nil
  if not seconds or seconds <= 0 then
    return nil
  end
  return seconds
end
ns.SecondsUntilReset = SecondsUntilReset

-- Перечитать сохранения подземелий. C_Timer.After в 12.x принимает только
-- функции на Lua, поэтому RequestRaidInfo (функцию игры) зовём через эту обёртку.
local function RequestLockouts()
  if RequestRaidInfo then
    RequestRaidInfo()
  end
end

-- Момент ближайшего еженедельного сброса. Им помечаем записи, чтобы
-- программа не перенесла в таблицу убийство с прошлой недели.
local function WeekEnd()
  local seconds = SecondsUntilReset()
  if not seconds then   -- игра молчит (экран загрузки): неделя та же, что уже известна, пока не кончилась; без неё все сохранения сошли бы за новые убийства
    local finish = db and type(db.week) == "table" and tonumber(db.week.finish)
    return finish and finish > time() and finish or nil
  end
  return RoundTime(time() + seconds)
end
ns.WeekEnd = WeekEnd

local function DifficultyName(difficultyID)
  if not difficultyID or difficultyID == 0 or not GetDifficultyInfo then
    return nil
  end
  local ok, name = pcall(GetDifficultyInfo, difficultyID)
  return ok and Clean(name) or nil
end

local function GetPlayer()
  local name = Clean(UnitName("player"))
  local realm = Clean(GetRealmName())
  local guid = UnitGUID and Clean(UnitGUID("player"))
  local own = string.format("%s-%s", name or "?", realm or "?")
  local known = not guid and db and type(db.chars) == "table" and db.chars[own]   -- номер сейчас не назван: он записан с прошлых входов
  return {
    name = name,
    realm = realm,
    key = guid or type(known) == "table" and known.guid or own,
  }
end
ns.GetPlayer = GetPlayer

-- Журнал (запись, номера, чистка) — Journal.lua (MSS-05, 3.0.15)
local AddRecord = ns.Journal.Add

-- Строка «не фармлю» без приставки: место или «босс — маунт».
local function PlanWhat(rec)
  if rec.scope == "place" then
    return rec.place or "?"
  end
  return (rec.boss or "?") .. (rec.mount and (" — " .. rec.mount) or "")
end

local function Describe(rec)
  if rec.kind == "mount" then
    return string.format(L.desc_mount, rec.mount or rec.boss or "?")
  end
  if rec.kind == "plan" then
    return string.format(rec.farm and L.desc_plan_on or L.desc_plan, PlanWhat(rec))
  end
  if rec.kind == "reset" then
    return L.reset_week
  end
  if rec.kind == "attempts" then   -- /mss list: правка числа, а не убийство
    return string.format(L.desc_attempts, ns.Shown({ mount = rec.mount, id = rec.mountID }, "mount") or rec.boss or "?", tonumber(rec.n) or 0)
  end
  if rec.coin then
    return tostring(rec.boss) .. " - " .. L.coin_roll
  end
  local boss = rec.difficulty and string.format("%s (%s)", rec.boss, rec.difficulty) or rec.boss
  if (tonumber(rec.count) or 1) > 1 then
    boss = tostring(boss) .. " x" .. rec.count
  end
  return rec.again and tostring(boss) .. " - " .. L.log_again or boss
end
ns.Describe = Describe

-- Маунт мог выпасть: какая это попытка и шанс за все попытки (таблица программы 2.8+).
local NEW_KILLS = 10   -- записей в журнале: столько игрок ещё новичок

local function AnnounceAttempts(rec)
  if db.quiet or not ns.AttemptsFor then
    return
  end
  local tries = ns.AttemptsFor(rec)
  for _, a in ipairs(tries) do
    Print(string.format(L.announce_attempt, "|cffc9a0ff" .. tostring(a.name):gsub("|", "||") .. "|r", a.n, ns.FormatChance(a.n, a.p)))
  end
  -- первые убийства: когда можно снова, новичок ещё не знает (3.3.0)
  local wait = #db.kills <= NEW_KILLS and tries[1] and ns.NextTryAfter(tries[1].row, rec)
  if wait and wait > 0 then
    Print("|cff8c8c8c" .. string.format(L.again_note, ns.FormatDuration(wait)) .. "|r")
  end
end

local function Announce(rec)
  if db.quiet then
    return
  end
  Print(string.format(L.announce, Describe(rec), rec.char))
  AnnounceAttempts(rec)
  if not ns.standalone and not hintShown then
    hintShown = true
    if not ns.ProgramOffline() then
      Print(string.format(L.announce_hint, CMD .. "/mss|r"))
    else
      Print("|cff8c8c8c" .. L.announce_offline .. "|r")
    end
  end
end

local function BaseRecord(player, stamp)
  return {
    char = player.name,
    realm = player.realm,
    charKey = player.key,
    time = stamp,
  }
end

---------------------------------------------------------------------------
-- Убийство в бою (ENCOUNTER_END / BOSS_KILL)
---------------------------------------------------------------------------
-- Рейдового босса на этой сложности персонаж на этой неделе уже убил. again - босса убили без него, добычи он ещё не брал; отметка рукой
-- сложности не знает.
function ns.RaidBossDone(player, rec)
  local id, want = tonumber(rec.encounterID) or 0, ns.Norm(rec.boss)
  for _, k in ipairs(db.kills) do
    if k.kind == "raid" and k.weekEnd == rec.weekEnd and k.charKey == player.key and k.difficultyID == rec.difficultyID and not k.again then
      local other = tonumber(k.encounterID) or 0
      if id > 0 and other > 0 then
        if id == other then
          return true
        end
      elseif ns.Norm(k.boss) == want or ns.SameBoss(k, rec) then   -- у записи из сохранений номера боя нет
        return true
      end
    end
  end
  return false
end

-- Босс уже записан этому персонажу на этой неделе: добыча с мирового и рейдового (на своей сложности) — раз в неделю, повторное убийство, хоть
-- бы и ради друга, — не попытка. Отметка вручную у мирового — та же попытка. Имя в ней, как и в записи до смены языка игры, может быть на
-- другом языке: сверяем по строке списка (3.3.0).
local function BossDone(player, rec)
  if rec.kind == "raid" then
    return (rec.difficultyID or 0) > 0 and ns.RaidBossDone(player, rec)
  elseif rec.kind ~= "world" then
    return false
  end
  local M, want = ns.Match, ns.Norm(rec.boss)
  local data = type(MountSheetSyncSheet) == "table" and MountSheetSyncSheet or {}
  for _, k in ipairs(db.kills) do
    if k.weekEnd == rec.weekEnd and k.charKey == player.key then
      if k.kind == "world" and ns.Norm(k.boss) == want then
        return true
      end
      for _, rows in ipairs((k.kind == "manual" or k.kind == "world") and { ns.CATALOG and ns.CATALOG.items or {}, data.mounts or {} } or {}) do
        for _, row in ipairs(rows) do
          if row.kind == "world" and M.Fits(row, k, M.RecordName(k)) and M.Fits(row, rec, M.RecordName(rec)) then
            return true
          end
        end
      end
    end
  end
  return false
end

local function OnBossKilled(encounterID, encounterName, difficultyID, groupSize)
  encounterID = ToNumber(encounterID)
  if encounterID == 0 then   -- номера у боя нет: узнаём по имени
    encounterID = nil
  end
  local boss, player = Clean(encounterName), GetPlayer()

  -- ENCOUNTER_END и BOSS_KILL приходят об одном и том же бое.
  -- Имя босса или персонажа скрыто — записать нечего: и повтором такое событие не считаем, второе может их назвать.
  -- Номер скрыт в одном из двух — узнаём по имени.
  local dedupeKey = encounterID and ("id" .. encounterID) or "?"
  local nameKey = "name" .. (boss or "?")
  local now = GetTime()
  local last = lastKillAt[dedupeKey] or (dedupeKey == "?" or lastKillAt[nameKey .. "?"]) and lastKillAt[nameKey]
  if last and now - last < DUPLICATE_WINDOW then
    -- Номер назвало только второе событие: по нему узнают тёзок и то, чья это добыча в поиске рейда (ГМЖС там даёт Джайна).
    local rec = ns.unnumbered
    if rec and encounterID and rec.boss == boss then
      ns.unnumbered = nil
      ns.LocalShift(rec)
      rec.encounterID = encounterID
      ns.LocalShift(rec, 1)
      ns.rev = (ns.rev or 0) + 1
      ns.Changed()
    end
    return
  end
  for key, at in pairs(lastKillAt) do   -- храним только последнюю минуту
    if now - at >= DUPLICATE_WINDOW then
      lastKillAt[key] = nil
    end
  end
  if boss and player.name then
    lastKillAt[nameKey] = now
    lastKillAt[dedupeKey == "?" and nameKey .. "?" or dedupeKey] = now   -- «имя?» — бой без номера: второй с номером — он же
  end

  -- Через несколько секунд перечитаем сохранения подземелий: так босс
  -- попадёт в журнал, даже если имя в событии оказалось скрытым.
  if C_Timer then
    killScanUntil = GetTime() + 30
    C_Timer.After(5, RequestLockouts)
  end

  if not boss or not player.name then
    return
  end

  local instanceName, instanceType, instanceDifficulty, _, _, _, _, map = GetInstanceInfo()
  if issecretvalue(instanceType) then
    instanceType = nil
  end
  difficultyID = ToNumber(difficultyID)
  if not difficultyID or difficultyID == 0 then
    difficultyID = ToNumber(instanceDifficulty)
  end

  local stamp = time()
  local rec = BaseRecord(player, stamp)
  rec.id = encounterID and string.format("K-%s-%d-%d", player.key, encounterID, stamp) or ns.Journal.NewId("K", player.key, stamp)
  rec.boss = boss
  rec.encounterID = encounterID
  rec.instance = Clean(instanceName)
  rec.kind = KIND_BY_INSTANCE_TYPE[instanceType or "none"] or "world"
  rec.difficultyID = difficultyID
  rec.difficulty = DifficultyName(difficultyID)
  rec.daily = ns.DailyMythic(ToNumber(map), difficultyID)
  rec.finder = rec.kind == "party" and ns.InFinder() or nil   -- внутрь перенёс поиск подземелий: вход этому персонажу может быть закрыт (Access.lua)
  rec.weekEnd = WeekEnd()
  if rec.weekEnd and (instanceType == "none" or rec.kind == "raid") and BossDone(player, rec) then
    return
  end
  -- Отмечен рукой, а потом убит: убийство одно, как и у найденного в сохранениях (ScanLockouts). Где сохранения нет, это уже следующее.
  if rec.kind == "raid" or rec.kind == "party" and not ns.CanRepeat(ToNumber(map), difficultyID) then
    rec.hand = ns.SameKill(rec, player.key, true) == "hand" or nil
  end

  if AddRecord(rec) then
    ns.unnumbered = not encounterID and rec or nil
    Announce(rec)
  end
end

---------------------------------------------------------------------------
-- Рары (Исхак Повелитель Четырех Ветров и т. п.): это не бои — ни ENCOUNTER_END, ни BOSS_KILL, ни сохранений.
-- Попытка — когда открылась добыча с трупа НИП, с которого падает несобранный маунт со строки «Мировые боссы»
-- (ns.RareRow, по списку из таблицы). Имя берём у цели или существа под курсором с тем же GUID, что у трупа.
-- Если этот же босс уже записан за последние 15 минут (убийство, сохранения), второй раз не пишем — кроме убийства до
-- ежедневного сброса: после него это новая попытка.
---------------------------------------------------------------------------
local LOOT_REPEAT = 15 * 60
local lootedGuids = {}

-- Рары, которых игрок видел (цель, под курсором, табличка над головой): GUID → имя. К моменту добычи цель могла
-- смениться, а курсор уйти — тогда имя трупа берётся отсюда.
local RARE_CLASS = { rare = true, rareelite = true }
local rareNames, rareCount = {}, 0

local function RememberRare(unit)
  if not UnitClassification or not unit then
    return
  end
  local class = UnitClassification(unit)
  if issecretvalue(class) or not class or not RARE_CLASS[class] then
    return
  end
  local guid, name = UnitGUID(unit), UnitName(unit)
  if issecretvalue(guid) or not guid or issecretvalue(name) or not name or rareNames[guid] then
    return
  end
  if rareCount >= 100 then
    rareNames, rareCount = {}, 0
  end
  rareNames[guid] = name
  rareCount = rareCount + 1
  ns.FrontMet(unit)   -- рар фронта: взята ли добыча этого цикла, надо знать до боя (Warfronts.lua)
end

local function NameOfGuid(guid)
  for _, unit in ipairs({ "target", "mouseover" }) do
    local g = UnitGUID and UnitGUID(unit)
    if not issecretvalue(g) and g and g == guid then
      local name = UnitName(unit)
      if not issecretvalue(name) and name then
        return name
      end
      break
    end
  end
  return rareNames[guid]
end

-- npc — строка узнана по номеру существа: у неё одно название на много раров («любой редкий монстр зоны»), поэтому повтором
-- считается только тот же номер.
local function RecentlyRecorded(player, boss, stamp, npc, mount, real)
  local want = ns.Norm and ns.Norm(boss) or boss
  for i = #db.kills, 1, -1 do
    local rec = db.kills[i]
    if (tonumber(rec.time) or 0) < stamp - LOOT_REPEAT then
      break
    end
    if rec.charKey == player.key and (rec.kind == "world" or rec.kind == "manual") and (ns.Norm and ns.Norm(rec.boss) or rec.boss) == want
        and ns.Match.RareWait(tonumber(rec.time) or 0, "daily", stamp) > 0
        and (not npc or rec.kind == "manual" or tostring(rec.id or ""):find("-" .. npc .. "-", 1, true)) then
      return true
    end
  end
  -- Этот же рар или мировой босс (mount - его маунт) уже отмечен рукой, и новой добычи с него с тех пор быть не могло. Рукой
  -- пишут коротко («Исхак») и на своём языке, поэтому сверяем по строке каталога, с её откатом, а не по имени и 15 минутам (3.3.0).
  -- Мировой босс даёт добычу раз в неделю: ему хватает и записи о прежнем убийстве.
  local M, weekEnd = ns.Match, WeekEnd()
  local npcs = mount and ns.RareNpcs(mount) or 0
  local called = npcs > 1 and real and M.Prepare(M.Norm(real))   -- «любой рар зоны», «Пузцилла / Вракс'тул»: у каждого свой откат
  for _, row in ipairs(mount and ns.CATALOG and ns.CATALOG.items or {}) do
    if row.id == mount and (row.kind == "rare" or row.kind == "world") then
      for _, k in ipairs(db.kills) do
        local t = tonumber(k.time) or 0
        -- рар фронта - и записи журнала: игра может молчать о его добыче (FrontLoot), а она одна на цикл
        local front = row.kind == "rare" and k.kind == "world" and ns.FRONT_RARES[mount]
        if (k.kind == "manual" or row.kind == "world" and k.kind == "world" or front) and k.charKey == player.key and M.Fits(row, k, M.RecordName(k))
            and (not called or M.MatchPrepared(M.Prepare(M.Norm(k.boss)), called, true)) then
          local wait = row.kind == "rare" and (npcs < 2 or called) and ns.RareFreeIn(row, player.key, t, stamp, weekEnd) or 0
          if row.kind == "world" and weekEnd and k.weekEnd == weekEnd or wait == math.huge and ns.FrontSame(mount, player.key, t)
              or not front and (wait > 0 and wait < math.huge or t >= stamp - LOOT_REPEAT and M.RareWait(t, "daily", stamp) > 0) then
            return true
          end
        end
      end
    end
  end
  return false
end

-- Добыча рара взята: запись в журнал и строка попытки. mob — обычный моб, которого фармят пачками.
function ns.AddRare(player, stamp, npc, name, mob)
  local rec = BaseRecord(player, stamp)
  rec.id = string.format("D-%s-%s-%d", player.key, npc, stamp)
  rec.boss = name
  rec.kind = "world"
  rec.difficultyID = 0
  rec.weekEnd = WeekEnd()
  if not AddRecord(rec) then
    return false
  end
  ns.mobs = mob and rec or nil
  Announce(rec)
  return true
end

--- Рар, у которого нечего обыскивать (Shadowlands.lua): что добыча на сегодня взята, сказала сама игра. true — записано.
function ns.RareTaken(npc)
  local name, mount = ns.RareRowForNpc(npc)
  local player, stamp = GetPlayer(), time()
  if not name or not player.name or ns.OtherCovenant(mount, player.key) or RecentlyRecorded(player, name, stamp, npc, tonumber(mount)) then
    return false
  end
  for i = #db.kills, 1, -1 do
    local rec = db.kills[i]
    local t = tonumber(rec.time) or 0
    if t < stamp - 86400 then
      break
    end
    -- только добыча: правка числа попыток и «не фармлю» с этим же именем ни при чём
    if rec.charKey == player.key and rec.kind == "world" and rec.boss == name and ns.Match.RareWait(t, "daily", stamp) > 0 then
      return false   -- сегодняшняя добыча уже в журнале: труп всё-таки открылся раньше или был /reload
    end
  end
  return ns.AddRare(player, stamp, npc, name)
end

local function OnLootReady()
  if not GetNumLootItems or not GetLootSourceInfo or not ns.RareRow then
    return
  end
  local guids = {}
  for slot = 1, (ToNumber(GetNumLootItems()) or 0) do
    local sources = { GetLootSourceInfo(slot) }   -- guid, количество, guid, количество…
    for i = 1, #sources, 2 do
      local g = sources[i]
      if type(g) == "string" and not issecretvalue(g) and g:find("^Creature%-") and not lootedGuids[g] then
        guids[g] = true
      end
    end
  end
  local player = GetPlayer()
  for guid in pairs(guids) do
    local npc = guid:match("^Creature%-%d+%-%d+%-%d+%-%d+%-(%d+)%-") or "0"
    -- сначала по номеру существа: строка, которую по имени не узнать (завоеватель Зандалари №2, любой рар зоны)
    local byNpc, mount = ns.RareRowForNpc(npc)
    local name, ours = byNpc or Clean(NameOfGuid(guid)), byNpc
    if name and not byNpc then
      ours, mount = ns.RareRow(name, tonumber(npc))
    end
    if ours then
      lootedGuids[guid] = true   -- только рары со строкой: трупов обычных монстров за вечер — тысячи
    end
    local stamp = time()
    -- маунт выпасть не мог, это не попытка: добыча рара фронта в этом цикле уже взята или маунт - для другого ковенанта
    local spent = ours and (ns.FrontLoot(mount) or ns.OtherCovenant(mount, player.key))
    local mob = ours and ns.IsMobs(mount)   -- фарм обычных мобов: отката нет, каждый труп - попытка
    if ours and not spent and player.name and not (mob and ns.AnotherMob(player.key, name, stamp))
        and (mob or not RecentlyRecorded(player, name, stamp, byNpc and npc, tonumber(mount), byNpc and Clean(NameOfGuid(guid)))) then
      ns.AddRare(player, stamp, npc, name, mob)
    end
  end
end

---------------------------------------------------------------------------
-- Бонусный бросок («монетка») после мирового босса
---------------------------------------------------------------------------
-- Ещё один бросок на добычу — ещё одна попытка на маунта (так считает и Rarity; отсюда были расхождения у Ша Злости,
-- Галеона, Налака и Ундасты). Узнаём по тому, что валюта бонусного броска убыла на 1 вскоре после убийства мирового
-- босса; попытка — вторая запись того же босса с coin = true (программа считает её как обычное убийство).
local COIN_CURRENCIES = { [697] = true, [752] = true, [776] = true, [994] = true, [1129] = true, [1273] = true, [1580] = true }
local COIN_WINDOW = 600

local function OnCurrency(currencyID, _, change)
  if issecretvalue(currencyID) or issecretvalue(change) then
    return
  end
  if not COIN_CURRENCIES[ToNumber(currencyID) or 0] or (ToNumber(change) or 0) >= 0 then
    return
  end
  local player = GetPlayer()
  local stamp = time()
  -- Скан сохранений дописывает прежние убийства («W-…», «L-…») с нынешним временем: бросок — за них, только если записи
  -- самого боя нет (имя в событии было скрыто).
  local last, saved
  for i = #db.kills, 1, -1 do
    local rec = db.kills[i]
    if (tonumber(rec.time) or 0) < stamp - COIN_WINDOW then
      break
    end
    -- последнее убийство босса этим персонажем: бросок — за него. Если это не мировой босс (рейд, подземелье) или рар
    -- (номер «D-…», бонусного броска у раров нет) — бросок не наш, дальше назад не смотрим
    local boss = rec.kind == "world" or rec.kind == "raid" or rec.kind == "party" or rec.kind == "scenario"
    if rec.charKey == player.key and boss and not rec.coin then
      if not tostring(rec.id or ""):find("^[WL]%-") then
        if not (saved and tostring(rec.id or ""):sub(1, 2) == "D-") then   -- у рара броска нет: он - за босса после него
          last = rec
        end
        break
      end
      saved = saved or rec
    end
  end
  last = last or saved
  if not last or last.kind ~= "world" or tostring(last.id or ""):sub(1, 2) == "D-" or last.coined then
    return   -- бросок за рейд или подземелье, за рара не бывает; на одно убийство — один бросок
  end
  last.coined = true
  local extra = BaseRecord(player, stamp)
  extra.id = string.format("B-%s-%d", player.key, stamp)
  extra.boss = last.boss
  extra.kind = "world"
  extra.difficultyID = 0
  extra.weekEnd = last.weekEnd
  extra.coin = true
  if AddRecord(extra) then
    Announce(extra)
  end
end

---------------------------------------------------------------------------
-- Напоминание при входе: сколько осталось у этого персонажа и с чего начать (настройка «При входе — что осталось»)
---------------------------------------------------------------------------
local function LoginNote()
  if db.quiet or db.loginNote == false or not ns.GetRemaining then
    return
  end
  local r = ns.GetRemaining()
  if type(r) ~= "table" or r.state ~= "ok" or (tonumber(r.total) or 0) == 0 then
    return
  end
  if r.left == 0 then
    Print(string.format(L.login_done, r.name) .. ns.HiddenNote())
    return
  end
  -- первое из счёта, что ещё не убито, — рейд или подземелье (где), иначе мировой босс или рар (кто)
  local first
  for _, e in ipairs(r.items or {}) do
    if type(e.item) == "table" and not e.done and ns.InCount(e) then
      local where = (e.item.kind == "raid" or e.item.kind == "dungeon") and ns.Shown(e.item, "place") or ""
      first = where ~= "" and where or ns.Shown(e.item, "boss")
      break
    end
  end
  Print(string.format(L.login_left, r.name, r.left, r.total, tostring(first or "?")) .. ns.HiddenNote())
end
ns.LoginNote = LoginNote

---------------------------------------------------------------------------
-- Сохранения подземелий и мировых боссов этой недели
---------------------------------------------------------------------------
local function WeekKey(kind, difficultyID, boss, stamp, daily)
  return string.format("%s|%d|%s%s", kind or "", difficultyID or 0, boss or "", ns.LockoutDay(kind, difficultyID, stamp, daily))
end

-- Что уже записано этому персонажу за неделю: один проход по журналу на скан,
-- дальше проверка за O(1) (раньше — поиск по всему журналу на каждого босса).
local function WeekIndex(player, weekEnd)
  local index = {}
  for _, rec in ipairs(db.kills) do
    if rec.charKey == player.key and rec.weekEnd == weekEnd then
      index[WeekKey(rec.kind, rec.difficultyID, rec.boss, rec.time, rec.daily)] = true
      if rec.difficultyID == 23 and not rec.daily then   -- до 3.3.0 пометки не было: сегодняшнее сохранение - это та же запись
        index[WeekKey(rec.kind, 23, rec.boss, rec.time, true)] = true
      end
    end
  end
  return index
end

-- Группа уже убила часть боссов, и игра спрашивает, привязать ли персонажа к её сохранению: кто мёртв до ответа, того убили без
-- него. Скан запишет таких с again: на этой неделе закрыты, но не попытка (программа понимает эту пометку с 2.8).
-- db.lock = { key — персонаж, map, size, till — сброс этих боссов, ends — когда игра согласится сама, boss = { [Norm(имя)] = true }, yes }.
-- Согласился (или вышло время) — помнится до сброса, хоть он сразу вышел или сделал /reload до скана. Отказался или вышел без
-- ответа — сохранения нет: забыть, иначе за чужих сошли бы его собственные убийства.

local function LockSize(difficultyID)   -- в старых рейдах сохранение одно на все сложности (Match.lua, Closes)
  difficultyID = ToNumber(difficultyID)
  return difficultyID and difficultyID >= 3 and difficultyID <= 6 and 3 or difficultyID
end

-- Старый рейд переключили на другую сложность после убийства: сохранение одно, и убитый босс виден в нём уже под новой.
-- Прежние - те сложности старых рейдов (3-6), сохранения которых в списке нет: покажет игра два - значит, это и правда два убийства.
local function Others(place, difficultyID)
  local open, others = {}, {}
  if difficultyID < 3 or difficultyID > 6 then
    return nil
  end
  for i = 1, ToNumber(GetNumSavedInstances()) or 0 do
    local instanceName, _, _, difficulty, locked, extended, _, _, _, _, _, _, _, instanceID = GetSavedInstanceInfo(i)
    if (locked or extended) and place == (ToNumber(instanceID) or Clean(instanceName) or i) then
      open[ToNumber(difficulty) or 0] = true
    end
  end
  for id = 3, 6 do
    others[#others + 1] = not open[id] and id or nil
  end
  return others
end

-- Сохранение кончается сейчас, а до сброса ещё далеко: сброс только что прошёл, список - вчерашний (прошлой недели).
local function Outlived(kind, difficultyID, reset, daily)
  local left = kind == "party" and (difficultyID == 2 or daily) and ns.UntilDaily() or SecondsUntilReset()
  return reset <= 600 and left ~= nil and left > 3600
end

--- Сохранение этого персонажа в старом рейде: на какой оно сложности. Оно там одно, и на другую игра до сброса может не пустить.
function ns.SavedOn(map)
  for i = 1, ToNumber(GetNumSavedInstances and GetNumSavedInstances()) or 0 do
    local _, _, reset, difficulty, locked, extended, _, _, _, _, _, dead, _, place = GetSavedInstanceInfo(i)
    difficulty = ToNumber(difficulty) or 0
    if (locked or extended) and difficulty >= 3 and difficulty <= 6 and ToNumber(place) == map and (ToNumber(dead) or 1) > 0
      and not Outlived("raid", difficulty, ToNumber(reset) or 0) then
      return difficulty
    end
  end
end

-- asked — игра ждёт ответа; без этого она только предупреждает, и «Принять» ещё не сохранение.
local function OnLockPrompt(asked)
  local left, _, total, dead = GetInstanceLockTimeRemaining()
  db.lock = nil
  if (ToNumber(dead) or 0) == 0 then
    return
  end
  local _, kind, difficultyID, _, _, _, _, map = GetInstanceInfo()
  local boss = {}
  for i = 1, ToNumber(total) or 0 do
    local name, _, isKilled = GetInstanceLockTimeRemainingEncounter(i)
    name = Clean(name)
    if name and not issecretvalue(isKilled) and isKilled then
      boss[ns.Norm(name)] = true
    end
  end
  db.lock = { key = GetPlayer().key, map = ToNumber(map), size = LockSize(difficultyID), boss = boss,
              till = kind == "raid" and WeekEnd() or time() + (ns.UntilDaily() or 86400),
              ends = asked and time() + (ToNumber(left) or 0) or nil }
end

local function OnLockAnswer(yes)
  local lock = db and db.lock
  if type(lock) == "table" and lock.ends then
    if yes then lock.yes = true else db.lock = nil end
  end
end

-- Чужое сохранение, которое сейчас в силе у этого персонажа.
local function MyLock(player)
  local lock = db.lock
  if type(lock) ~= "table" or type(lock.boss) ~= "table" or time() >= (tonumber(lock.till) or 0) then
    db.lock = nil
  elseif lock.key == player.key then
    if lock.yes or ToNumber((select(8, GetInstanceInfo()))) == lock.map then
      return lock
    end
    db.lock = nil
  end
end

local function ScanLockouts()
  local player = GetPlayer()
  if not player.name then
    return 0
  end
  local weekEnd = WeekEnd()
  local stamp = time()
  local added = 0
  local found = {}
  local seen = WeekIndex(player, weekEnd)
  local theirs, lock = 0, MyLock(player)

  local count = ToNumber(GetNumSavedInstances and GetNumSavedInstances()) or 0
  for i = 1, count do
    local instanceName, _, reset, difficultyID, locked, extended, _, isRaid, _,
      difficultyName, numEncounters, _, _, instanceID = GetSavedInstanceInfo(i)
    reset = ToNumber(reset)
    local kind = isRaid and "raid" or "party"
    difficultyID = ToNumber(difficultyID)
    local daily = ns.DailyMythic(ToNumber(instanceID), difficultyID)
    -- продлённые сохранения пропускаем: убийство могло быть на прошлой неделе
    if locked and not extended and reset and reset > 0 and not Outlived(kind, difficultyID, reset, daily) then
      local lockEnd = RoundTime(stamp + reset)
      local place = ToNumber(instanceID) or Clean(instanceName) or i
      local others = isRaid and Others(place, difficultyID or 0)
      for j = 1, ToNumber(numEncounters) or 0 do
        local bossName, _, isKilled = GetSavedInstanceEncounterInfo(i, j)
        local boss = Clean(bossName)
        local key = boss and WeekKey(kind, difficultyID, boss, stamp, daily)
        if boss and not issecretvalue(isKilled) and isKilled and not seen[key] then
          seen[key] = true
          local rec = BaseRecord(player, stamp)
          rec.id = string.format("L-%s-%s-%d-%d-%d", player.key, tostring(place),
            difficultyID or 0, j, lockEnd)
          rec.boss = boss
          rec.instance = Clean(instanceName)
          rec.kind = kind
          rec.difficultyID = difficultyID
          rec.difficulty = Clean(difficultyName) or DifficultyName(difficultyID)
          rec.daily = daily
          rec.weekEnd = weekEnd or lockEnd
          rec.again = lock and lock.map == ToNumber(instanceID) and LockSize(lock.size) == LockSize(difficultyID)
            and lock.boss[ns.Norm(boss)] or nil
          local new, again
          local same = ns.SameKill(rec, player.key, nil, others)
          if same ~= "kill" then
            rec.hand = same == "hand" or nil   -- уже отмечен рукой: убийств этой недели от записи не прибавилось
            new, again = ns.Journal.AddSaved(rec, others)
          end
          if new and rec.again then
            theirs = theirs + 1
          elseif new then
            added = added + 1
            found[#found + 1] = not again and rec or nil
          end
        end
      end
    end
  end

  count = ToNumber(GetNumSavedWorldBosses and GetNumSavedWorldBosses()) or 0
  for i = 1, count do
    local name, worldBossID, reset = GetSavedWorldBossInfo(i)
    local boss = Clean(name)
    reset = ToNumber(reset)
    local key = boss and WeekKey("world", 0, boss)
    if boss and reset and reset > 0 and not seen[key] and not Outlived("world", 0, reset) then
      seen[key] = true
      local lockEnd = RoundTime(stamp + reset)
      local rec = BaseRecord(player, stamp)
      rec.id = string.format("W-%s-%s-%d", player.key, tostring(ToNumber(worldBossID) or boss), lockEnd)
      rec.boss = boss
      rec.kind = "world"
      rec.difficultyID = 0
      rec.weekEnd = weekEnd or lockEnd
      local new, again
      if not BossDone(player, rec) then
        new, again = ns.Journal.AddSaved(rec)
      end
      if new then
        added = added + 1
        found[#found + 1] = not again and rec or nil
      end
    end
  end

  return added, found, theirs
end

local function RunScan()
  local added, found, theirs = ScanLockouts()
  if not ns.scanned then
    -- первый скан за сеанс: убийства до входа записаны — теперь можно сверять попытки со статистикой игры (Standalone.lua)
    ns.scanned = true
    if ns.standalone then
      ns.BuildStandalone()
    end
  end
  if added > 0 and not manualScanPending and GetTime() <= killScanUntil then
    -- босса только что убили, но событие пришло без имени (Midnight прячет его) или его не было вовсе
    -- (мировые боссы) — запись нашлась в сохранениях: про попытку говорим так же, как после обычного убийства
    for _, rec in ipairs(found) do
      AnnounceAttempts(rec)
    end
  end
  ns.AskAgain()   -- маунт выпал или приобретён: теперь босс, убитый без имени, известен (Bought.lua)
  if (theirs or 0) > 0 and not db.quiet then
    Print(string.format(L.scan_again, theirs))
  end
  if manualScanPending then
    manualScanPending = false
    if added > 0 then
      Print(string.format(L.scan_added, added))
    else
      Print(L.scan_none)
    end
  elseif added > 0 and not db.quiet then
    Print(string.format(L.scan_found, added))
  end
end

-- UPDATE_INSTANCE_INFO приходит пачками — сканируем раз в секунду.
local function QueueScan()
  if scanQueued then
    return
  end
  scanQueued = true
  C_Timer.After(1, function()
    scanQueued = false
    SafeCall(RunScan)
  end)
end

---------------------------------------------------------------------------
-- Новый маунт (NEW_MOUNT_ADDED) → «Собрано?» в таблице
---------------------------------------------------------------------------
-- Источник из журнала маунтов («|cFFFFD200Добыча:|r Скади…|n…») без кодов цвета и разметки.
local function CleanSource(text)
  if issecretvalue(text) or text == nil then
    return nil
  end
  text = tostring(text)
  text = text:gsub("|c%x%x%x%x%x%x%x%x", "")
  text = text:gsub("|r", "")
  text = text:gsub("|n", " / ")
  text = text:gsub("|T.-|t", "")
  text = text:gsub("|A.-|a", "")
  text = text:gsub("|H.-|h(.-)|h", "%1")
  return Clean(text)
end

-- Оповещение о выпавшем маунте: строка в чате, панель, группа / гильдия; db.drops — памятка для «Выпавших»
-- (bag — замечен в сумке, ещё не изучен: когда изучат, второй раз не оповещать).
local function AnnounceDrop(mountID, name, drop, stamp, player, bag)
  db.drops = type(db.drops) == "table" and db.drops or {}
  ns.History.Drop(db, mountID, stamp, player.key, player.name)
  db.drops[tostring(mountID)] = { n = tonumber(drop.n) or 0, time = stamp, char = player.name, bag = bag or nil, owner = player.key, row = drop.row }
  if ns.Guild and ns.Guild.Current() and ns.Guild.Current()[4] then ns.Guild.Changed() end
  local _, _, icon = C_MountJournal.GetMountInfoByID(mountID)
  drop.icon = icon
  if (tonumber(drop.n) or 0) > 0 and not db.quiet then
    Print(string.format(L.alert_chat, name, drop.n))
  end
  if ns.ShowDrop then
    SafeCall(ns.ShowDrop, drop)
  end
  if ns.TellDrop then
    SafeCall(ns.TellDrop, name, drop.n)   -- в группу / гильдию — только если игрок включил (настройки)
  end
end

-- Изученный маунт списка: выпал или приобретён (Bought.lua). asked — спрашиваем снова (ns.AskAgain): босса, убитого без имени, находит только
-- скан сохранений (killScanUntil), а изучают маунта и через пару секунд. last — ждать больше нечего. Возвращает true, когда решено.
local function SettleMount(mountID, name, drop, rec, player, asked, last)
  local noted = type(db.drops) == "table" and db.drops[tostring(mountID)]
  if type(noted) == "table" and noted.bag then
    noted.bag = nil   -- оповестили, когда предмет попал в сумку (OnBagsChanged); теперь изучен — второй раз не нужно
    rec.row = noted.row
  elseif not last and GetTime() <= killScanUntil and (not drop.killed or ns.ItemAsked(mountID)) then   -- откуда предмет, важнее: босс убит и после него
    if not asked then
      ns.AskLater(killScanUntil + 1, function(final)
        return SettleMount(mountID, name, ns.DropInfo(mountID, drop), rec, player, true, final)
      end)
    end
    return
  elseif ns.IsBought(mountID, drop) then   -- чёрный рынок, подарок: не «выпал» (Bought.lua)
    rec.bought = true
    ns.NoteBought(mountID, drop, rec.time, player)
  else
    -- памятка для вкладки «Выпавшие»: с какой попытки, когда и кому (журнал могут очистить, а это останется)
    rec.row = drop.row   -- и программе: у маунта бывает две строки (Синий дракон)
    AnnounceDrop(mountID, name, drop, rec.time, player)
  end
  return true
end

local function OnMountAdded(mountID, tries)
  mountID = ToNumber(mountID)
  local journal = C_MountJournal
  if not mountID or not journal or not journal.GetMountInfoByID then
    return
  end
  local name = journal.GetMountInfoByID(mountID)
  name = Clean(name)
  local player = GetPlayer()
  if not name or not player.name then
    if not name and C_Timer and (tries or 0) < 5 then   -- названия игра ещё не знает: спросим чуть позже
      C_Timer.After(2, function() OnMountAdded(mountID, (tries or 0) + 1) end)
    end
    return
  end
  -- оповещение: что известно о маунте, пока он ещё числится несобранным
  local drop = ns.DropInfo and select(2, pcall(ns.DropInfo, mountID))
  if ns.CollectionAdd then
    SafeCall(ns.CollectionAdd, mountID, name)
  end
  local from
  if journal.GetMountInfoExtraByID then
    local _, _, sourceText = journal.GetMountInfoExtraByID(mountID)
    from = CleanSource(sourceText)
  end
  local rec = BaseRecord(player, time())
  rec.id = string.format("C-%s-%d", player.key, mountID)
  rec.kind = "mount"
  rec.boss = name          -- у записи всегда есть «boss»; для маунта это его имя
  rec.mount = name
  rec.mountID = mountID
  rec.from = from          -- откуда маунт, по журналу маунтов: по нему таблица узнаёт босса
  local added = AddRecord(rec)
  if added and not db.quiet then
    Print(string.format(L.mount_added, name))
  end
  if added and type(drop) == "table" then
    SettleMount(mountID, name, drop, rec, player)
  end
end

---------------------------------------------------------------------------
-- Маунт в сумке (3.0.13): предмет маунта со строки «Попыток» попал в сумки — оповещение сразу, а не когда игрок
-- его изучит (NEW_MOUNT_ADDED приходит только тогда; Rarity тоже смотрит сумки). Сумки сравниваются с прошлым
-- осмотром: что лежало при входе в игру — не новое. Выпадение — если этот персонаж за сутки убил того, с кого маунт падает
-- (drop.killed, Alert.lua); иначе предмет принесли: почта, банк, чёрный рынок (ns.BroughtIn, Bought.lua).
---------------------------------------------------------------------------
local bagMounts            -- itemID → номер маунта: предметы маунтов в сумках на прошлом осмотре (nil — ещё не смотрели)
local mountOfItem = {}     -- itemID → номер маунта или false (GetMountFromItem — один раз на предмет)

-- Предметы маунтов в сумках; nil — сумки ещё не загружены (у рюкзака 0 ячеек).
local function BagMountItems()
  local bags, journal = C_Container, C_MountJournal
  if not (bags and bags.GetContainerNumSlots and bags.GetContainerItemID and journal and journal.GetMountFromItem) then
    return nil
  end
  if (bags.GetContainerNumSlots(0) or 0) == 0 then
    return nil
  end
  local found = {}
  for bag = 0, NUM_BAG_SLOTS or 4 do
    for slot = 1, bags.GetContainerNumSlots(bag) or 0 do
      local itemID = ToNumber(bags.GetContainerItemID(bag, slot))
      if itemID then
        local mountID = mountOfItem[itemID]
        if mountID == nil then
          mountID = ToNumber(journal.GetMountFromItem(itemID)) or ns.MOUNT_ITEMS[itemID] or false
          mountOfItem[itemID] = mountID
        end
        if mountID then
          found[itemID] = mountID
        end
      end
    end
  end
  return found
end

-- Предмет маунта попал в сумки. asked — спрашиваем снова, это прошлый ответ ns.DropInfo: убийство без имени находит только скан сохранений
-- (killScanUntil), до него о боссе ничего не известно. last — ждать больше нечего. Возвращает true, когда решено.
local function OnMountItem(mountID, stamp, player, asked, last)
  local noted = type(db.drops) == "table" and db.drops[tostring(mountID)]
  local name, _, _, _, _, _, _, _, _, _, collected = C_MountJournal.GetMountInfoByID(mountID)
  -- пока ждали скана, маунта могли изучить: тогда решает SettleMount (его спросят следом), а откуда предмет, говорим мы
  if collected and (not asked or noted) or type(noted) == "table" and noted.bag or ns.BoughtOf(mountID) then
    return true
  end
  if not asked then
    ns.RareLoot(mountID)
  end
  local drop = ns.DropInfo(mountID, asked)
  if not drop then
    return true   -- не из списка
  end
  name = Clean(name) or drop.name   -- игра назовёт его позже, а предмет во второй раз новым не будет
  local wait = not last and GetTime() <= killScanUntil
  if drop.killed or ns.COVENANT_MOUNTS[mountID] and not wait then   -- маунта ковенанта принести неоткуда (Shadowlands.lua)
    AnnounceDrop(mountID, name, drop, stamp, player, true)
    ns.MountLater(mountID, name, bagMounts)
    Changed()
  elseif wait then
    if not asked then
      ns.AskLater(killScanUntil + 1, function(final) return OnMountItem(mountID, stamp, player, drop, final) end, mountID)
    end
    return
  else
    ns.BroughtIn(mountID)
  end
  return true
end

local function OnBagsChanged()
  local now = BagMountItems()
  if not now then
    return
  end
  local before = bagMounts
  bagMounts = now
  if not before then
    return   -- первый осмотр: то, что уже лежит, — не новое
  end
  local player = GetPlayer()
  local stamp = time()
  for itemID, mountID in pairs(now) do
    if not before[itemID] and player.name then
      SafeCall(OnMountItem, mountID, stamp, player)
    end
  end
end

---------------------------------------------------------------------------
-- Действия (их вызывают окно и чат-команды)
---------------------------------------------------------------------------
-- Игрок пишет имя, которое видит в окне, а строки списка знают босса по-русски и по-английски. Имя на языке аддона
-- превращаем в имя из списка: его узнают и аддон, и программа (в журнале оно снова показывается переводом).
local function ListedBoss(text)
  local M, data = ns.Match, MountSheetSyncSheet
  local typed = M.Prepare(M.Norm(text))
  local partial
  local function Look(list)
    for _, item in ipairs(list or {}) do
      for _, name in ipairs(type(item.names) == "table" and item.names or {}) do
        if M.MatchPrepared(typed, M.Prepare(name), true) then
          return text
        end
      end
      local shown = ns.Shown(item, "boss")
      if type(shown) == "string" and item.src ~= "reward" then
        if M.Norm(shown) == M.Norm(text) then
          return item.boss
        elseif not partial and M.MatchPrepared(typed, M.Prepare(M.Norm(shown)), true) then
          partial = item.boss
        end
      end
    end
  end
  for _, ch in ipairs(type(data) == "table" and type(data.chars) == "table" and data.chars or {}) do
    local boss = Look(ch.items) or Look(ch.off)
    if boss then
      return boss
    end
  end
  return Look(ns.CATALOG and ns.CATALOG.items) or partial or text   -- списка нет или в нём никого: имя знает и сам аддон
end

local function AddManual(text)
  local boss = Clean(text)
  if not boss then
    Print(string.format(L.manual_need_boss, L.manual_example))
    return false
  end
  local player = GetPlayer()
  if not player.name then
    return false
  end
  local stamp = time()
  local rec = BaseRecord(player, stamp)
  rec.id = ns.Journal.NewId("M", player.key, stamp)
  rec.kind = "manual"
  rec.boss = ListedBoss(boss)
  rec.weekEnd = WeekEnd()
  -- есть ли такой босс в списке (хоть скрытый, хоть «не фармлю») и не убит ли он уже: вторая отметка — лишняя попытка
  local r, M = ns.GetRemaining(), ns.Match
  local found, open = false, false
  local sheet = type(MountSheetSyncSheet) == "table" and MountSheetSyncSheet or {}   -- списка программы может и не быть
  local known = M.KnownIds(sheet)
  -- строки «не фармлю» в списке не разобраны: убит ли босс — по отметке таблицы и журналу, с тем же откатом, что в списке
  local function Killed(item)
    local cycle = ns.DungeonCycle(item)
    if cycle == "repeat" then return false end
    if item.y and item.kind ~= "rare" and not r.afterReset then return true end
    local every = item.kind == "rare" or cycle == "daily"
    for _, k in ipairs(db.kills) do
      local t = tonumber(k.time) or 0
      if k.charKey == player.key and k.boss and k.kind ~= "plan" and k.kind ~= "attempts" and k.kind ~= "mount" and k.kind ~= "reset"
         and (every or k.weekEnd == rec.weekEnd) and M.Closes(item, k, M.RecordName(k), known) then
        local wait = item.kind == "rare" and ns.RareFreeIn(item, player.key, t, stamp, rec.weekEnd) or every and M.RareWait(t, "daily", stamp, rec.weekEnd)
        if not wait or wait == math.huge and ns.FrontSame(item.id, player.key, t) or wait > 0 and wait < math.huge then
          return true
        end
      end
    end
    return false
  end
  if r.state ~= "ok" then   -- персонажа в списке нет (галочка снята): второй отметки за неделю всё равно не надо
    local free
    for _, list in ipairs({ ns.CATALOG and ns.CATALOG.items or {}, type(sheet.mounts) == "table" and sheet.mounts or {} }) do
      for _, item in ipairs(list) do   -- sheet.mounts: в своей таблице могут быть и свои строки
        if item.src ~= "reward" and ns.InGame(item) and not ns.OtherSide(item, player.key) and M.Fits(item, rec, M.RecordName(rec), known) then
          found, free = true, free or not Killed(item)
        end
      end
    end
    open = free or false
  else
    local function look(item, done)
      if type(item) == "table" and M.Fits(item, rec, M.RecordName(rec), known) then
        found, open = true, open or not done
      end
    end
    for _, list in ipairs({ r.items, r.skipped or {}, r.early or {}, r.closed or {} }) do
      for _, e in ipairs(list) do look(e.item, e.done and not ns.FrontUnmarked(e)) end
    end
    for _, item in ipairs(r.marked or {}) do look(item, true) end
    for _, item in ipairs(r.off or {}) do
      look(item, type(item) == "table" and Killed(item))
    end
  end
  if found and not open then
    Print(string.format(L.manual_already, boss, player.name))
    return false
  end
  local other = false   -- маунт с этого босса только для другой фракции или другого ковенанта: это не попытка
  for _, item in ipairs(not found and ns.CATALOG and ns.CATALOG.items or {}) do
    if item.src ~= "reward" and M.Fits(item, rec, M.RecordName(rec), known) then
      other = ns.OtherSide(item, player.key)
      if not other then break end
    end
  end
  if other then
    Print(string.format(L.manual_other, boss, player.name))
    return false
  end
  if AddRecord(rec) then
    Print(string.format(L.manual_done, boss, player.name))
    if not found then   -- опечатка или босс, которого в списке нет: сказать сразу, а не молча ничего не отметить
      Print(L.manual_nomatch)
    end
    return true
  end
  return false
end

function ns.AddManual(text)
  local ok, added = pcall(AddManual, text)
  if ok and added then
    ns.Count("manual")
  end
  return ok and added or false
end

-- Счётчики пользования: только числа по дням (db.usage.days["2026-11-14"].tab_left = 3), хранятся 7 дней. Их читает
-- программа и отправляет, только если игрок согласился на статистику использования; без программы они никуда не уходят.
local USAGE_DAYS = 7
function ns.Count(what)
  if type(db) ~= "table" or type(what) ~= "string" then
    return
  end
  local usage = type(db.usage) == "table" and db.usage or {}
  db.usage = usage
  local days = type(usage.days) == "table" and usage.days or {}
  usage.days = days
  local today = (date or os.date)("%Y-%m-%d")
  local day = days[today]
  if type(day) ~= "table" then
    day = {}
    days[today] = day
    local known = {}
    for key in pairs(days) do
      known[#known + 1] = key
    end
    table.sort(known)
    for i = 1, #known - USAGE_DAYS do
      days[known[i]] = nil
    end
  end
  day[what] = (tonumber(day[what]) or 0) + 1
  usage.mapzeroth = C_AddOns and C_AddOns.IsAddOnLoaded and C_AddOns.IsAddOnLoaded("Mapzeroth") and true or false
end

-- Та же ли строка в отметке «не фармлю» / «снова фармлю»: список, босс, маунт и сложность.
local function SamePlan(e, rec)
  return type(e) == "table" and e.scope == rec.scope and e.list == rec.list and e.boss == rec.boss and e.mount == rec.mount
    and e.diff == rec.diff and e.place == rec.place
end

local function DropPlans(all, key, rec)
  local mine = type(all) == "table" and all[key]
  if type(mine) ~= "table" then
    return
  end
  for i = #mine, 1, -1 do
    if SamePlan(mine[i], rec) then
      table.remove(mine, i)
    end
  end
  if #mine == 0 then
    all[key] = nil
  end
end

-- Отметка, которую показывает аддон, пока программа не прислала новый список: db.notFarmed прячет строку, db.farmAgain
-- возвращает. stamp — с какого времени она считается новее списка (обычно время записи).
function ns.MarkPlan(key, rec, stamp)
  ns.ListTouched()
  db.notFarmed = type(db.notFarmed) == "table" and db.notFarmed or {}
  db.farmAgain = type(db.farmAgain) == "table" and db.farmAgain or {}
  DropPlans(db.notFarmed, key, rec)
  DropPlans(db.farmAgain, key, rec)
  if rec.farm then   -- одна строка места, выключенного целиком: оно остаётся выключенным, кроме неё (3.2.3)
    for _, e in ipairs(type(db.notFarmed[key]) == "table" and db.notFarmed[key] or {}) do
      if type(e) == "table" and e.scope == "place" and e.list == rec.list and ns.Norm(e.place) == ns.Norm(rec.place) then
        e.except = e.except or {}
        e.except[ns.PlanKey(rec)] = true
      end
    end
  end
  local into = rec.farm and db.farmAgain or db.notFarmed
  local mine = type(into[key]) == "table" and into[key] or {}
  into[key] = mine
  mine[#mine + 1] = { scope = rec.scope, list = rec.list, boss = rec.boss, mount = rec.mount, diff = rec.diff,
                      place = rec.place, time = stamp }
end

-- «Не фармлю»: строка (scope = "row") или весь рейд / подземелье (scope = "place") из списка «Осталось».
-- Программа снимет галочку «Фармлю» на листе персонажа; до этого строки прячутся здесь, в аддоне.
-- farm = true — наоборот, «снова фармлю» (только строка): программа вернёт галочку, до этого строку показывает аддон.
-- batch — много строк за раз ({ like }, ns.AddPlans): список без программы собирается один раз, в конце.
-- who — другой персонаж из таблицы ({ name, realm, key }, с этого аккаунта); nil — текущий. quiet — без строки в чат.
local function AddPlan(item, scope, farm, who, quiet, batch)
  if type(item) ~= "table" or (item.kind ~= "raid" and item.kind ~= "dungeon") then
    return false
  end
  local player = who or GetPlayer()
  if not player.name or not player.key or player.key == "?" then
    return false
  end
  farm = farm == true
  if farm and scope == "place" then
    return false
  end
  scope = scope == "place" and "place" or "row"
  local place = Clean(item.place)
  if scope == "place" and not place then
    return false
  end
  local stamp = time()
  local rec = BaseRecord(player, stamp)
  rec.id = ns.Journal.NewId("P", player.key, stamp)
  rec.kind = "plan"
  rec.list = item.kind
  rec.scope = scope
  rec.boss = Clean(item.boss) or place or "?"
  rec.mount = Clean(item.mount)
  rec.diff = Clean(item.diff)
  rec.place = place
  rec.farm = farm
  if batch then
    batch.id = batch.id or rec.id
    rec.batch, rec.like = batch.id, batch.like   -- «Журнал» показывает их одной строкой
  end
  if not AddRecord(rec) then
    return false
  end
  ns.MarkPlan(player.key, rec, stamp)
  if ns.LocalPlan then ns.LocalPlan(player.key, rec, batch ~= nil) end
  if not batch then ns.FarmTouched(player.key, rec) end
  if quiet then
    return true
  end
  if farm then
    Print(string.format(L.plan_on, PlanWhat(rec), player.name))
  elseif scope == "place" then
    Print(string.format(L.plan_place, ns.Shown(item, "place") or place, player.name) .. " " .. (who and L.plan_back or L.plan_back_own))
  else
    Print(string.format(L.plan_row, PlanWhat(rec), player.name) .. " " .. (who and L.plan_back or L.plan_back_own))
  end
  return true
end

-- Число попыток, поправленное игроком (вкладка «Попытки», правый щелчок): запись для программы — она поставит его в
-- «Попыток» таблицы — и отметка db.attemptEdits, по которой аддон показывает новое число уже сейчас.
-- m — строка счётчика из списка программы (MountSheetSyncSheet.mounts).
local function SetAttempts(m, n, batch)
  n = tonumber(n)
  local player = GetPlayer()
  if type(m) ~= "table" or not n or n < 0 or n > 100000 or not player.name or not Clean(m.boss) or not ns.AttemptKey then
    return false
  end
  n = math.floor(n)
  if ns.standalone then return ns.LocalEdit(m, n, batch) end   -- batch: список соберёт зовущий, один раз на все правки
  local stamp = time()
  local rec = BaseRecord(player, stamp)
  rec.id = ns.Journal.NewId("A", player.key, stamp)
  rec.kind = "attempts"
  rec.list = m.kind
  rec.boss = Clean(m.boss)
  rec.mount = Clean(m.mount)
  rec.mountID = tonumber(m.id)
  rec.n = n
  if not AddRecord(rec) then
    return false
  end
  db.attemptEdits = type(db.attemptEdits) == "table" and db.attemptEdits or {}
  db.attemptEdits[ns.AttemptKey(m)] = { n = n, time = stamp, id = rec.id }   -- id: таблица учла правку, когда он в seen (3.0.15)
  if ns.CountSet then
    ns.CountSet(m, n)
  end
  Print(string.format(L.attempts_set, ns.Shown(m, "mount") or "?", n))
  return true
end

function ns.SetAttempts(m, n, batch)
  local ok, done = pcall(SetAttempts, m, n, batch)
  return ok and done or false
end

function ns.AddPlan(item, scope, farm, who, quiet)
  local ok, added = pcall(AddPlan, item, scope, farm, who, quiet)
  return ok and added or false
end

--- Много отметок «Фармлю» за раз (FarmCopy.lua): rows = { { item, farm }, … }, like — с кого они взяты (nil — отмена).
-- Возвращает те, что записаны.
function ns.AddPlans(rows, who, like)
  local batch, added = { like = Clean(like) }, {}
  for _, row in ipairs(rows) do
    local ok, done = pcall(AddPlan, row.item, "row", row.farm, who, true, batch)
    if ok and done then
      added[#added + 1] = row
    end
  end
  if #added > 0 then
    if ns.standalone then ns.BuildStandalone() end
    Changed()
  end
  return added
end

-- Запись «сброс недели»: программа синхронизации поставит «Нет» всем персонажам
-- и заново отметит убийства этой недели из журнала.
function ns.ResetWeek()
  local player = GetPlayer()
  if not player.name then
    return nil
  end
  local stamp = time()
  local rec = BaseRecord(player, stamp)
  rec.id = string.format("R-%s-%d", player.key, stamp)
  rec.kind = "reset"
  rec.boss = L.reset_week   -- у записи всегда есть «boss»; таблице оно не важно
  rec.weekEnd = WeekEnd()
  if AddRecord(rec) then
    return rec
  end
  return nil
end

function ns.RequestScan()
  manualScanPending = true
  Print(L.scan_start)
  RequestLockouts()
end

function ns.SyncNow()
  Print(L.sync_reload)
  ReloadUI()
end

function ns.ClearLog()
  Print(string.format(L.log_cleared, ns.Journal.Clear()))
  Changed()
end

function ns.SetQuiet(quiet)
  db.quiet = quiet and true or nil
  Changed()
end

function ns.GetDB()
  return db
end

function ns.CountThisWeek()
  local weekEnd = WeekEnd()
  local count = 0
  if weekEnd and db then
    for _, rec in ipairs(db.kills) do
      if rec.weekEnd == weekEnd and rec.kind ~= "reset" and rec.kind ~= "mount" and not rec.coin and not rec.again and not rec.hand then
        count = count + 1
      end
    end
  end
  return count
end

---------------------------------------------------------------------------
-- Чат-команды
---------------------------------------------------------------------------
local function ListRecent(limit)
  local total = #db.kills
  if total == 0 then
    Print(L.log_empty)
    return
  end
  limit = math.max(1, math.min(limit or 10, 50))
  Print(string.format(L.log_recent, math.min(limit, total), total))
  for i = total, math.max(1, total - limit + 1), -1 do
    local rec = db.kills[i]
    DEFAULT_CHAT_FRAME:AddMessage(string.format("   %s  %s — %s",
      ns.ShortDate(rec.time or 0, true), rec.char or "?", Describe(rec)))
  end
end

local function ShowHelp()
  local player = GetPlayer()
  Print(string.format(L.help_version, VERSION, player.name or "?", player.realm or "?", #db.kills, ns.CountThisWeek()))
  local lines = {
    CMD .. "/mss|r — " .. L.help_open,
    CMD .. "/mss sync|r — " .. L.help_sync,
    CMD .. "/mss left|r — " .. L.help_left,
    CMD .. "/mss drop|r — " .. L.help_drop,
    CMD .. "/mss rarity|r — " .. L.help_rarity,
    CMD .. "/mss check|r — " .. L.help_check,
    CMD .. "/mss test|r — " .. L.help_test,
    CMD .. "/mss list|r — " .. L.help_list,
    CMD .. "/mss add " .. L.help_add_arg .. "|r — " .. L.help_add,
    CMD .. "/mss scan|r — " .. L.help_scan,
    CMD .. "/mss reset|r — " .. L.help_reset,
    CMD .. "/mss chars|r — " .. L.help_chars,
    CMD .. "/mss forget " .. L.help_forget_arg .. "|r — " .. L.help_forget,
    CMD .. "/mss quiet|r — " .. (db.quiet and L.help_quiet_off or L.help_quiet_on),
    CMD .. "/mss minimap|r — " .. L.help_minimap,
    CMD .. "/mss settings|r — " .. L.help_settings,
    CMD .. "/mss clear|r — " .. L.help_clear,
  }
  for _, line in ipairs(lines) do
    DEFAULT_CHAT_FRAME:AddMessage("   " .. line)
  end
end

SLASH_MOUNTSHEETSYNC1 = "/mss"
SLASH_MOUNTSHEETSYNC2 = "/mountsheet"
SlashCmdList["MOUNTSHEETSYNC"] = function(msg)
  if not db then
    return
  end
  local cmd, rest = (msg or ""):match("^ *([^ ]*) *(.-) *$")
  local typed = (cmd or ""):lower()
  cmd = ns.Norm(cmd) ~= "" and ns.Norm(cmd) or cmd or ""   -- и «Настройки» с большой буквы: lower() кириллицу не трогает
  if (cmd == "clear" or cmd == "reset" or cmd == "sync" or cmd == "reload") and (rest ~= "" or typed ~= cmd) then
    cmd = "help"   -- «/mss clear?» спрашивает, а не просит стереть журнал
  end
  if cmd == "mode" then
    if rest == "local" or rest == "auto" or rest == "program" then
      db.mode = rest
      ReloadUI()
    else
      Print(ns.ModeText() .. " /mss mode auto|local|program")
    end
    return
  end
  if cmd == "" then
    if ns.ToggleWindow then
      ns.ToggleWindow()
    else
      ShowHelp()
    end
  elseif cmd == "help" or cmd == "?" then
    ShowHelp()
  elseif cmd == "drop" then
    -- проверка оповещения о выпавшем маунте: выдуманное выпадение, ничего не записывается
    if ns.TestDrop then
      SafeCall(ns.TestDrop)
    end
  elseif cmd == "rarity" then
    -- попытки из Rarity, где у него больше (Import.lua): без «ok» — только показать
    if ns.RarityImport then
      SafeCall(ns.RarityImport, rest:lower() == "ok")
    end
  elseif cmd == "check" then
    -- самопроверка в игре (Check.lua): окно с выделенным текстом — прислать автору
    if ns.ShowCheck then
      SafeCall(ns.ShowCheck)
    end
  elseif cmd == "perf" then
    -- замер открытия окна по частям (Check.lua): включается и выключается, переживает перезапуск игры
    ns.TogglePerf()
  elseif cmd == "test" then
    -- то же и нажатия: поиск групп, все вкладки, инструкция (SelfTest.lua)
    if ns.SelfTest then
      SafeCall(ns.SelfTest)
    end
  elseif cmd == "tip" then
    -- проверка подсказки о боссе: пишет в чат, что видит аддон при наведении (до /reload)
    ns.tipDebug = not ns.tipDebug
    Print("tooltip check " .. (ns.tipDebug and "on — hover a boss" or "off"))
  elseif cmd == "route" then
    -- разбор «На карте не нашлось»: какие входы отдаёт игра и какой подземелье у строк списка
    if ns.RouteDebug then
      ns.RouteDebug(rest)
    end
  elseif cmd == "sync" or cmd == "reload" then
    ns.SyncNow()
  elseif cmd == "left" or cmd == "осталось" then
    if ns.PrintRemaining then
      ns.PrintRemaining()
    end
  elseif cmd == "list" then
    ListRecent(tonumber(rest) or 10)
  elseif cmd == "add" then
    ns.AddManual(rest)
  elseif cmd == "scan" then
    ns.RequestScan()
  elseif cmd == "reset" then
    if ns.ConfirmResetWeek then
      ns.ConfirmResetWeek()
    end
  elseif cmd == "chars" or cmd == "персонажи" then
    if ns.UI and ns.UI.ShowRoster then ns.UI.ShowRoster() end
    if ns.PrintCharacters then
      ns.PrintCharacters()
    end
  elseif cmd == "forget" then
    if ns.ForgetCommand then
      ns.ForgetCommand(rest)
    end
  elseif cmd == "quiet" then
    ns.SetQuiet(not db.quiet)
    ns.SettingsChanged()
    Print(db.quiet and L.quiet_on or L.quiet_off)
  elseif cmd == "clear" then
    ns.ClearLog()
  elseif cmd == "minimap" then
    local shown = ns.ToggleMinimapButton and ns.ToggleMinimapButton(({ on = "on", off = "off" })[rest:lower()])
    if shown ~= nil then
      ns.SettingsChanged()
      Print(shown and L.minimap_shown or L.minimap_hidden)
    end
  elseif cmd == "settings" or cmd == "options" or cmd == "config" or cmd == "настройки" then
    if ns.ToggleSettings then
      ns.ToggleSettings()
    end
  elseif cmd == "lang" or cmd == "language" or cmd == "язык" then
    local code = ns.ParseLanguage(rest)
    if not code or not ns.SetLanguage(code) then
      local names = {}
      for _, c in ipairs(ns.LANGUAGES) do
        names[#names + 1] = c:sub(1, 2):lower() .. " (" .. ns.LANGUAGE_NAMES[c] .. ")"
      end
      Print(string.format(L.settings_unknown_language, rest or "", "auto, " .. table.concat(names, ", ")))
    else
      Print(string.format(L.settings_language_set, ns.LANGUAGE_NAMES[ns.CurrentLanguage()]))
    end
  else
    ShowHelp()
  end
end

---------------------------------------------------------------------------
-- События
---------------------------------------------------------------------------
local function Init()
  if type(MountSheetSyncDB) ~= "table" then
    MountSheetSyncDB = { newcomer = true }   -- первая установка: окно один раз покажет, с чего начать (UI.Welcome)
  end
  db = MountSheetSyncDB
  db.addonVersion = VERSION   -- программа читает: не нужна ли ей версия аддона новее
  ns.Journal.Attach(db)       -- журнал убийств (Journal.lua): заводится и чистится
  ns.ApplyLanguage()
end

local frame = CreateFrame("Frame")
frame:RegisterEvent("ADDON_LOADED")
frame:SetScript("OnEvent", function(self, event, ...)
  if event ~= "ADDON_LOADED" and ns.Seen then
    ns.Seen(event, ...)   -- для /mss check: какие события приходили за сеанс (Check.lua)
  end
  if event == "ADDON_LOADED" then
    if ... ~= ADDON_NAME then
      return
    end
    self:UnregisterEvent("ADDON_LOADED")
    if SafeCall(Init) then
      ns.Listen(self, "PLAYER_LOGIN", "ENCOUNTER_END", "BOSS_KILL", "UPDATE_INSTANCE_INFO", "INSTANCE_LOCK_START", "INSTANCE_LOCK_WARNING",
        "INSTANCE_LOCK_STOP", "NEW_MOUNT_ADDED", "LOOT_READY", "CURRENCY_DISPLAY_UPDATE", "PLAYER_TARGET_CHANGED", "UPDATE_MOUSEOVER_UNIT",
        "NAME_PLATE_UNIT_ADDED", "BAG_UPDATE_DELAYED", "PLAYER_LEVEL_UP", "PLAYER_LOGOUT")
      if RespondInstanceLock and hooksecurefunc then
        pcall(hooksecurefunc, "RespondInstanceLock", function(yes) SafeCall(OnLockAnswer, yes) end)
      end
    end
  elseif event == "PLAYER_LOGOUT" then
    SafeCall(ns.AskAgain, true)
  elseif event == "PLAYER_LOGIN" then
    if ns.SetupMinimapButton then
      SafeCall(ns.SetupMinimapButton)
    end
    if ns.OnLoginCollection then
      SafeCall(ns.OnLoginCollection)
      SafeCall(ns.StartMode or function() end)
    end
    SafeCall(ns.StartPerf)
    SafeCall(ns.PrepareWindow)
    if ns.RememberAccess then
      SafeCall(ns.RememberAccess)   -- доступ к входу, общий на аккаунт: запомнить у этого персонажа (Access.lua)
    end
    ns.ListsAhead()
    C_Timer.After(3, RequestLockouts)
    C_Timer.After(3, function() SafeCall(ns.HolidayAsk) end)
    C_Timer.After(4, function() if not bagMounts then SafeCall(OnBagsChanged) end end)   -- что лежит в сумках, должно быть известно до первой добычи
    C_Timer.After(6, function() ns.ListsAhead() end)       -- если за это время игра назвала сброс или пришли сохранения
    C_Timer.After(8, function() SafeCall(LoginNote) end)   -- после сохранений: список уже учитывает их
    C_Timer.After(9, function() SafeCall(ns.TidyDrops) end)
    C_Timer.After(10, function() SafeCall(ns.RarityHint or function() end) end)   -- один раз: можно взять попытки из Rarity
    C_Timer.After(12, function() SafeCall(ns.HolidayNote or function() end) end)   -- идёт праздник с маунтом (Holidays.lua)
  elseif event == "ENCOUNTER_END" then
    local encounterID, encounterName, difficultyID, groupSize, success = ...
    if not issecretvalue(success) and (success == 1 or success == true) then
      SafeCall(OnBossKilled, encounterID, encounterName, difficultyID, groupSize)
    end
  elseif event == "BOSS_KILL" then
    local encounterID, encounterName = ...
    SafeCall(OnBossKilled, encounterID, encounterName)
  elseif event == "UPDATE_INSTANCE_INFO" then
    if ns.standalone and WeekEnd() and MountSheetSyncSheet.generated ~= WeekEnd() - 604800 then
      ns.RememberCharacter()
      ns.BuildStandalone()
    end
    QueueScan()
  elseif event == "INSTANCE_LOCK_START" or event == "INSTANCE_LOCK_WARNING" then
    SafeCall(OnLockPrompt, event == "INSTANCE_LOCK_START")
  elseif event == "INSTANCE_LOCK_STOP" then   -- ответ дан: согласие видно в сохранениях сразу, отказ - после выхода
    if type(db.lock) == "table" and time() >= (tonumber(db.lock.ends) or math.huge) - 1 then
      OnLockAnswer(true)   -- время вышло, не отвечал: игра сохраняет сама
    end
    C_Timer.After(2, RequestLockouts)
    C_Timer.After(15, RequestLockouts)
  elseif event == "PLAYER_LEVEL_UP" then
    SafeCall(ns.OnLevelUp, (...))   -- рейды, до которых персонаж дорос (Basics.lua)
  elseif event == "CURRENCY_DISPLAY_UPDATE" then
    SafeCall(OnCurrency, ...)
  elseif event == "LOOT_READY" then
    SafeCall(OnLootReady)
  elseif event == "PLAYER_TARGET_CHANGED" then
    SafeCall(RememberRare, "target")
  elseif event == "UPDATE_MOUSEOVER_UNIT" then
    SafeCall(RememberRare, "mouseover")
  elseif event == "NAME_PLATE_UNIT_ADDED" then
    SafeCall(RememberRare, (...))
  elseif event == "NEW_MOUNT_ADDED" then
    SafeCall(OnMountAdded, ...)
  elseif event == "BAG_UPDATE_DELAYED" then
    SafeCall(OnBagsChanged)
  end
end)
