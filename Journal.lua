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
local UNSEEN_AGE = 45 * 24 * 60 * 60  -- и не старше 45 дней: программа помнит отправленное 60 дней и старше не берёт
ns.UNSEEN_AGE = UNSEEN_AGE             -- правка числа попыток ждёт своей записи в seen не дольше (Attempts.lua)

local db                  -- = MountSheetSyncDB (Attach)
local knownIds = {}       -- номера записей журнала: повтор не записывается
local nextPrune = MAX_RECORDS + 50
local lostWarned = false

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
  for _, rec in ipairs(db.kills) do
    local t = type(rec) == "table" and tonumber(rec.time) or nil
    if t and t > 0 and rec.id then   -- без времени запись битая: удаляется молча, как раньше
      seen[rec] = handled(rec)
      if seen[rec] then
        if t >= now - MAX_AGE then
          kept[#kept + 1] = rec
          seenCount = seenCount + 1
        end
      elseif t >= now - age then
        kept[#kept + 1] = rec
      else
        lost[#lost + 1] = rec
      end
    end
  end
  -- сверх лимита — самые старые (журнал идёт по порядку записи)
  local dropSeen, dropUnseen = math.max(0, seenCount - MAX_RECORDS), math.max(0, #kept - seenCount - UNSEEN_MAX)
  local trimmed = {}
  for _, rec in ipairs(kept) do
    if seen[rec] and dropSeen > 0 then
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

-- Новая запись: false — нет номера, босса или персонажа, или такой номер уже есть.
local function Add(rec)
  if not rec.id or not rec.boss or not rec.char or knownIds[rec.id] then
    return false
  end
  knownIds[rec.id] = true
  db.kills[#db.kills + 1] = rec
  ns.History.Kill(db, rec)
  if ns.FoldLocal then ns.FoldLocal(rec) end
  local limit = ns.standalone and (db.standalone.hadProgram and UNSEEN_MAX or MAX_RECORDS)
  if #db.kills > nextPrune or (limit and #db.kills > limit) then
    Prune()
  end
  ns.Changed()
  return true
end

ns.Journal = {
  -- таблица сохранений (Init): пустой журнал заводится, старое чистится
  Attach = function(saved)
    db = saved
    if type(db.kills) ~= "table" then
      db.kills = {}
    end
    ns.History.Init(db)
    Prune()
  end,
  Add = Add,
  -- журнал заменили целиком («Очистить журнал»)
  Rebuild = RebuildIndex,
}
