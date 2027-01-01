--[[
Mount Sheet Sync — попытки, подсказки, выпавшие маунты
==================================================
Счётчик попыток (вкладка «Попытки», строка в чате, подсказка босса), имена из игры, строки раров, «Выпавшие»,
отметки «Фармлю / Не фармлю». Вынесено из Remaining.lua в 3.0.13 без изменений; общее — Match.lua.
]]

local _, ns = ...

local M = ns.Match   -- общее с другими файлами списка (Match.lua)
local Norm, Prepare, MatchPrepared, KIND_FITS, AddKilledParts = M.Norm, M.Prepare, M.MatchPrepared, M.KIND_FITS, M.AddKilledParts
local AddRecordPart, CountPartsLeft, Fits, Gives, Closes, RecordName, KnownIds = M.AddRecordPart, M.CountPartsLeft, M.Fits, M.Gives, M.Closes, M.RecordName, M.KnownIds
local RareDay, RareWait, KILL_KEEP, KillsWhere, WeekState = M.RareDay, M.RareWait, M.KILL_KEEP, M.KillsWhere, M.WeekState
local Fresh, Sooner = M.Fresh, M.Sooner
local L = ns.L

---------------------------------------------------------------------------
-- Счётчик попыток (таблица программы 2.8+: строки «mounts» в списке)
---------------------------------------------------------------------------
-- В строке: те же поля, что у строк «Осталось» (имена босса, d — сложности), n — попыток по таблице на момент
-- списка, p — шанс за попытку. Убийства после списка аддон досчитывает сам — так в чате и в подсказке
-- уже есть попытка, которую программа ещё не отправила.

-- Попытка ли эта запись для строки: ручная отметка (без сложности) — только для мировых боссов, как в программе; again — босса
-- убили без игрока (чужое сохранение, ScanLockouts).
local function IsAttempt(m, rec, recName, known)
  if rec.again or rec.kind == "manual" and m.kind ~= "world" and m.kind ~= "rare" then
    return false
  end
  return Gives(m, rec, recName, known)
end

local function Has(mountID)
  local ok, _, _, _, _, _, _, _, _, _, _, isCollected = pcall(C_MountJournal.GetMountInfoByID, mountID)
  return ok and not (issecretvalue and issecretvalue(isCollected)) and isCollected == true
end

-- Маунт уже собран (игра знает его ID) — счётчик ему больше не нужен. Собран двойник другой фракции — это та же строка (ns.SIDE_TWINS).
local function Collected(m)
  local id = tonumber(m.id)
  if not id or not C_MountJournal or not C_MountJournal.GetMountInfoByID then
    return false
  end
  local twin = ns.SIDE_TWINS[id]
  return Has(id) or twin ~= nil and Has(twin)
end

-- Названия в окне и в чате — на языке, выбранном в аддоне. Совпадает с языком игры — берём у игры по ID;
-- другой — из переводов, которые прислала программа (names в SheetData.lua, программа 2.10+); иначе как в таблице.
local LANG_OF = { enUS = "en", enGB = "en", ruRU = "ru", deDE = "de", frFR = "fr", esES = "es", esMX = "es", ptBR = "pt" }
local fromGame = {}

local function Plain(value)
  if type(value) == "string" and not (issecretvalue and issecretvalue(value)) and value ~= "" then
    return value
  end
  return nil
end

local function GameName(item, field, text)
  local key, id
  if field == "mount" then
    id = tonumber(item.id)
    key = id and C_MountJournal and C_MountJournal.GetMountInfoByID and ("m" .. id)
  elseif field == "boss" then
    id = tonumber(item.je)
    -- «Босс / Сундук», «Мифик ключей > седло»: такую строку целиком игра не знает
    key = id and EJ_GetEncounterInfo and not text:find(" / ", 1, true) and not text:find(" > ", 1, true) and ("b" .. id)
  elseif field == "place" then
    local inst = ns.ItemInstance and ns.ItemInstance(item)
    local name = inst and ns.InstanceName and Plain(ns.InstanceName(inst))
    return name and (name .. (text:match("( %b())$") or ""))   -- пометка «(Midnight)» остаётся
  end
  if not key then
    return nil
  end
  if fromGame[key] == nil then
    local ok, name
    if field == "mount" then
      ok, name = pcall(C_MountJournal.GetMountInfoByID, id)
    else
      ok, name = pcall(EJ_GetEncounterInfo, id)
    end
    fromGame[key] = ok and Plain(name) or false
  end
  return fromGame[key] or nil
end

-- Перевод из names в SheetData.lua (списка ещё нет — из каталога аддона); нет языка — английский (но не вместо русского).
local function Translated(want, key)
  local data = MountSheetSyncSheet or ns.CATALOG
  local names = type(data) == "table" and type(data.names) == "table" and data.names or nil
  local v = names and type(names[want]) == "table" and names[want][key]
  if not v and names and want ~= "ru" then   -- перевода нет у языка или только у этой строки
    v = type(names.en) == "table" and names.en[key]
  end
  return type(v) == "string" and v ~= "" and v or nil
end

--- Название из строки списка (field: boss, mount, place) на языке аддона.
local function ShownRaw(item, field, text)
  local want = LANG_OF[ns.CurrentLanguage and ns.CurrentLanguage() or ""] or "en"
  if GetLocale and want == LANG_OF[GetLocale()] then
    local own = GameName(item, field, text)
    if own then
      return own
    end
  end
  return Translated(want, text) or text
end

-- Пропуск боссов через чужое сохранение (Icy Veins, 07.2025; игроки, не Blizzard): персонаж с продлённым сохранением
-- собирает группу, альт заходит к нему и сразу идёт к нужному боссу. По сообщениям работает в этих рейдах (номера
-- путеводителя); в Душе Дракона — нет. ЦЛК — свой порядок (хранитель на 25 обычном, альт на 25 героическом).
ns.ANCHOR_RAIDS = { [758] = "icc", [759] = true, [786] = true, [1176] = true, [1194] = true }

function ns.AnchorTip(instance)
  local kind = tonumber(instance) and ns.ANCHOR_RAIDS[tonumber(instance)]
  local db = MountSheetSyncDB
  if not kind or (type(db) == "table" and db.tips == false) then
    return nil
  end
  return kind == "icc" and L.anchor_tip_icc or L.anchor_tip
end

-- Совет по фарму из каталога (Tips.lua) на языке аддона; нет на нём — по-английски, потом по-русски.
-- Выключается в настройках (db.tips == false).
function ns.FarmTip(id)
  id = tonumber(id)
  local all = ns.FARM_TIPS
  local db = MountSheetSyncDB
  if not id or type(all) ~= "table" or (type(db) == "table" and db.tips == false) then
    return nil
  end
  id = all.ru and not all.ru[id] and ns.SIDE_TWINS and ns.SIDE_TWINS[id] or id
  local want = LANG_OF[ns.CurrentLanguage and ns.CurrentLanguage() or ""] or "en"
  return (all[want] and all[want][id]) or (all.en and all.en[id]) or (all.ru and all.ru[id]) or nil
end

function ns.Shown(item, field)
  local text = type(item) == "table" and item[field] or nil
  if type(text) ~= "string" or text == "" then
    return text
  end
  local shown = ShownRaw(item, field, text)
  if field == "mount" and ns.SIDE_TWINS[tonumber(item.id) or 0] and type(shown) == "string" then
    shown = shown:gsub("%s*%[[^%]]*%]$", "")   -- «… [Орда]»: у строки с двойником пометка фракции лишняя
  end
  return shown
end

ns.WORLDWIDE = { [265] = "TLPD" }   -- так этого маунта зовут во всём мире

-- Строки встроенного каталога по номеру маунта: в списке программы тот же маунт бывает записан другими словами.
local rowsOf
local function CatalogRows(id)
  if not rowsOf then
    rowsOf = {}
    for _, row in ipairs(ns.CATALOG and ns.CATALOG.items or {}) do
      local key = tonumber(row.id) or 0
      rowsOf[key] = rowsOf[key] or {}
      table.insert(rowsOf[key], row)
    end
  end
  return rowsOf[tonumber(id) or -1] or {}
end

--- Чем находится строка (поиск по названию, вкладка «Группа»): маунт, босс и место - на языке аддона, как в списке,
--- по-английски и так, как их зовёт каталог.
function ns.SearchNames(item)
  local en = ns.CATALOG and ns.CATALOG.names and ns.CATALOG.names.en or {}
  local out = { Norm(ns.WORLDWIDE[tonumber(item.id) or 0]) }
  local function add(row, field)
    local text = row[field]
    if text then
      out[#out + 1] = Norm(ns.Shown(row, field))
      out[#out + 1] = Norm(text)
      out[#out + 1] = Norm(Translated("en", text) or en[text])
    end
  end
  local same = CatalogRows(item.id)
  for _, field in ipairs({ "mount", "boss", "place" }) do
    add(item, field)
    for _, row in ipairs(same) do
      if row ~= item and (field == "mount" or #same == 1) then   -- маунт с двух боссов: чей из них этот, не угадываем
        add(row, field)
      end
    end
  end
  return table.concat(out, "|")
end

--- Есть ли в names каждое слово запроса (Norm), хотя бы частью слова.
function ns.FoundIn(names, query)
  for word in query:gmatch("%S+") do
    if not names:find(word, 1, true) then
      return false
    end
  end
  return true
end

--- Условие достижения на языке аддона. own — текст из игры: он на языке клиента.
function ns.ConditionText(id, own)
  local want = LANG_OF[ns.CurrentLanguage and ns.CurrentLanguage() or ""] or "en"
  if GetLocale and want == LANG_OF[GetLocale()] and Plain(own) then
    return own
  end
  return id and Translated(want, "ach:" .. id) or own
end

local function MountName(m)
  return ns.Shown(m, "mount") or "?"
end

local function AttemptRows()
  local data = MountSheetSyncSheet
  if type(data) ~= "table" or type(data.mounts) ~= "table" then
    return nil
  end
  return data
end

-- Сколько попыток у строки сейчас: из таблицы плюс подходящие убийства после списка.
-- Ключ строки счётчика для правки числа попыток: номер маунта (или название) и босс.
function ns.AttemptKey(m)
  return (tonumber(m.id) and tostring(tonumber(m.id)) or Norm(m.mount)) .. "|" .. Norm(m.boss)
end

-- Какие записи журнала таблица ещё не видела (MSS-03, 3.0.15). Программа 2.10.4+ пишет в SheetData.lua номера записей,
-- которые она уже отправила (seen; собирает после отправки и после чтения списка — в списке они уже есть): не в seen —
-- добавка к числу из таблицы, в каком бы порядке ни шли часы. Без seen (старая программа) — по времени: новее списка.
local function Unseen(data, kills)
  if type(data.seen) == "table" then
    return KillsWhere(kills, "unseen", data.seen)
  end
  return KillsWhere(kills, "after", tonumber(data.generated) or 0)
end

-- Что журнал добавляет строке. Пока программа не запущена, непрочитанных записей бывает две тысячи, а строк - две сотни: записи нужных
-- видов отбираются раз на выборку (KillsWhere), и ответ помнится, пока журнал и списки (ns.rev) те же - его просит каждый щелчок по персонажу.
local added = setmetatable({}, { __mode = "k" })
local function Added(m, list, known)
  local kinds = KIND_FITS[m.kind]
  if not kinds or #list == 0 then
    return 0
  end
  local view = added[list]
  if not view or view.rev ~= ns.rev then
    view = { rev = ns.rev, kinds = {}, rows = {} }
    added[list] = view
  end
  local n = view.rows[m]
  if n then
    return n
  end
  local fits = view.kinds[kinds]
  if not fits then
    fits = {}
    view.kinds[kinds] = fits
    for _, rec in ipairs(list) do
      if kinds[rec.kind] then
        fits[#fits + 1] = rec
      end
    end
  end
  n = 0
  for _, rec in ipairs(fits) do
    if IsAttempt(m, rec, RecordName(rec), known) then
      n = n + math.max(1, math.floor(tonumber(rec.count) or 1))
    end
  end
  view.rows[m] = n
  return n
end

local function CountNow(m, data, kills, known)
  local generated = tonumber(data.generated) or 0
  local n = tonumber(m.n) or 0
  local edited = false
  -- число поправили в игре, а программа списка с ним ещё не прислала: считаем от правки
  local db = MountSheetSyncDB
  local edits = type(db) == "table" and type(db.attemptEdits) == "table" and db.attemptEdits or nil
  local key = edits and ns.AttemptKey(m)
  local edit = key and edits[key]
  if type(edit) == "table" and (not data.standalone or data.importEdits) then
    -- правка ещё не в таблице: с seen (3.0.15) — её запись не в seen, без seen или у правки до 3.0.15 — не старше списка
    local pending
    -- запись правки старше 45 дней журнал уже удалил (Prune): в seen она не появится — снова по времени (ревью Codex)
    if type(data.seen) == "table" and edit.id ~= nil and time() - (tonumber(edit.time) or 0) < (ns.UNSEEN_AGE or 0) then
      pending = not data.seen[edit.id]
    else
      pending = (tonumber(edit.time) or 0) >= generated
    end
    if pending and tonumber(edit.n) then
      n, generated, edited = tonumber(edit.n), tonumber(edit.time), true
    else
      edits[key] = nil   -- список новее правки: в нём уже её число
    end
  end
  local list = Unseen(data, kills)
  if not edited then
    return n + Added(m, list, known)
  end
  -- правка задаёт число на свой момент: после неё - только записи новее правки (и ещё не учтённые таблицей), а в секунду самой правки решает
  -- порядок в журнале
  local kinds, after = KIND_FITS[m.kind] or {}, false
  for _, rec in ipairs(list) do
    local t = tonumber(rec.time) or 0
    after = after or (edit.id ~= nil and rec.id == edit.id)
    if kinds[rec.kind] and (t > generated or (after and t == generated)) and IsAttempt(m, rec, RecordName(rec), known) then
      n = n + math.max(1, math.floor(tonumber(rec.count) or 1))
    end
  end
  return n
end
ns.CountNow = CountNow

-- 1 − (1 − p)^n: «31%», «4,9%» (меньше 10 % — с десятой; десятичный знак — L.decimal языка аддона).
-- Края не округляются в ложные 0 % и 100 % (MSS-01, 3.0.14): при 0 < p < 1 и n > 0 меньше 0,1 % — «<0,1%», больше
-- 99,99 % — «>99,99%»; иначе до десятых, а где десятые дали бы 99 и больше — до сотых; конечные нули убираются.
-- n = 0 или p = 0 — «0%», p = 1 — «100%». Неверные числа (не число, NaN, p вне 0..1, дробное или отрицательное n) — «-».
local CHANCE_EPS = 1e-10   -- погрешность double у порогов 0,1 и 99,99 (в процентных пунктах)

-- 1 − (1 − p)^n без потери точности при крошечном p (1 − p == 1 в double) и огромном n: через ln(1 − p) и 1 − e^x,
-- у малых аргументов — ряды (в Lua 5.1 нет log1p / expm1). Та же формула — SheetLogic.ChanceValue в программе.
local function ChanceValue(n, p)
  local lg = p < 1e-4 and -(p + p * p / 2 + p * p * p / 3) or math.log(1 - p)
  local x = n * lg
  return x > -1e-5 and -(x + x * x / 2 + x * x * x / 6) or 1 - math.exp(x)
end
ns.ChanceValue = ChanceValue   -- 0 < p < 1; рекорды удачи (UI.Views.lua)

function ns.FormatChance(n, p)
  n, p = tonumber(n), tonumber(p)
  if not n or not p or n ~= n or p ~= p or p < 0 or p > 1 or n < 0 or n == math.huge or n ~= math.floor(n) then
    return "-"
  end
  if n == 0 or p == 0 then
    return "0%"
  end
  if p == 1 then
    return "100%"
  end
  local v = n == 1 and p * 100 or ChanceValue(n, p) * 100
  local text
  if v < 0.1 - CHANCE_EPS then
    text = "<0.1"
  elseif v > 99.99 + CHANCE_EPS then
    text = ">99.99"
  else
    -- половины вверх на double (floor(v·10 + 0,5)) — те же операции, что в программе (SheetLogic.ChancePercent),
    -- поэтому текст совпадает; где десятые дали бы 99 — сотые
    local tenths = math.floor(v * 10 + 0.5)
    if tenths >= 990 then
      local h = math.floor(v * 100 + 0.5)
      text = string.format("%d.%02d", math.floor(h / 100), h % 100)
    else
      text = string.format("%d.%d", math.floor(tenths / 10), tenths % 10)
    end
    text = text:gsub("0+$", ""):gsub("%.$", "")
  end
  if L.decimal == "," then
    text = text:gsub("%.", ",")
  end
  return text .. "%"
end

-- Шанс выпадения за одно убийство, 0..1 → «1%», «0,5%» (тот же вид, что у ns.FormatChance); nil — шанса нет.
function ns.FormatDropChance(p)
  p = tonumber(p)
  if not p or p ~= p or p <= 0 then
    return nil
  end
  return ns.FormatChance(1, p)
end

-- Убийство rec (уже в журнале): строки, для которых оно попытка, — { name, n, p } (n — вместе с этой попыткой).
function ns.AttemptsFor(rec)
  local data = AttemptRows()
  if not data or type(rec) ~= "table" then
    return {}
  end
  local known = KnownIds(data)
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local recName = RecordName(rec)
  local out = {}
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    if p and p > 0 and p < 1 and ns.Wanted(m) and IsAttempt(m, rec, recName, known) and not Collected(m) then
      local n = CountNow(m, data, kills, known)
      if type(data.seen) ~= "table" and (tonumber(rec.time) or 0) <= (tonumber(data.generated) or 0) then
        n = n + 1   -- запись старше списка (часы?) — эту попытку таблица ещё не видела
      end
      out[#out + 1] = { name = MountName(m), n = n, p = p, row = m }
    end
  end
  return out
end

--- Сколько разных существ у строки рара с этим маунтом («любой редкий монстр зоны» - десятки).
function ns.RareNpcs(mount)
  for _, m in ipairs(ns.CATALOG and ns.CATALOG.mounts or {}) do
    if m.id == mount and type(m.npcs) == "table" then
      return #m.npcs
    end
  end
  return 0
end

--- Маунт с обычных мобов (группа «Фарм мобов»)?
function ns.IsMobs(mount)
  for _, item in ipairs(ns.CATALOG and ns.CATALOG.items or {}) do
    if item.id == tonumber(mount) and item.group == "mobs" then
      return true
    end
  end
  return false
end

--- Ещё один моб того же фарма: запись одна на 15 минут, в ней rec.count (3.3.0; программа 2.11.0 его читает) - сотня записей за
-- вечер вытеснила бы из журнала убийства боссов. Только запись этого сеанса и только последняя: дальше её могла забрать программа.
function ns.AnotherMob(key, boss, stamp)
  local db = ns.GetDB()
  local rec = ns.mobs
  if not rec or db.kills[#db.kills] ~= rec or rec.charKey ~= key or rec.boss ~= boss or stamp - rec.time >= 900 or rec.weekEnd ~= ns.WeekEnd() then
    return false
  end
  rec.count = (rec.count or 1) + 1
  if ns.LocalShift then ns.LocalShift(rec, 1) end
  ns.Changed()
  return true
end

-- У строки свой список номеров существ (`npcs`): true — этот номер в нём, false — нет, nil — списка нет.
-- false значит «другой НИП с тем же именем»: у трёх завоевателей Зандалари имя одно, а ящер у каждого свой.
function ns.RowHasNpc(m, npc)
  if type(m) ~= "table" or type(m.npcs) ~= "table" or #m.npcs == 0 or not npc or npc <= 0 then
    return nil
  end
  for _, n in ipairs(m.npcs) do
    if tonumber(n) == npc then
      return true
    end
  end
  return false
end

-- Труп с таким именем роняет несобранный маунт со строки «Мировые боссы» (рар без боя и сохранений).
-- npc — номер существа, если он известен: строка с другим списком номеров не подходит, хоть имя и то же.
function ns.RareRow(name, npc)
  local data = AttemptRows()
  if not data or type(name) ~= "string" or name == "" then
    return false
  end
  local want = Prepare(Norm(name))
  for _, m in ipairs(data.mounts) do
    if type(m) == "table" and (m.kind == "world" or m.kind == "rare") and not Collected(m) and ns.RowHasNpc(m, npc) ~= false then
      for _, n in ipairs(type(m.names) == "table" and m.names or {}) do
        if MatchPrepared(want, Prepare(n), false) then
          return true, m.id
        end
      end
    end
  end
  return false
end

-- Строка рара по номеру существа (список программы 2.10.1+, `npcs`): у трёх завоевателей Зандалари одно имя, а «любой
-- редкий монстр зоны» — десятки имён. Отдаёт название строки — его аддон и пишет в журнал, чтобы программа нашла строку.
function ns.RareRowForNpc(npc)
  local data = AttemptRows()
  npc = tonumber(npc)
  if not data or not npc then
    return nil
  end
  for _, m in ipairs(data.mounts) do
    if type(m) == "table" and m.kind == "rare" and type(m.npcs) == "table" and type(m.boss) == "string" and not Collected(m) then
      if ns.RowHasNpc(m, npc) then
        return m.boss, m.id
      end
    end
  end
  return nil
end

--- По чему сравнивать «Шанс за все»: растёт вместе с 1 - (1 - p)^n, но и там, где тот уже неотличим от 100 %. n * p врёт: 31 попытка
-- по 1 % - это 26,8 %, а 3 по 10 % - 27,1 %.
function ns.ChanceRank(m)
  return -m.n * math.log(1 - m.p)
end

-- Персонаж из списка — тот, кто сделал запись (имена записи нормализуются один раз на запись).
local whoCache = setmetatable({}, { __mode = "k" })

local function NowNamed(data, rec)
  local byGuid = data._byGuid
  if not byGuid then
    byGuid = {}
    local db = ns.GetDB()
    for _, c in pairs(db and type(db.chars) == "table" and db.chars or {}) do
      if type(c) == "table" and c.guid and c.name then
        byGuid[c.guid] = c
      end
    end
    data._byGuid = byGuid
  end
  local c = byGuid[rec.charKey or ""]
  return c and (c.name ~= rec.char or c.realm ~= rec.realm) and c or nil
end

local function RecordBy(ch, rec)
  local keys = type(ch.keys) == "table" and ch.keys or {}
  local who = whoCache[rec]
  local data = MountSheetSyncSheet
  if not who or who.data ~= data then
    who = { data = data, names = {} }
    -- Проверяем весь список, даже если тёзка исключил этого маунта. Ключи всех персонажей списка — один раз на список
    -- (data._charKeys): перебор персонажей на каждую запись делал холодную подсказку в 6 раз медленнее (MSS-06).
    if rec.realm and type(data) == "table" and type(data.chars) == "table" then
      local all = data._charKeys
      if not all then
        all = {}
        for _, owner in ipairs(data.chars) do
          if type(owner) == "table" and type(owner.keys) == "table" then
            for _, key in ipairs(owner.keys) do
              all[key] = true
            end
          end
        end
        data._charKeys = all
      end
      local function named(name, realm)
        for _, key in ipairs({ Norm(name .. "-" .. realm), Norm(name .. "-" .. realm:gsub(" ", "")) }) do
          if all[key] then
            who.names[key] = true
          end
        end
      end
      -- персонажа с тех пор переименовали: номер тот же, в списке он уже под новым именем (3.3.0)
      local now = NowNamed(data, rec)
      if now then
        named(now.name, tostring(now.realm))
        if not next(who.names) and all[Norm(now.name)] then
          who.names[Norm(now.name)] = true
        end
      end
      if not next(who.names) then
        named(tostring(rec.char), tostring(rec.realm))
      end
    end
    if not next(who.names) then
      who.names[Norm(rec.char)] = true
    end
    whoCache[rec] = who
  end
  for _, k in ipairs(keys) do
    if who.names[k] then
      return true
    end
  end
  return false
end
KILL_KEEP.by = function(rec, ch) return RecordBy(ch, rec) end   -- записи этого персонажа списка (KillsWhere)
KILL_KEEP.rare = function(rec, ch) return KIND_FITS.rare[rec.kind] and RecordBy(ch, rec) or false end   -- …которые могут подойти рару

-- Строки персонажей по маунту, один раз на список из таблицы: [kind|маунт] = { { ch, item }, … }
-- (у персонажа — первая такая строка). Без него вкладка «Попытки» нормализовала бы имена сотни тысяч раз.
local indexKey = setmetatable({}, { __mode = "k" })   -- строка таблицы > её ключ (строки живут до /reload)
local function MountIndex(data)
  -- список без программы собирается заново на каждую правку, а список программы тот же: его правки из игры — по ns.listRev
  local list = type(data.chars) == "table" and data.chars or {}
  local stamp = data.standalone and "" or ns.listRev .. "|" .. #list
  if data._byMountRev ~= stamp then
    local index = {}
    data._byMountRev = stamp
    for _, e in ipairs(data.standalone and list or #list > 0 and ns.ListedRows(data) or {}) do
      local ch, seen = e.ch or e, {}
      for _, item in ipairs(type(e) == "table" and type(e.items) == "table" and e.items or {}) do
        if type(item) == "table" and not (data.standalone and ns.OtherSide(item, ch.listKey)) then   -- рар фронта другой фракции
          local k = indexKey[item]
          if not k then
            k = tostring(item.kind) .. "|" .. Norm(item.mount)
            indexKey[item] = k
          end
          if not seen[k] then
            seen[k] = true
            index[k] = index[k] or {}
            index[k][#index[k] + 1] = { ch = ch, item = item, key = e.key or ch.listKey }
          end
        end
      end
    end
    data._byMount = index
  end
  return data._byMount
end

-- Записи персонажа за эту неделю: в журнале их пара десятков из сотен, а спрашивает каждая строка «Попыток» у каждого персонажа.
local weekly = setmetatable({}, { __mode = "k" })
local function ThisWeek(kills, ch, weekEnd)
  local all = KillsWhere(kills, "by", ch)
  local week = weekly[all]
  if not week or week.weekEnd ~= weekEnd then
    week = { weekEnd = weekEnd }
    weekly[all] = week
    for _, rec in ipairs(all) do
      if rec.weekEnd == weekEnd then
        week[#week + 1] = rec
      end
    end
  end
  return week
end

-- Рано по уровню (Basics.lua): туда этого персонажа пока не считаем — если он там ещё никогда не убивал.
local function Early(e, kills, known)
  if not ns.TooEarly(e.item, ns.CharLevel(e.key)) then
    return false
  end
  for _, rec in ipairs(KillsWhere(kills, "by", e.ch)) do
    if Fits(e.item, rec, RecordName(rec), known) then
      return false
    end
  end
  return true
end

-- Сколько персонажей из таблицы ещё не убивали этого босса на этой неделе (строка с этим маунтом у них есть), и когда
-- закончится ближайший откат (nil — ждать нечего): тогда число изменится само. Третье — true: строки нет ни у кого (маунт с обычных
-- мобов рейда, босс, которого никто не фармит) или его сейчас не добыть (ns.IsClosed).
local function CharactersLeft(m, data, kills, known, weekEnd)
  local afterReset = WeekState(data, kills, weekEnd)
  local left, till, open = 0, nil, false
  for _, e in ipairs(MountIndex(data)[tostring(m.kind) .. "|" .. Norm(m.mount)] or {}) do
    local shut = ns.IsClosed(e.item, ns.CharLevel(e.key))
    open = open or not shut
    local done = shut or e.item.y and not afterReset
    local cycle = not shut and ns.DungeonCycle(e.item)
    if cycle == "repeat" then
      return 0   -- недели у них нет: столбец показывает «-»
    elseif cycle == "daily" then
      local last
      for _, rec in ipairs(KillsWhere(kills, "by", e.ch)) do
        if rec.weekEnd == weekEnd and weekEnd and Fits(e.item, rec, RecordName(rec), known) then
          last = math.max(last or 0, tonumber(rec.difficultyID) ~= 8 and tonumber(rec.time) or 0)   -- с ключом день не занят
        end
      end
      if last then
        local now = time()
        local wait = RareWait(last, "daily", now, weekEnd)
        done = wait > 0
        till = Sooner(till, done and now + wait or nil)
      end
    elseif e.item.kind == "rare" then
      local now, last = time(), nil
      for _, rec in ipairs(KillsWhere(kills, "rare", e.ch)) do
        if Fits(e.item, rec, RecordName(rec), known) then
          last = math.max(last or 0, tonumber(rec.time) or 0)
        end
      end
      local wait = ns.RareFreeIn(e.item, e.key, last, now, weekEnd)
      if wait > 0 then
        done = true
        till = Sooner(till, wait < math.huge and now + wait or nil)
      end
    elseif not done and weekEnd then
      local killed = e.item.sep and {} or nil
      if killed and e.item.k and not afterReset then
        AddKilledParts(killed, e.item.k)
      end
      for _, rec in ipairs(ThisWeek(kills, e.ch, weekEnd)) do
        if (killed and Fits or Closes)(e.item, rec, RecordName(rec), known) then
          if not killed then
            done = true
            break
          end
          AddRecordPart(killed, rec)
        end
      end
      if killed and CountPartsLeft(killed) == 0 then
        done = true
      end
    end
    if not done and not Early(e, kills, known) then
      left = left + 1
    end
  end
  return left, till, not open
end

-- Подсказка юнита обновляется много раз, пока на НИП наведена мышь: ответ по имени запоминаем, пока не
-- поменялись список из таблицы, журнал убийств, коллекция или неделя (иначе на каждый показ — проход по журналу).
local hintCache, hintStamp = {}, {}
local hintCount = 0

-- Состояние коллекции: сколько собрано и когда её читали (новая проверка — новые ответы игры, хоть число и прежнее).
local function CollectionStamp(db)
  local c = db and type(db.collection) == "table" and db.collection or nil
  return c and (tostring(c.collected) .. ":" .. tostring(c.updated)) or ""
end

local function SameStamp(data, kills, weekEnd, collected)
  local last = kills[#kills]
  return Fresh(hintStamp.at, hintStamp.till) and hintStamp.rev == ns.rev and hintStamp.day == RareDay(data) and hintStamp.data == data and hintStamp.generated == data.generated and hintStamp.kills == #kills
    and hintStamp.last == last and hintStamp.weekEnd == weekEnd and hintStamp.collected == collected and hintStamp.lang == ns.CurrentLanguage()
end

-- Подсказка о боссе по имени из игры (подсказка юнита, Атлас приключений):
-- { { name, n, p, left } … } — несобранные маунты со счётчиком, которые с него падают. npc — номер существа под
-- курсором (если игра его отдала): тогда чужие строки с тем же именем убраны, а уже собранный маунт именно этого
-- существа идёт строкой { name, have = true }.
function ns.BossHint(bossName, npc)
  local data = AttemptRows()
  if not data or type(bossName) ~= "string" or bossName == "" then
    return {}
  end
  local db0 = ns.GetDB()
  local kills0 = db0 and db0.kills or {}
  local weekEnd0 = ns.WeekEnd and ns.WeekEnd()
  local collected = CollectionStamp(db0)
  if not SameStamp(data, kills0, weekEnd0, collected) then
    hintCache, hintCount = {}, 0
    hintStamp = { lang = ns.CurrentLanguage(), data = data, generated = data.generated, kills = #kills0, last = kills0[#kills0], weekEnd = weekEnd0,
                  collected = collected, day = RareDay(data), rev = ns.rev, at = time() }
  end
  npc = tonumber(npc)
  local cacheKey = npc and npc > 0 and (bossName .. "|" .. npc) or bossName
  local cached = hintCache[cacheKey]
  if cached then
    return cached
  end
  local out, till = ns.BossHintNow(bossName, data, npc)
  hintStamp.till = Sooner(hintStamp.till, till)
  if hintCount < 200 then   -- имён за неделю немного; на всякий случай не копим без конца
    hintCache[cacheKey] = out
    hintCount = hintCount + 1
  end
  return out
end

-- Босса строки зовут так?
local function Named(want, m)
  for _, n in ipairs(type(m) == "table" and type(m.names) == "table" and m.names or {}) do
    if MatchPrepared(want, Prepare(n), false) then
      return true
    end
  end
  return false
end

function ns.BossHintNow(bossName, data, npc)
  npc = tonumber(npc)
  local want = Prepare(Norm(bossName))
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local known = KnownIds(data)
  local weekEnd = ns.WeekEnd and ns.WeekEnd()
  local out, till = {}, nil
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    local mine = p and ns.RowHasNpc(m, npc)
    if p and p > 0 and p < 1 and mine ~= false and Collected(m) then
      if mine then
        out[#out + 1] = { name = MountName(m), kind = m.kind, have = true }
      end
    elseif p and p > 0 and p < 1 and mine ~= false and ns.Wanted(m) then
      local named = mine or Named(want, m)
      -- в поиске рейда маунта даёт другой босс (lfr): говорим об этом у обоих
      local finder = m.lfr and (named and "not" or Named(want, (ns.RowByFight(m.lfr))) and "only") or nil
      if named or finder then
        local left, soon = CharactersLeft(m, data, kills, known, weekEnd)
        till = Sooner(till, soon)
        out[#out + 1] = { id = m.id, name = MountName(m), kind = m.kind, n = CountNow(m, data, kills, known), p = p,
          left = finder ~= "only" and left or 0, diff = m.diff, finder = finder }   -- left - кто ещё не убил этого босса на своих сложностях
      end
    end
  end
  -- собранное по таблице (data.had, программа 2.10.2 шлёт и его `npcs`): маунт этого существа уже в коллекции
  for _, m in ipairs(type(data.had) == "table" and data.had or {}) do
    if ns.RowHasNpc(m, npc) then
      out[#out + 1] = { name = MountName(m), kind = m.kind, have = true }
    end
  end
  return out, till
end

-- Вкладка «Попытки»: несобранные маунты со счётчиком { name, n, p, left, diff, kind, boss, id }.
-- keep — номер маунта, который оставить, хоть игра уже и числит его собранным: к NEW_MOUNT_ADDED он уже собран
-- (3.0.11; без этого выпавший маунт не находился в списке — ни строки «выпал с попытки», ни записи во «Выпавших»).
-- Пересчёт — только когда поменялись список, журнал, неделя или коллекция (тот же признак, что у подсказки).
local attemptsStamp, attemptsResult, attemptsAt, attemptsTill

function ns.GetAttemptsList(keep)
  keep = tonumber(keep)
  local twin = keep and ns.SIDE_TWINS[keep]   -- в списке строка другой фракции: изученный маунт — и её
  local data = AttemptRows()
  if not data then
    return {}
  end
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local known = KnownIds(data)
  local weekEnd = ns.WeekEnd and ns.WeekEnd()
  local last = kills[#kills]
  local stamp = table.concat({ tostring(data), tostring(data.generated), #kills, last and tostring(last.id) or "",
    tostring(weekEnd), CollectionStamp(db), RareDay(data), ns.rev, ns.CurrentLanguage(), tostring(keep) }, "|")
  if stamp == attemptsStamp and Fresh(attemptsAt, attemptsTill) then
    return attemptsResult
  end
  local out, till = {}, nil
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    if p and p > 0 and p < 1 and ((keep and (tonumber(m.id) == keep or twin and tonumber(m.id) == twin)) or not Collected(m)) then
      local n = CountNow(m, data, kills, known)
      -- бонусные броски этого маунта в журнале (3.0.7): сколько из попыток — «монетки»
      local coins = 0
      for _, rec in ipairs(KillsWhere(kills, "coin", true)) do
        if IsAttempt(m, rec, RecordName(rec), known) then
          coins = coins + 1
        end
      end
      local left, soon, nobody = CharactersLeft(m, data, kills, known, weekEnd)
      till = Sooner(till, soon)
      out[#out + 1] = { name = MountName(m), n = n, p = p, left = left, nobody = nobody or nil, diff = m.diff, kind = m.kind, boss = ns.Shown(m, "boss"), id = m.id, je = m.je, im = m.im, raw = m, coins = math.min(coins, n) }
    end
  end
  table.sort(out, function(a, b)
    local x, y = ns.ChanceRank(a), ns.ChanceRank(b)
    if x ~= y then
      return x > y
    end
    return a.name < b.name
  end)
  attemptsStamp, attemptsResult, attemptsAt, attemptsTill = stamp, out, time(), till
  return out
end

local function DropGroup(m)   -- раздел «Выпавших»: маунт уже есть, и всё равно, сколько раз туда можно и нужна ли была группа
  local group = ns.GroupOf(m)
  return group == "party" and "raid" or group == "repeat" and m.kind == "dungeon" and "dungeon" or group
end
ns.DropGroup = DropGroup

-- Вкладка «Выпавшие»: маунты списка, которые выпали, пока стоит аддон, { id, name, boss, n, p, time, char, group, sure }, новые сверху;
-- sure — с какой попытки выпал, записано при выпадении (или в Rarity), а не посчитано потом: только такие идут в рекорды удачи;
-- group — группа окна (ns.GroupOf: рейды, подземелья, мировые боссы, рары), по ней вкладка делит список (3.0.8).
-- Источники: db.drops (пишется при выпадении: попытки на тот момент, время, персонаж — переживает очистку журнала) и
-- записи журнала о новых маунтах (kind = "mount") — для выпавших до 3.0.7; у них попытки считаются как во вкладке «Попытки».
function ns.GetDrops()
  local data = AttemptRows()
  local db = ns.GetDB()
  if not data or not db then
    return nil
  end
  local byId = {}
  -- собранное в списке уже отдельно (data.had), и у программы тоже: выпавшее при аддоне остаётся со своими датой, персонажем и попыткой
  for _, m in ipairs(type(data.had) == "table" and data.had or {}) do
    local p, id = type(m) == "table" and tonumber(m.p), type(m) == "table" and tonumber(m.id)
    if id and p and p > 0 and p < 1 then
      byId[id] = m
      if ns.SIDE_TWINS[id] then byId[ns.SIDE_TWINS[id]] = m end
    end
  end
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    if p and p > 0 and p < 1 and tonumber(m.id) then
      local twin = ns.SIDE_TWINS[tonumber(m.id)]
      byId[tonumber(m.id)] = m
      if twin then byId[twin] = byId[twin] or m end   -- другой фракции выпадает двойник, строка у них одна
    end
  end
  local kills = db.kills or {}
  local known = KnownIds(data)
  local out, seen, byRow, rowsOf = {}, {}, {}, {}
  for _, list in ipairs({ data.had or {}, data.mounts }) do
    for _, m in ipairs(list) do
      if type(m) == "table" then
        local key, id = ns.AttemptKey(m), tonumber(m.id)
        if id and not byRow[key] then
          rowsOf[id] = rowsOf[id] or {}
          table.insert(rowsOf[id], m)
        end
        byRow[key] = m
      end
    end
  end
  local function Add(id, n, when, char, row, bought)   -- row: с какой строки выпал, когда у маунта их две; bought: не выпал, а приобретён (Bought.lua)
    local m = row and byRow[row] or byId[id]
    if m and not seen[id] then
      seen[id] = true
      local tries = tonumber(n) or CountNow(m, data, kills, known)
      bought = bought or not tonumber(n) and tries == 0   -- из старого журнала и без единой попытки — подарок или покупка
      out[#out + 1] = { id = id, name = MountName(m), boss = ns.Shown(m, "boss"), p = tonumber(m.p), n = tries, sure = tonumber(n) and not bought or nil,
        time = tonumber(when) or 0, char = char, group = DropGroup(m), row = row, bought = bought or nil }
      out[#out].old = bought and out[#out].time == 0 or nil
    end
  end
  -- У маунта бывает две строки (Малигос и сундук Окулуса): с какой он выпал - кого этот персонаж убил за час до него (last - последняя
  -- запись журнала до выпадения), иначе та, где больше попыток. nil - строка одна.
  local function RowOf(id, when, whose, last)
    local best, most, late = nil, 0, 0
    for _, m in ipairs(rowsOf[id] and #rowsOf[id] > 1 and rowsOf[id] or {}) do
      local key, n = ns.AttemptKey(m), tonumber(m.p) and CountNow(m, data, kills, known) or 0
      local at = 0
      for j = last, n > 0 and math.max(1, last - 49) or last + 1, -1 do
        local k = kills[j]
        if (k.charKey == whose or k.char == whose) and not k.again and Fits(m, k, RecordName(k), known) then
          at = tonumber(k.time) or 0
          break
        end
      end
      at = at > when - 3600 and at or 0
      if n > 0 and (at > late or at == late and (n > most or n == most and best and key < best)) then best, most, late = key, n, at end
    end
    return best
  end
  for id, d in pairs(type(db.bought) == "table" and db.bought or {}) do
    if type(d) == "table" then
      Add(tonumber(id), d.n, d.time, d.char, d.row, true)
    end
  end
  for id, d in pairs(type(db.drops) == "table" and db.drops or {}) do
    id = tonumber(id)
    if type(d) == "table" and byId[id] then
      local row, when, last = d.row, tonumber(d.time) or 0, #kills
      if not row then   -- запомнен до 3.3.0
        while last > 0 and (tonumber(kills[last].time) or 0) > when do last = last - 1 end
        row = RowOf(id, when, d.owner or d.char, last)
      end
      Add(id, d.n, when, d.char, row)
    end
  end
  for i = #kills, 1, -1 do
    local rec = kills[i]
    local id = rec.kind == "mount" and tonumber(rec.mountID) or 0
    if byId[id] and not seen[id] then
      Add(id, nil, rec.time, rec.char, RowOf(id, tonumber(rec.time) or 0, rec.charKey, i - 1))
    end
  end
  -- собранное раньше, чем аддон начал запоминать выпадения (data.had, программа 2.10.2): без даты и персонажа,
  -- попытки — сколько записано в таблице, а где там 0 — с какой попытки выпал по Rarity (если он включён)
  local finds = ns.RarityFinds and ns.RarityFinds() or {}
  local names, top = {}, {}
  local function Kept(m) return CountNow(m, data, {}, known) end   -- число таблицы или правка, которой в ней ещё нет; убийства после выпадения - не его
  for _, d in ipairs(out) do
    names[d.name] = true
  end
  for _, m in ipairs(type(data.had) == "table" and data.had or {}) do   -- из двух строк маунта - та, где больше попыток
    local name = type(m) == "table" and MountName(m)
    if name and (not top[name] or Kept(m) > Kept(top[name])) then top[name] = m end
  end
  for _, m in ipairs(type(data.had) == "table" and data.had or {}) do
    local p = type(m) == "table" and tonumber(m.p)
    local id = p and tonumber(m.id)
    local name = p and MountName(m)
    if p and p > 0 and p < 1 and not (id and seen[id]) and not names[name] and top[name] == m then
      if id then
        seen[id] = true
      end
      names[name] = true
      local n = Kept(m)
      local rarity = n == 0 and id and finds[id] or nil
      out[#out + 1] = { id = id, name = name, boss = ns.Shown(m, "boss"), p = p, n = rarity or n, sure = rarity and true or nil, time = 0, old = true, rarity = rarity and true or nil,
        group = DropGroup(m) }
    end
  end
  table.sort(out, function(a, b)
    if a.time ~= b.time then
      return a.time > b.time
    end
    return a.name < b.name
  end)
  return out
end

--- Где повезло больше всего и меньше всего ({ d, v } — строка ns.GetDrops и шанс к той попытке) — для «Истории». По шансу за все попытки, а не
--- по их числу: третья попытка при 1 % удачнее второй при 50 %. Из одного маунта рекорда не выйдет, и везением не назвать то, что к этой
--- попытке выпадает у большинства.
function ns.DropLuck(rows)
  local best, worst, known = nil, nil, 0
  for _, d in ipairs(rows or {}) do
    local n, p = tonumber(d.n), tonumber(d.p)
    if d.sure and n and n > 0 and p and p > 0 and p < 1 then
      local v = ns.ChanceValue(n, p)
      known = known + 1
      if not best or v < best.v then
        best = { d = d, v = v }
      end
      if not worst or v > worst.v then
        worst = { d = d, v = v }
      end
    end
  end
  if known < 2 then
    return nil
  end
  return best.v < 0.5 and best or nil, worst.v > 0.5 and worst or nil
end

-- Строка «Осталось» → её счётчик: n, p, ID маунта (nil — маунта нет среди строк со случайным шансом).
function ns.ItemAttempts(item)
  local data = AttemptRows()
  if not data then
    return nil
  end
  if not data._mountRows then
    local index = {}
    for _, m in ipairs(data.mounts) do
      local p = type(m) == "table" and tonumber(m.p)
      if p and p > 0 and p < 1 then
        index[tostring(m.kind) .. "|" .. Norm(m.mount)] = m
      end
    end
    data._mountRows = index
  end
  local m = data._mountRows[tostring(item.kind) .. "|" .. Norm(item.mount)]
  if not m then
    return nil, nil, tonumber(item.id)
  end
  local db = ns.GetDB()
  return CountNow(m, data, db and db.kills or {}, KnownIds(data)), tonumber(m.p), tonumber(m.id) or tonumber(item.id)
end

-- Значок маунта по ID (nil — игра его не знает). Значки не меняются: запоминаем на сеанс.
local mountIcons = {}

function ns.MountIcon(id)
  id = tonumber(id)
  if not id or not C_MountJournal or not C_MountJournal.GetMountInfoByID then
    return nil
  end
  if mountIcons[id] == nil then
    local ok, _, _, icon = pcall(C_MountJournal.GetMountInfoByID, id)
    mountIcons[id] = ok and icon and not (issecretvalue and issecretvalue(icon)) and icon or false
  end
  return mountIcons[id] or nil
end

---------------------------------------------------------------------------
-- «Не фармлю», которое таблица ещё не видела
---------------------------------------------------------------------------
-- Отметки этого персонажа новее списка из таблицы (старые таблица уже учла — их убираем).
local function Fresh(field, charKey, generated)
  local db = ns.GetDB()
  local all = db and type(db[field]) == "table" and db[field] or nil
  local mine = all and charKey and all[charKey]
  if type(mine) ~= "table" then
    return {}
  end
  local keep = {}
  for _, e in ipairs(mine) do
    if type(e) == "table" and (not generated or (tonumber(e.time) or 0) >= generated) then
      keep[#keep + 1] = e
    end
  end
  if #keep ~= #mine then
    all[charKey] = #keep > 0 and keep or nil
  end
  return keep
end

function ns.NotFarmed(charKey, generated)
  return Fresh("notFarmed", charKey, generated)
end

-- «Снова фармлю», которое таблица ещё не видела.
function ns.FarmAgain(charKey, generated)
  return Fresh("farmAgain", charKey, generated)
end

-- Строка отметки: место, выключенное целиком, помнит строки, которые потом включили по одной (e.except).
function ns.PlanKey(e)
  return Norm(e.boss) .. "|" .. Norm(e.mount) .. "|" .. Norm(e.diff)
end

function ns.IsNotFarmed(hidden, item)
  for _, e in ipairs(hidden) do
    if e.list == item.kind then
      if e.scope == "place" then
        if e.place and Norm(e.place) == Norm(item.place) and not (e.except and e.except[ns.PlanKey(item)]) then
          return true
        end
      elseif Norm(e.boss) == Norm(item.boss) and Norm(e.mount) == Norm(item.mount)
        and (not e.diff or Norm(e.diff) == Norm(item.diff)) then
        return true
      end
    end
  end
  return false
end
