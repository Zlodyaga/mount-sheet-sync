--[[
Mount Sheet Sync — персонажи и коллекция маунтов
====================================================
По этим данным программа Mount Sheet Sync строит новую Google-таблицу
(«Создать таблицу»): листы «Рейды <Имя>» / «Подземелья <Имя>» на каждого
персонажа и «Собрано?» = «Да» для маунтов, которые уже есть.

Списка всех персонажей аккаунта игра не даёт, поэтому аддон запоминает
каждого, кто вошёл в игру с ним хотя бы раз. Коллекция маунтов общая
на аккаунт — её хватает прочитать одним персонажем.

В SavedVariables (MountSheetSyncDB):
  chars["Имя-Сервер"] = { name, realm, class, classFile, level, guid, seen,
                          stats = { [statisticID] = убийств, … }, statsAt }   -- 2.9: статистика убийств
  collection = { updated, locale, journal, collected,
                 names  = { имена собранных маунтов },
                 ids    = { их mountID },
                 mounts = { { id, name, type, got, faction }, … } }   -- весь журнал маунтов
    type — sourceType из журнала (1 — добыча), faction — только у маунтов одной фракции: 0 — Орда, 1 — Альянс.
    Текст источника (from) с 2.9.1 не пишем: программе он не нужен, а это была половина файла сохранений.
    По mountID программа узнаёт маунты таблицы, даже если имя в таблице другое.

Статистика убийств (2.9): игра сама считает, сколько раз персонаж убил каждого босса (Достижения →
Статистика). Аддон при входе читает счётчики боссов из Statistics.lua (ns.STATISTIC_IDS) — по ним программа
при «Сверить с коллекцией» поднимает «Попыток» до суммы всех персонажей, если в таблице меньше: попытки,
сделанные до установки аддона, тоже засчитываются.

Команды: /mss chars — список, /mss forget <имя> — убрать персонажа.
]]

local _, ns = ...

local issecretvalue = issecretvalue or function() return false end

local MAX_CHARS = 200          -- больше персонажей не храним (самые давние уходят)

local function Text(value)
  if issecretvalue(value) or value == nil then
    return nil
  end
  local s = tostring(value):gsub("^%s+", ""):gsub("%s+$", "")
  if s == "" then
    return nil
  end
  return s
end

local function Num(value)
  if issecretvalue(value) or value == nil then
    return nil
  end
  return tonumber(value)
end

local function DB()
  local db = ns.GetDB and ns.GetDB()
  if type(db) ~= "table" then
    return nil
  end
  return db
end

---------------------------------------------------------------------------
-- Персонажи
---------------------------------------------------------------------------
local function CharKey(name, realm)
  return name .. "-" .. realm
end

local function Prune(chars)
  local list = {}
  for key, c in pairs(chars) do
    list[#list + 1] = { key = key, seen = type(c) == "table" and tonumber(c.seen) or 0 }
  end
  if #list <= MAX_CHARS then
    return
  end
  table.sort(list, function(a, b) return a.seen < b.seen end)
  for i = 1, #list - MAX_CHARS do
    chars[list[i].key] = nil
  end
end

--- Запомнить текущего персонажа. Возвращает ключ «Имя-Сервер» или nil.
-- Персонажа переименовали: номер (GUID) тот же, имя новое. Запись и выбор «в списке / нет» переезжают на новое имя,
-- иначе в списке остаётся ещё один, которого в игре уже нет.
local function Renamed(db, key)
  local guid = Text(UnitGUID and UnitGUID("player"))
  for old, c in pairs(db.chars) do
    if guid and type(c) == "table" and c.guid == guid then
      db.chars[key], db.chars[old] = c, nil
      local skipped = type(db.standalone) == "table" and db.standalone.skipped
      if type(skipped) == "table" then
        skipped[key], skipped[old] = skipped[old], nil
      end
      return true
    end
  end
  return false
end

--- Запись db.chars по ключу персонажа в списках (GUID, у старых записей «Имя-Сервер»); nil — здесь его нет.
function ns.CharInfo(key)
  local db = DB()
  for name, c in pairs(db and type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" and (c.guid == key or name == key) then
      return c
    end
  end
end

-- Всё, от чего у персонажа зависят списки «Осталось»: изменилось — собрать их заново.
local function Who(c)
  return table.concat({ tostring(c.name), tostring(c.classFile), tostring(c.faction), tostring(c.guid), tostring(c.level), tostring(c.covenant) }, "|")
end

function ns.RememberCharacter()
  local db = DB()
  if not db then
    return nil
  end
  local name = Text(UnitName and UnitName("player"))
  local realm = Text(GetRealmName and GetRealmName())
  if not name or not realm or name == UNKNOWNOBJECT then
    return nil
  end
  if type(db.chars) ~= "table" then
    db.chars = {}
  end
  local key = CharKey(name, realm)
  local new = not db.chars[key] and not Renamed(db, key)
  local others = next(db.chars) ~= nil
  if new and ns.OnNewCharacter then ns.OnNewCharacter(key) end
  local c = type(db.chars[key]) == "table" and db.chars[key] or {}
  if new then c.since = time() end              -- первый вход: он новее, чем последний список программы (Standalone.lua)
  if c.askFarm and not c.since then c.since = tonumber(c.seen) end   -- впервые вошёл с 3.2.3
  if new and others then c.askFarm = true end   -- «Осталось» спросит, как кто его фармить (FarmCopy.lua)
  local before = Who(c)
  c.name = name
  c.realm = realm
  if UnitClass then
    local className, classFile = UnitClass("player")
    c.class = Text(className) or c.class
    c.classFile = Text(classFile) or c.classFile
  end
  if UnitFactionGroup then
    c.faction = Text(UnitFactionGroup("player")) or c.faction   -- "Horde" / "Alliance": строки чужой фракции в «Осталось» не нужны
  end
  if UnitLevel then
    local level = Num(UnitLevel("player"))
    c.level = level and level > 0 and level or c.level   -- 0 - игра ещё не знает
  end
  if UnitGUID then
    c.guid = Text(UnitGUID("player")) or c.guid
  end
  c.covenant = ns.Covenant() or c.covenant   -- у раров Кортии маунт падает только своему ковенанту (Shadowlands.lua)
  c.seen = time()
  if before ~= Who(c) then
    ns.ListTouched()
    ns.rev = (ns.rev or 0) + 1
  end
  db.chars[key] = c
  Prune(db.chars)
  return key
end

--- Персонажи по алфавиту: { { key, name, realm, class, level, seen }, … }
function ns.ListCharacters()
  local db = DB()
  local list = {}
  if not db or type(db.chars) ~= "table" then
    return list
  end
  for key, c in pairs(db.chars) do
    if type(c) == "table" and c.name then
      list[#list + 1] = { key = key, name = c.name, realm = c.realm, class = c.class, level = c.level, seen = c.seen }
    end
  end
  table.sort(list, function(a, b)
    if a.name ~= b.name then
      return a.name < b.name
    end
    return (a.realm or "") < (b.realm or "")
  end)
  return list
end

local function Lower(s)
  if ns.LowerText then
    return ns.LowerText(s)
  end
  return s:lower()
end

--- Убрать персонажа из списка: по имени или «Имя-Сервер». Возвращает убранные ключи.
function ns.ForgetCharacter(text)
  local db = DB()
  local want = Text(text)
  local removed = {}
  if not db or not want or type(db.chars) ~= "table" then
    return removed
  end
  want = Lower(want)
  for key, c in pairs(db.chars) do
    local name = type(c) == "table" and c.name or nil
    if Lower(key) == want or (name and Lower(name) == want) then
      removed[#removed + 1] = key
    end
  end
  table.sort(removed)
  for _, key in ipairs(removed) do
    db.chars[key] = nil
    if type(db.standalone) == "table" and type(db.standalone.skipped) == "table" then
      db.standalone.skipped[key] = nil   -- зайдёт снова - вернётся, как и обещано в чате
    end
  end
  if #removed > 0 then
    ns.ListTouched()
    if ns.BuildStandalone then
      ns.BuildStandalone()
    end
    ns.Changed()   -- открытое окно показывало бы убранного до смены вкладки
    ns.UI.RosterChanged()
  end
  return removed
end

---------------------------------------------------------------------------
-- Коллекция маунтов
---------------------------------------------------------------------------
local PORTION = 200   -- маунтов за кадр при входе
local learned = 0     -- сколько маунтов выучено за сеанс: пока журнал читают частями, мог прибавиться новый

--- Прочитать журнал маунтов целиком. Возвращает число собранных или nil, если журнала нет.
--- pause (при входе) — отдать кадр игре: маунтов больше полутора тысяч, целиком это рывок. last — больше повторять не будут: взять, что есть.
function ns.ScanCollection(pause, last)
  local db = DB()
  local journal = C_MountJournal
  if not db or not journal or not journal.GetMountIDs or not journal.GetMountInfoByID then
    return nil
  end
  local ok, ids = pcall(journal.GetMountIDs)
  if not ok or type(ids) ~= "table" then
    return nil
  end
  local names, got, mounts = {}, {}, {}
  local seen, had, gaps, kept = {}, {}, false, {}   -- kept: собран раньше, а сейчас игра о нём ничего не сказала
  local locale = GetLocale and GetLocale() or nil
  -- названия прошлого чтения (на том же языке): игра знает, что маунт собран, раньше, чем как он называется
  local called, old = {}, type(db.collection) == "table" and db.collection or {}
  for _, m in ipairs(old.locale == locale and type(old.mounts) == "table" and old.mounts or {}) do
    if type(m) == "table" and m.id then called[m.id] = m.name end
  end
  for _, id in ipairs(type(old.ids) == "table" and old.ids or {}) do
    had[id] = true
  end
  local before = learned
  for i, id in ipairs(ids) do
    if pause and i % PORTION == 0 then
      pause()
      if learned ~= before then   -- маунт выпал, пока читали: заново и сразу
        return ns.ScanCollection(nil, last)
      end
    end
    id = Num(id)
    if id and not seen[id] then
      seen[id] = true
      local title, _, _, _, _, sourceType, _, isFactionSpecific, faction, _, isCollected = journal.GetMountInfoByID(id)
      local collected = not issecretvalue(isCollected) and isCollected == true
      local name = Text(title) or collected and called[id] or nil
      if collected then
        got[#got + 1] = id
        names[#names + 1] = name   -- без названия - только номер
      end
      if name then
        local side
        if not issecretvalue(isFactionSpecific) and isFactionSpecific == true then
          side = Num(faction)   -- 0 — Орда, 1 — Альянс
        end
        mounts[#mounts + 1] = { id = id, name = name, type = Num(sourceType), got = collected or nil, faction = side }
      end
      if had[id] and not collected and (not name or issecretvalue(isCollected) or isCollected == nil) then
        gaps, kept[id] = true, true   -- собранный раньше маунт, а игра о нём пока молчит; «не собран» без названия - тоже молчание
      end
      gaps = gaps or collected and not name and not issecretvalue(title)   -- собран, а как называется, ещё не сказала
    end
  end
  for id in pairs(had) do
    if not seen[id] then
      gaps, kept[id] = true, true   -- список номеров пришёл не весь
    end
  end
  if #mounts == 0 or gaps and not last then
    return nil   -- игра ещё не отдала журнал: прочитанное раньше не стираем (3.3.0)
  end
  if next(kept) then   -- и в последний раз промолчала: эти маунты остаются собранными, как были
    for _, m in ipairs(mounts) do
      if kept[m.id] then m.got, kept[m.id] = true, "row" end
    end
    for _, m in ipairs(old.locale == locale and type(old.mounts) == "table" and old.mounts or {}) do
      if type(m) == "table" and m.id and kept[m.id] == true then
        mounts[#mounts + 1], kept[m.id], m.got = m, "row", true
      end
    end
    for id in pairs(kept) do
      got[#got + 1], names[#names + 1] = id, called[id]
    end
  end
  local before = type(old.ids) == "table" and #old.ids or -1
  db.collection = {
    updated = time(),
    locale = locale,   -- язык названий (программа берёт их для таблицы на этом языке)
    journal = #ids,
    collected = #got,
    names = names,
    ids = got,
    mounts = mounts,
  }
  if before ~= #got then
    ns.rev = (ns.rev or 0) + 1   -- в списках программы собранного больше нет (ns.OwnedMounts)
  end
  if ns.BuildStandalone then ns.BuildStandalone() end
  return #got
end

local function MarkGot(list, mountID)
  if type(list) ~= "table" then
    return
  end
  for _, d in ipairs(list) do
    if type(d) == "table" and d.id == mountID then
      d.got = true
    end
  end
end

--- Новый маунт (NEW_MOUNT_ADDED): дописать в коллекцию без полного чтения журнала.
function ns.CollectionAdd(mountID, name)
  learned = learned + 1
  local db = DB()
  mountID = Num(mountID)
  name = Text(name)
  local c = db and db.collection
  if not mountID or not name or type(c) ~= "table" or type(c.ids) ~= "table" or type(c.names) ~= "table" then
    return false
  end
  for _, id in ipairs(c.ids) do
    if id == mountID then
      return false
    end
  end
  c.ids[#c.ids + 1] = mountID
  c.names[#c.names + 1] = name
  c.collected = #c.ids
  MarkGot(c.mounts, mountID)
  c.updated = time()
  ns.rev = (ns.rev or 0) + 1   -- его строк в списках больше нет (ns.OwnedMounts)
  if ns.BuildStandalone then ns.BuildStandalone() end
  return true
end

---------------------------------------------------------------------------
-- Статистика убийств
---------------------------------------------------------------------------
local function StatValue(id)
  if not GetStatistic then
    return nil
  end
  local ok, value = pcall(GetStatistic, id)
  if not ok or issecretvalue(value) or value == nil then
    return nil
  end
  -- «--» — ни одного убийства; большие числа игра может писать с разделителем («1 234»)
  local digits = tostring(value):gsub("%D", "")
  return tonumber(digits)
end

--- Прочитать счётчики убийств текущего персонажа. Возвращает число ненулевых или nil.
function ns.ScanStatistics(key)
  local db = DB()
  local ids = ns.STATISTIC_IDS
  if not db or type(ids) ~= "table" or not key or type(db.chars) ~= "table" or type(db.chars[key]) ~= "table" then
    return nil
  end
  local stats, count = {}, 0
  local c = db.chars[key]
  local before = type(c.stats) == "table" and c.stats or {}
  ns.BeenFromKills(c, StatValue)
  for _, id in ipairs(ids) do
    local n = StatValue(id)
    if n and n > 0 then
      count = count + 1
    end
    -- счётчик игры не убывает: меньше прежнего или пусто — ещё не загрузился (бывает и часть), прежнее число остаётся
    n = math.max(n or 0, tonumber(before[id]) or 0)
    stats[id] = n > 0 and n or nil
  end
  if count == 0 and next(before) ~= nil then
    return 0
  end
  c.stats = stats
  c.statsAt = time()
  return count
end

---------------------------------------------------------------------------
-- Чат: /mss chars, /mss forget
---------------------------------------------------------------------------
function ns.PrintCharacters()
  local list = ns.ListCharacters()
  local db = DB()
  local col = db and db.collection
  local Print = ns.Print or print
  if #list == 0 then
    Print(ns.L.chars_none)
    return
  end
  Print(string.format(ns.L.chars_title, #list))
  for _, c in ipairs(list) do
    local extra = {}
    if c.class then
      extra[#extra + 1] = c.class
    end
    if c.level then
      extra[#extra + 1] = tostring(c.level)
    end
    DEFAULT_CHAT_FRAME:AddMessage(string.format("   %s |cff8c8c8c(%s%s)|r", c.name, c.realm or "?",
      #extra > 0 and (", " .. table.concat(extra, " ")) or ""))
  end
  if type(col) == "table" and col.collected then
    DEFAULT_CHAT_FRAME:AddMessage("   |cff8c8c8c" .. string.format(ns.L.chars_collected, col.collected, col.journal or col.collected) .. "|r")
  end
  DEFAULT_CHAT_FRAME:AddMessage("   |cff8c8c8c" .. ns.L.chars_forget_hint .. "|r")
end

function ns.ForgetCommand(text)
  local Print = ns.Print or print
  if not Text(text) then
    ns.UI.ShowRoster()   -- без имени: снять галочку в списке
    return
  end
  if not ns.standalone then
    -- Список — из программы: удалённый из памяти аддона персонаж так и остался бы в нём.
    local hidden = {}
    for _, c in ipairs(ns.RosterList()) do
      if Lower(c.key) == Lower(Text(text)) or Lower(c.name) == Lower(Text(text)) then
        ns.SetListed(c.key, false)
        hidden[#hidden + 1] = c.name
      end
    end
    if #hidden > 0 then
      Print(string.format(ns.L.roster_removed, table.concat(hidden, ", ")))
      return
    end
  end
  local removed = ns.ForgetCharacter(text)
  if #removed == 0 then
    Print(string.format(ns.L.forget_unknown, Text(text)))
  else
    Print(string.format(ns.L.forget_done, table.concat(removed, ", ")))
  end
end

---------------------------------------------------------------------------
-- Журнал подземелий: боссы и подземелья на языке клиента
---------------------------------------------------------------------------
-- journal = { locale, build, updated,
--             instances  = { { id, name, raid, map }, … },          -- journalInstanceID, mapID
--             encounters = { { id, j, name, i }, … } }              -- dungeonEncounterID, journalEncounterID
-- По dungeonEncounterID (его же дают ENCOUNTER_END и BOSS_KILL) программа пишет в таблицу имена боссов
-- и подземелий на языке игры и узнаёт убийства, как бы босс ни назывался.
local MANY = 200   -- столько мест в одном разделе и боссов в одном месте не бывает: предел на случай, если игра прячет всё подряд

function ns.ScanJournal(force)
  local db = DB()
  if not db or not EJ_GetNumTiers or not EJ_SelectTier or not EJ_GetInstanceByIndex or not EJ_GetEncounterInfoByIndex then
    return 0
  end
  local locale = GetLocale and GetLocale() or nil
  local build = GetBuildInfo and select(2, GetBuildInfo()) or nil
  local old = db.journal
  if not force and type(old) == "table" and old.tierChecked and old.locale == locale and old.build == build and type(old.encounters) == "table"
      and #old.encounters > 0 then
    return #old.encounters
  end
  if EncounterJournal and EncounterJournal.IsShown and EncounterJournal:IsShown() then
    return 0   -- не трогаем журнал, пока игрок в нём что-то смотрит; прочитаем в следующий раз
  end
  local tierBefore = EJ_GetCurrentTier and EJ_GetCurrentTier() or nil
  local instances, encounters, seenInstance, seenEncounter = {}, {}, {}, {}
  local partial = false   -- игра спрятала что-то о месте или боссе: список на этом не кончается, но прочитан не весь
  local ok = pcall(function()
    for tier = 1, EJ_GetNumTiers() do
      EJ_SelectTier(tier)
      for _, raid in ipairs({ true, false }) do
        local index = 1
        while index <= MANY do
          local instanceID, name, _, _, _, _, _, _, _, _, mapID = EJ_GetInstanceByIndex(index, raid)
          local hidden = issecretvalue(instanceID)
          partial = partial or hidden or issecretvalue(name) or issecretvalue(mapID)
          instanceID = Num(instanceID)
          if not instanceID and not hidden then
            break
          end
          if instanceID and not seenInstance[instanceID] then
            seenInstance[instanceID] = true
            instances[#instances + 1] = { id = instanceID, name = Text(name), raid = raid or nil, map = Num(mapID), currentRaid = raid and tier == EJ_GetNumTiers() or nil }
            local e = 1
            while e <= MANY do
              local ename, _, journalEncounterID, _, _, _, dungeonEncounterID = EJ_GetEncounterInfoByIndex(e, instanceID)
              local unread = issecretvalue(ename) or issecretvalue(journalEncounterID) or issecretvalue(dungeonEncounterID)
              partial = partial or unread
              if not unread and not Text(ename) then
                if not Num(journalEncounterID) and not Num(dungeonEncounterID) then
                  break
                end
                unread, partial = true, true   -- босс есть, а названия игра ещё не дала: за ним могут быть другие
              end
              local key = (Num(dungeonEncounterID) or 0) .. ":" .. (Num(journalEncounterID) or 0)
              if not unread and not seenEncounter[key] then
                seenEncounter[key] = true
                encounters[#encounters + 1] = { id = Num(dungeonEncounterID), j = Num(journalEncounterID),
                                                name = Text(ename), i = instanceID }
              end
              e = e + 1
            end
          end
          index = index + 1
        end
      end
    end
  end)
  if tierBefore then
    pcall(EJ_SelectTier, tierBefore)
  end
  if not ok or #encounters == 0 then
    return 0
  end
  if partial and type(old) == "table" and old.locale == locale and type(old.encounters) == "table" then
    -- чего игра сейчас не назвала, берём из прочитанного раньше: боссов - строкой целиком, у мест - и скрытое название или карту
    local fresh = false
    local function join(list, before, key)
      local was = {}
      for _, e in ipairs(before) do
        was[key(e)] = e
      end
      for _, e in ipairs(list) do
        local known = was[key(e)]
        fresh = fresh or known == nil
        if known then
          was[key(e)] = false
          for _, field in ipairs({ "name", "map" }) do
            fresh = fresh or e[field] ~= nil and known[field] == nil
            if e[field] == nil then
              e[field] = known[field]
            end
          end
        end
      end
      for _, e in ipairs(before) do
        if was[key(e)] then
          list[#list + 1] = e
        end
      end
    end
    join(instances, type(old.instances) == "table" and old.instances or {}, function(i) return i.id or 0 end)
    join(encounters, old.encounters, function(e) return e.j or "id" .. (e.id or 0) end)
    if not fresh then
      return 0   -- ничего нового
    end
  end
  -- неполный нужен (без него нет ни мест, ни боссов), но в следующий раз читаем снова (3.3.0)
  db.journal = { tierChecked = not partial or nil, locale = locale, build = build, updated = time(), instances = instances, encounters = encounters }
  return #encounters
end

---------------------------------------------------------------------------
-- Вызывает ядро
---------------------------------------------------------------------------
local ReadMounts
function ReadMounts(tries)
  local job = coroutine.create(ns.ScanCollection)
  local function step()
    local ok, result = coroutine.resume(job, coroutine.yield, tries <= 1)
    if not ok then
      error(result, 0)
    end
    if coroutine.status(job) ~= "dead" then
      C_Timer.After(0, step)
    elseif not result and tries > 1 then   -- журнал ещё пуст
      C_Timer.After(20, function() ReadMounts(tries - 1) end)
    end
  end
  step()
end

local function ScanLater()
  ns.ScanStatistics(ns.RememberCharacter())
  ReadMounts(3)
end

local function ScanJournalLater()
  ns.journalAsked = true   -- /mss check: до этого «путеводитель не прочитан» - ещё не беда
  ns.ScanJournal()
end

function ns.OnLoginCollection()
  ns.RememberCharacter()
  -- журнал маунтов к PLAYER_LOGIN бывает ещё не готов — читаем чуть позже
  C_Timer.After(5, ScanLater)
  C_Timer.After(12, ScanJournalLater)
end
