--[[
Mount Sheet Sync — журнал убийств: запись, номера, чистка
==================================================
Вынесено из MountSheetSync.lua (MSS-05, 3.0.15): у журнала своя задача и свои тесты (test_addon_journal.py,
test_addon_modules.py), ядро стало короче на 160 строк. Загружается перед MountSheetSync.lua (toc). Ядро подключает таблицу сохранений вызовом Journal.Attach(db) в Init — до него журнала нет.

Записи: db.kills (по порядку записи). Новая — только через Journal.Add (номер записи не повторяется: knownIds).
Чистка (MSS-02, 3.0.14): что программа уже обработала (SheetData.seen; у старой программы — не новее generated) —
три недели и последние 400; остальное — до 45 дней и не больше 2000, удалённое считает db.journalLost.
Чат и окно — через ns.Print и ns.Changed ядра (в момент вызова: ядро грузится после этого файла).
]]

local _, ns = ...

local MAX_RECORDS = 400               -- записей, которые программа уже обработала (SheetData.seen), храним не больше
local MAX_AGE = 21 * 24 * 60 * 60     -- и не старше трёх недель
local UNSEEN_MAX = 2000               -- записей, которых программа ещё не видела, — не больше
local UNSEEN_AGE = 45 * 24 * 60 * 60  -- и не старше 45 дней: программа до 2.10.5 помнила отправленное 60 дней и старше не брала
ns.UNSEEN_AGE = UNSEEN_AGE             -- правка числа попыток ждёт своей записи в seen не дольше (Attempts.lua)

local db                  -- = MountSheetSyncDB (Attach)
local knownIds = {}       -- номера записей журнала: повтор не записывается
local nextPrune = MAX_RECORDS + 50
local lostWarned = false
local weekKept = 0        -- убийств этой недели в журнале после чистки: они сверх лимита

-- Что убито на этой неделе: db.week = { finish, ids = { ["персонаж|вид|сложность|босс"] = { id, time } } }. Переживает
-- чистку и «Очистить журнал»: сохранения игры снова покажут босса, и запись вернётся с прежним номером — его уже
-- посчитали (аддон, программа, история), второй попытки не будет.
local BOSS_KINDS = { raid = true, party = true, world = true, scenario = true }

local function IsWeekKill(rec, finish)
  return finish ~= nil and rec.weekEnd == finish and BOSS_KINDS[rec.kind] and not rec.coin
end

-- Лимит не трогает и отметку рукой: без неё скан сохранений посчитал бы того же босса ещё раз (3.3.0).
local function KeepsWeek(rec, finish)
  return IsWeekKill(rec, finish) or finish ~= nil and rec.weekEnd == finish and rec.kind == "manual"
end

local function WeekKey(rec, difficultyID)
  difficultyID = tonumber(difficultyID or rec.difficultyID) or 0
  return table.concat({ tostring(rec.charKey), rec.kind, tostring(difficultyID), tostring(rec.boss) }, "|")
    .. ns.LockoutDay(rec.kind, difficultyID, rec.time, rec.daily)
end

local function Remember(week, rec)
  local key = WeekKey(rec)
  if rec.id and not week.ids[key] then
    week.ids[key] = { id = rec.id, time = rec.time, again = rec.again }
  end
end

local function Week()
  local finish = ns.WeekEnd()
  local week = type(db.week) == "table" and type(db.week.ids) == "table" and db.week or nil
  if finish and (not week or week.finish ~= finish) then
    week = { finish = finish, ids = {} }
    db.week = week
    for _, rec in ipairs(db.kills) do
      if type(rec) == "table" and IsWeekKill(rec, finish) then
        Remember(week, rec)
      end
    end
  end
  return week
end

-- Файл сохранений правят и руками: дыра в списке или запись не таблицей остановила бы все расчёты, а время текстом - сравнения.
local function Sound(list)
  local at, out = {}, {}
  for i, rec in pairs(list) do
    if type(i) == "number" and type(rec) == "table" then
      at[#at + 1] = i
      rec.time, rec.weekEnd = tonumber(rec.time), tonumber(rec.weekEnd)
    end
  end
  table.sort(at)
  for n, i in ipairs(at) do
    out[n] = list[i]
  end
  return out
end

local function RebuildIndex()
  knownIds = {}
  for _, rec in ipairs(db.kills) do
    knownIds[rec.id] = true
  end
end

-- Обработала ли программа запись журнала. Программа 2.10.4+ пишет в SheetData.lua номера обработанных (seen); у старой —
-- только время списка (generated): записи не новее него считаем обработанными, как раньше (иначе журнал рос бы до
-- 45 дней у всех, кто ещё не обновил программу, — списки в 5 раз медленнее). Без списка программы — ничего.
local function HandledTest()
  local sheet = MountSheetSyncSheet
  if ns.standalone then sheet = ns.programSheet end
  if type(sheet) == "table" and type(sheet.seen) == "table" then
    local seen = sheet.seen
    return function(rec) return seen[rec.id] == true end, true
  end
  local before = type(sheet) == "table" and tonumber(sheet.generated) or nil
  if before then
    return function(rec) return (tonumber(rec.time) or 0) <= before end, false
  end
  return function() return false end, false
end

-- Чистка журнала (MSS-02, 3.0.14). Записи, которые программа уже обработала, — как раньше: три недели и последние 400.
-- Остальные программа ещё не видела (не запущена, запись этой сессии, старая программа без seen): удалить — потерять
-- попытку, поэтому они живут до 45 дней, и их не больше 2000. Что всё-таки удалено, считает db.journalLost.
local function Prune()
  local now = time()
  local handled = HandledTest()
  -- Attach runs before StartMode. Remember a previous sheet even if its file disappears.
  local sheet = MountSheetSyncSheet
  if type(sheet) == "table" and sheet.standalone then sheet = ns.programSheet end
  local program = type(sheet) == "table" and type(sheet.chars) == "table"
  local state = db.standalone
  local localHistory = state and state.active and (program or state.hadProgram)
  if state and state.active and not localHistory then
    handled = function(rec) return state.seen and state.seen[rec.id] end
  end
  local age = localHistory and 60 * 86400 or UNSEEN_AGE
  local seen = {}
  local kept, lost, seenCount = {}, {}, 0
  -- убийства этой недели лимит не трогает: по ним «Осталось» знает, что у персонажей уже убито (но не больше 2000)
  local week, finish, weekCount = {}, ns.WeekEnd(), 0
  for _, rec in ipairs(db.kills) do
    local t = type(rec) == "table" and tonumber(rec.time) or nil
    if t and t > 0 and rec.id then   -- без времени запись битая: удаляется молча, как раньше
      seen[rec] = handled(rec)
      if seen[rec] then
        if t >= now - MAX_AGE then
          kept[#kept + 1] = rec
          seenCount = seenCount + 1
          if weekCount < UNSEEN_MAX and KeepsWeek(rec, finish) then
            week[rec] = true
            weekCount = weekCount + 1
          end
        end
      elseif t >= now - age then
        kept[#kept + 1] = rec
      else
        lost[#lost + 1] = rec
      end
    end
  end
  -- сверх лимита — самые старые (журнал идёт по порядку записи)
  local dropSeen, dropUnseen = math.max(0, seenCount - weekCount - MAX_RECORDS), math.max(0, #kept - seenCount - UNSEEN_MAX)
  local trimmed = {}
  for _, rec in ipairs(kept) do
    if seen[rec] and not week[rec] and dropSeen > 0 then
      dropSeen = dropSeen - 1
    elseif not seen[rec] and dropUnseen > 0 then
      dropUnseen = dropUnseen - 1
      lost[#lost + 1] = rec
    else
      trimmed[#trimmed + 1] = rec
    end
  end
  if #lost > 0 then
    local jl = type(db.journalLost) == "table" and db.journalLost or {}
    jl.n = (tonumber(jl.n) or 0) + #lost
    for _, rec in ipairs(lost) do
      local t = tonumber(rec.time)
      if t and (not jl.first or t < jl.first) then
        jl.first = t
      end
      if t and (not jl.last or t > jl.last) then
        jl.last = t
      end
    end
    db.journalLost = jl
    -- предупредить, только если программа есть (она писала список); без неё журнал и так никто не забирает
    if not lostWarned and (program or localHistory) then
      lostWarned = true
      local n = #lost
      C_Timer.After(10, function()
        ns.Print(string.format(ns.L.journal_lost, n))
      end)
    end
  end
  db.kills = trimmed
  nextPrune = #trimmed + 50
  weekKept = weekCount
  RebuildIndex()
end

-- /mss check: записей в журнале, из них ещё не обработаны программой, есть ли список программы, удалённые до неё.
function ns.JournalState()
  local handled, hasSeen = HandledTest()
  local unseen = 0
  for _, rec in ipairs(db and db.kills or {}) do
    if not handled(rec) then
      unseen = unseen + 1
    end
  end
  return db and #db.kills or 0, unseen, hasSeen, db and type(db.journalLost) == "table" and db.journalLost or nil
end

-- Новая запись: false — нет номера, босса или персонажа, или такой номер уже есть. again — запись вернулась из сохранений
-- игры с прежним номером и временем (AddSaved): она встаёт на своё место по времени, история её уже посчитала.
local function Add(rec, again)
  if not rec.id or not rec.boss or not rec.char or knownIds[rec.id] then
    return false
  end
  knownIds[rec.id] = true
  local at = #db.kills + 1
  while again and at > 1 and (tonumber(db.kills[at - 1].time) or 0) > (tonumber(rec.time) or 0) do
    at = at - 1
  end
  table.insert(db.kills, at, rec)
  local week = Week()
  if week and IsWeekKill(rec, week.finish) then
    Remember(week, rec)
  end
  if not again then
    ns.History.Kill(db, rec)
  end
  if ns.FoldLocal then ns.FoldLocal(rec) end
  local limit = ns.standalone and (db.standalone.hadProgram and UNSEEN_MAX or MAX_RECORDS)
  if #db.kills > nextPrune or (limit and #db.kills > limit + weekKept) then
    Prune()
  end
  ns.Changed()
  return true
end

-- Босс из сохранений игры: был ли он уже записан на этой неделе. Возвращает «записано», «это прежняя запись».
-- others - сложности, под которыми это же сохранение могло быть раньше (MountSheetSync.lua, Others).
local function AddSaved(rec, others)
  local week = Week()
  local now = week and IsWeekKill(rec, week.finish)
  local old = now and week.ids[WeekKey(rec)]
  for _, difficultyID in ipairs(now and others or {}) do
    old = old or week.ids[WeekKey(rec, difficultyID)]
  end
  if old then
    rec.id, rec.time, rec.again = old.id, old.time, old.again
  end
  return Add(rec, old ~= nil and old ~= false), old and true or false
end

-- Номер записи о действии игрока: повтора нет, даже если за секунду их несколько, а журнал полон.
local serial = 0
local function NewId(prefix, key, stamp)
  local id
  repeat
    serial = serial + 1
    id = string.format("%s-%s-%d-%d", prefix, key, stamp, serial)
  until not knownIds[id]
  return id
end

-- Что лежит в файле сохранений с начала сеанса: { [id] = true }; dropped — из него уже что-то убрали.
local savedIds, dropped = {}, false

ns.Journal = {
  -- таблица сохранений (Init): пустой журнал заводится, старое чистится
  Attach = function(saved)
    db = saved
    db.kills = Sound(type(db.kills) == "table" and db.kills or {})
    ns.History.Init(db)
    Week()
    Prune()
    savedIds, dropped = {}, false
    for _, rec in ipairs(db.kills) do
      savedIds[rec.id or ""] = true
    end
  end,
  -- Есть ли записи, которых программа увидеть ещё не могла: сохранения игра пишет, только когда интерфейс перезагружается или при выходе.
  Unsent = function()
    local last = db.kills[#db.kills]   -- новое дописывается в конец
    return not ns.standalone and (dropped or last ~= nil and not savedIds[last.id or ""])
  end,
  Add = function(rec) return Add(rec) end,
  AddSaved = AddSaved,
  NewId = NewId,
  -- «Очистить журнал»: уходит старое. Записи последних семи дней остаются (по ним считаются «Осталось» и откаты раров), и те,
  -- что программа ещё не забрала. Возвращает, сколько удалено.
  Clear = function()
    local handled = HandledTest()
    local state = db.standalone
    local alone = ns.standalone and not (state and state.hadProgram)
    local now, kept = time(), {}
    for _, rec in ipairs(db.kills) do
      if (tonumber(rec.time) or 0) >= now - 7 * 86400 or not alone and not handled(rec) then
        kept[#kept + 1] = rec
      end
    end
    local removed = #db.kills - #kept   -- ушло только то, что программа уже видела: отправлять нечего
    db.kills = kept
    RebuildIndex()
    return removed
  end,
  -- Ошибочная отметка «вручную»: убрать можно, пока её не забрала программа (в таблице её правят галочкой).
  CanForget = function(rec)
    return rec.kind == "manual" and not HandledTest()(rec)
  end,
  Forget = function(rec)
    for i, other in ipairs(db.kills) do
      if other == rec then
        if ns.LocalShift then ns.LocalShift(rec) end
        table.remove(db.kills, i)
        dropped = dropped or savedIds[rec.id or ""] or false
        if ns.FoldLocal then ns.FoldLocal(rec) end   -- числа в открытом вопросе о попытках
        ns.History.Kill(db, rec, -1)
        -- Убийство из сохранений игры, найденное при этой отметке, не считалось вторым (hand). Отметки больше нет - считается оно само.
        for _, k in ipairs(db.kills) do
          if k.hand and k.charKey == rec.charKey and k.weekEnd == rec.weekEnd and ns.SameKill(k, k.charKey) ~= "hand" then
            k.hand = nil
            ns.History.Kill(db, k)
          end
        end
        RebuildIndex()
        ns.Changed()
        if RequestRaidInfo and rec.charKey == ns.GetPlayer().key then
          RequestRaidInfo()   -- мирового босса при отметке из сохранений не записывали: если он и правда убит, найдётся сейчас
        end
        return true
      end
    end
    return false
  end,
}
