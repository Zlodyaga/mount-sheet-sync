--[[
Mount Sheet Sync — «Осталось на этой неделе»
==================================================
Список приходит из Google-таблицы: программа MountSheetSync.exe записывает его
в SheetData.lua (глобальная MountSheetSyncSheet), а игра читает этот файл при
входе и /reload. Боссов, убитых после этого, аддон отмечает сам по журналу
этой недели — по тем же правилам, что и скрипт таблицы: имя босса, сложность
и строки «Любой босс …». В списке есть и строки, где в таблице уже «Да»
(y = true): после «Сброса недели» они снова считаются оставшимися — сразу,
не дожидаясь, пока программа принесёт новый список.
]]

local _, ns = ...

local M = ns.Match   -- общее с другими файлами списка (Match.lua)
local WEEK, Norm, AddKilledParts, AddRecordPart, CountPartsLeft = M.WEEK, M.Norm, M.AddKilledParts, M.AddRecordPart, M.CountPartsLeft
local Fits, Closes, RecordName, KnownIds, FindCharacter, RareDay = M.Fits, M.Closes, M.RecordName, M.KnownIds, M.FindCharacter, M.RareDay
local RareWait, WeekState, Fresh, Sooner = M.RareWait, M.WeekState, M.Fresh, M.Sooner
local RARE_KINDS = M.KIND_FITS.rare
local L = ns.L

-- «Скрыть» на вкладке «Осталось» (3.0.7): виды строк, которые сейчас не показывать — db.hideKinds = { dungeon = true, … }.
-- Только показ: «Фармлю / Не фармлю» не меняется, таблица и программа ничего не знают. Скрытые строки не входят ни в
-- список, ни в счёт «осталось N из M», ни в сетку «Все персонажи», ни в строку при входе.
ns.HIDE_KINDS = { "raid", "dungeon", "world", "rare" }

function ns.HiddenKinds()
  local db = MountSheetSyncDB
  return type(db) == "table" and type(db.hideKinds) == "table" and db.hideKinds or {}
end

function ns.ToggleHidden(kind)
  local db = ns.GetDB()
  if not db or not kind then
    return
  end
  db.hideKinds = type(db.hideKinds) == "table" and db.hideKinds or {}
  db.hideKinds[kind] = not db.hideKinds[kind] or nil
  if next(db.hideKinds) == nil then
    db.hideKinds = nil
  end
end

--- «подземелья, рары» — что сейчас скрыто, по порядку кнопок; nil — ничего.
function ns.HiddenText()
  local skip, names = ns.HiddenKinds(), {}
  for _, kind in ipairs(ns.HIDE_KINDS) do
    if skip[kind] then
      names[#names + 1] = L["hide_" .. kind]   -- без lower: в WoW он не меняет кириллицу
    end
  end
  return #names > 0 and table.concat(names, ", ") or nil
end

function ns.ShowHidden()   -- вернуть всё сразу: щелчок по строке «Скрыто…» в списке, сетке и «Плане»
  local db = ns.GetDB()
  if db then
    db.hideKinds = nil
  end
end

--- « (скрыто: Рейды)» — к сообщениям и подсказкам со счётом; пусто, когда показано всё.
function ns.HiddenNote()
  local text = ns.HiddenText()
  return text and " (" .. string.format(L.left_hidden_kinds, text) .. ")" or ""
end

-- «Какие маунты собираю» (3.3.0): летающие, наземные, водные — db.hideMoves = { ground = true, … }, нет поля — все. «Показать» — на
-- сейчас, а это надолго: снятых нет нигде, где речь о том, что ещё добыть, — в списках, «Плане», «Группе», на карте, в подсказках и в
-- строках чата. Попытки считаются и выпавшие запоминаются как всегда; программа и таблица об этом не знают.
ns.MOVES = { "fly", "ground", "water" }

-- Что умеет маунт, говорит тип из журнала маунтов (MountType). Какой что умеет — таблицы игры MountTypeXCapability и MountCapability,
-- 12.1.7: летает тот, кому это можно не на одной карте (морской конёк, 254, летает только в Назжатаре). Типа нет — игра придумала новый.
local TYPE_MOVES = { [231] = { water = true }, [232] = { water = true }, [254] = { water = true }, [412] = { ground = true, water = true },
  [407] = { fly = true, water = true }, [436] = { fly = true, water = true } }
for move, types in pairs({ ground = { 230, 241, 284, 291, 408 }, fly = { 242, 247, 248, 402, 424, 426, 437, 444, 445, 446, 447 } }) do
  for _, t in ipairs(types) do
    TYPE_MOVES[t] = { [move] = true }
  end
end
local movesOf = {}

--- { fly = true, water = true } — что умеет маунт с этим номером; nil — игра не говорит.
function ns.MountMoves(id)
  id = tonumber(id)
  if not id or movesOf[id] then
    return movesOf[id]
  end
  if C_MountJournal and C_MountJournal.GetMountInfoExtraByID then
    local ok, _, _, _, _, kind = pcall(C_MountJournal.GetMountInfoExtraByID, id)
    if ok and not (issecretvalue and issecretvalue(kind)) then
      movesOf[id] = TYPE_MOVES[tonumber(kind) or 0]
    end
  end
  return movesOf[id]
end

--- Собирает ли игрок такого маунта (item.id). Не знаем, какой он, — собирает: лучше лишняя строка, чем пропавшая.
function ns.Wanted(item)
  local db = MountSheetSyncDB
  local hide = type(db) == "table" and type(db.hideMoves) == "table" and db.hideMoves
  local moves = hide and ns.MountMoves(item.id)
  if not moves then
    return true
  end
  for move in pairs(moves) do
    if not hide[move] then
      return true
    end
  end
  return false
end

--- Галочка вида: on — собираю. Последнюю не снять (false): «ничего не собираю» — это просто пустое окно.
function ns.SetMove(move, on)
  local db, hide, left = ns.GetDB(), {}, 0
  for _, m in ipairs(ns.MOVES) do
    local off = type(db.hideMoves) == "table" and db.hideMoves[m] or false
    if m == move then
      off = not on
    end
    hide[m] = off or nil
    left = left + (off and 0 or 1)
  end
  if left == 0 then
    return false
  end
  db.hideMoves = next(hide) and hide or nil
  ns.Changed()
  return true
end

--- «Наземные, Водные» — чего игрок не собирает; nil — собирает всё.
function ns.MovesText()
  local db, names = MountSheetSyncDB, {}
  for _, move in ipairs(type(db) == "table" and type(db.hideMoves) == "table" and ns.MOVES or {}) do
    if db.hideMoves[move] then
      names[#names + 1] = L["move_" .. move]
    end
  end
  return #names > 0 and table.concat(names, ", ") or nil
end

local cacheKey, cacheResult, cacheAt   -- до 3.2.3 — случайные глобальные: local остался в Match.lua

-- Когда убитая строка вернётся: « — снова через 5 ч», у рара фронта — « — до нового цикла фронта», иначе — убит на этой неделе.
function ns.DoneText(entry)
  return entry.againAt and string.format(L.left_again, ns.FormatDuration(ns.AgainIn(entry))) or entry.front and L.left_front
    or (ns.standalone or entry.known) and L.left_killed or L.left_done   -- known: в таблице уже отмечен, ждать нечего
end

-- Ключ списка: пока он тот же, список верен (до конца ближайшего отката — Fresh).
local function ListKey(data, player, weekEnd, kills)
  local last = kills[#kills]
  return table.concat({ tostring(data), tostring(data.generated), tostring(data.resetAt), player.key or "?",
    tostring(weekEnd), #kills, last and tostring(last.id) or "", RareDay(data), ns.rev, ns.HiddenText() or "" }, "|")   -- и «Скрыть»
end

-- Сколько секунд до конца отката строки: в списке хранится момент (againAt), список живёт дольше минуты.
function ns.AgainIn(entry)
  return entry.againAt and math.max(0, entry.againAt - time()) or nil
end

function ns.GetRemaining()
  local data = MountSheetSyncSheet
  if type(data) ~= "table" or type(data.chars) ~= "table" then
    return { state = "nodata" }
  end
  local player = ns.GetPlayer()
  local weekEnd = ns.WeekEnd()
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local key = ListKey(data, player, weekEnd, kills)
  if key == cacheKey and Fresh(cacheAt, cacheResult.till) then
    return cacheResult
  end
  local result = ns.BuildRemaining(data, player, weekEnd, kills)
  cacheKey, cacheResult, cacheAt = key, result, time()
  return result
end

-- Строка маунта одной фракции (в каталоге имя кончается на «[Орда]» / «[Альянс]») у персонажа другой фракции.
-- Фракцию персонажа запоминает Collection.lua при входе (c.faction); не знаем её — строку показываем.
-- Маунт с двойником у другой фракции (номера журнала маунтов): строка каталога одна на обе стороны — Альянсу с тех же
-- боссов падает свой мамонт, а в коллекции аккаунта они считаются одним. Такую строку не прячем и показываем без пометки.
local SIDE_MARKS = { ["[Орда]"] = "Horde", ["[Альянс]"] = "Alliance" }
ns.SIDE_TWINS = { [287] = 286, [286] = 287 }   -- Большой черный боевой мамонт (Склеп Аркавона): Орда / Альянс
local function OtherSide(item, key)
  local id = tonumber(item.id) or 0
  if ns.SIDE_TWINS[id] then
    return false
  elseif ns.COVENANT_MOUNTS[id] then   -- маунт чужого ковенанта — то же, что чужой фракции (Shadowlands.lua)
    return ns.OtherCovenant(id, key)
  end
  local mount = type(item.mount) == "string" and item.mount or ""
  local front = ns.FRONT_RARES[id]   -- рар фронта, который даёт добычу только одной стороне (в названии маунта её нет)
  local only = front and front[3] ~= "own" and front[3] or nil
  if not only and mount:byte(-1) ~= 93 then   -- не кончается на «]»: маунт общий, как почти все строки
    return false
  end
  local db = MountSheetSyncDB
  local faction
  if key and type(db) == "table" and type(db.chars) == "table" then
    for name, c in pairs(db.chars) do   -- ключ персонажа в списках — его GUID, а у старых записей «Имя-Сервер»
      if type(c) == "table" and (c.guid == key or name == key) then
        faction = c.faction
        break
      end
    end
  end
  if faction ~= "Horde" and faction ~= "Alliance" then
    return false
  end
  if only then
    return only ~= faction
  end
  for mark, side in pairs(SIDE_MARKS) do
    if side ~= faction and mount:sub(-#mark) == mark then
      return true
    end
  end
  return false
end

ns.OtherSide = OtherSide

-- Маунты, которые игра уже числит собранными, { [id] = true }: список программы узнаёт о новом маунте только со следующей
-- синхронизацией, а фармить его больше некому уже сейчас — ни этому персонажу, ни другим.
local owned, ownedFor, ownedCount
function ns.OwnedMounts()
  local db = ns.GetDB()
  local ids = db and type(db.collection) == "table" and db.collection.ids or nil
  if type(ids) ~= "table" then
    return {}
  end
  if ownedFor ~= ids or ownedCount ~= #ids then
    owned, ownedFor, ownedCount = {}, ids, #ids
    for _, id in ipairs(ids) do
      owned[id] = true
      if ns.SIDE_TWINS[id] then
        owned[ns.SIDE_TWINS[id]] = true
      end
    end
  end
  return owned
end

-- Без строк таких маунтов; убирать нечего — та же таблица. Достижения не трогаем: получено ли, решает их вкладка.
local function NotOwned(list, got)
  local out
  for i, item in ipairs(list) do
    local drop = type(item) == "table" and item.src ~= "reward" and got[tonumber(item.id) or 0]
    if drop and not out then
      out = {}
      for k = 1, i - 1 do
        out[k] = list[k]
      end
    elseif out and not drop then
      out[#out + 1] = item
    end
  end
  return out or list
end

-- Строки персонажа: из списка и те «не фармлю» (ch.off), что в игре уже вернули, а программа ещё не видела; второе —
-- что этот персонаж не фармит (для меню, сетки «Все персонажи» и «Фармить так же, как», FarmCopy.lua); третье — отметки «не
-- фармлю» новее списка: ими строки из первого ещё надо проверить (ns.IsNotFarmed).
function ns.SplitRows(ch, key)
  local generated = tonumber(MountSheetSyncSheet and MountSheetSyncSheet.generated)
  local hidden = ns.NotFarmed and ns.NotFarmed(key, generated) or {}
  local again = ns.FarmAgain and ns.FarmAgain(key, generated) or {}
  local got = ns.OwnedMounts()   -- список без программы собран уже без них, там искать нечего
  local source, off = NotOwned(type(ch.items) == "table" and ch.items or {}, got), {}
  if #hidden > 0 then
    for _, item in ipairs(source) do
      if type(item) == "table" and ns.IsNotFarmed(hidden, item) and not OtherSide(item, key) then
        off[#off + 1] = item
      end
    end
  end
  if type(ch.off) == "table" and #ch.off > 0 then
    local copied
    for _, item in ipairs(NotOwned(ch.off, got)) do
      if type(item) == "table" and not OtherSide(item, key) then
        if #again > 0 and ns.IsNotFarmed(again, item) and not ns.IsNotFarmed(hidden, item) then
          if not copied then
            copied = {}
            for i, v in ipairs(source) do
              copied[i] = v
            end
            source = copied
          end
          source[#source + 1] = item
        else
          off[#off + 1] = item
        end
      end
    end
  end
  return source, off, hidden
end

-- ch — строка персонажа из таблицы, если она уже известна (список всех персонажей), иначе ищется по player.
function ns.BuildRemaining(data, player, weekEnd, kills, ch)
  local result = { generated = tonumber(data.generated) }
  result.afterReset, result.notReset = WeekState(data, kills, weekEnd)
  ch = ch or FindCharacter(data, player)
  if not ch then
    result.state = "nochar"
    result.name = player.name
    return result
  end

  -- записи этого персонажа за эту неделю
  local recs = {}
  if weekEnd then
    for _, rec in ipairs(kills) do
      if rec.weekEnd == weekEnd and rec.kind ~= "reset" and rec.kind ~= "mount"
        and (rec.charKey == player.key or (not rec.charKey and rec.char == player.name)) then
        recs[#recs + 1] = rec
      end
    end
  end

  local known = KnownIds(data)
  local afterReset = result.afterReset
  -- Скрытые виды: ни в списке, ни в счёте, но строки разбираются как все и лежат в result.skipped — о них спрашивают
  -- ручная отметка (есть ли такой босс) и «Группа» (откат рейда), им всё равно, что игрок сейчас прячет.
  local skip, skipped = ns.HiddenKinds(), {}
  local items, left, total = {}, 0, 0
  local now = time()
  local till   -- когда закончится ближайший откат: до тех пор список не меняется сам
  -- Рано по уровню (Basics.lua, 3.3.0): туда персонажа не пустят или в одиночку ему там не выжить. Ни в списке, ни в счёте, лежат в
  -- result.early; дорастёт — вернутся сами. Кого он хоть раз уже убивал, тот ему, выходит, по силам.
  -- Чего сейчас не добыть вовсе (ns.IsClosed) - так же, в result.closed.
  local level, early, closed, others, own = ns.CharLevel(player.key), {}, {}, {}, nil
  local function Did(item)
    if not own then
      own = {}
      for _, rec in ipairs(kills) do
        if rec.kind ~= "reset" and rec.kind ~= "mount" and (rec.charKey == player.key or (not rec.charKey and rec.char == player.name)) then
          own[#own + 1] = rec
        end
      end
    end
    for _, rec in ipairs(own) do
      if Fits(item, rec, RecordName(rec), known) then
        return true
      end
    end
    return false
  end
  local source, off, hidden = ns.SplitRows(ch, player.key)   -- result.off — что этот персонаж не фармит
  result.off = off
  local marked = {}
  local mine   -- записи этого персонажа, которые могут подойти рару: один проход по журналу на вызов, а не на каждый рар
  for _, item in ipairs(source) do
    local items0, left0, total0, marked0 = #items, left, total, #marked
    if type(item) == "table" and OtherSide(item, player.key) then
      others[#others + 1] = item   -- маунт другой фракции («… [Орда]»): этому персонажу он не выпадет — ни в списке, ни в счёте
    elseif type(item) == "table" and item.kind == "rare" then
      -- откат свой, неделя ни при чём: последнее убийство этим персонажем из всего журнала. Рары «100 %» и фарм мобов
      -- (item.group) показываем своими группами, но не считаем: это не «убить на этой неделе»
      local counts = item.group ~= "guaranteed" and item.group ~= "mobs"
      if counts then
        total = total + 1
      end
      local by, byTime
      if not mine then
        mine = {}
        for _, rec in ipairs(kills) do
          if RARE_KINDS[rec.kind] and (rec.charKey == player.key or (not rec.charKey and rec.char == player.name)) then
            mine[#mine + 1] = rec
          end
        end
      end
      for _, rec in ipairs(mine) do
        local t = tonumber(rec.time) or 0
        if (not byTime or t > byTime) and Fits(item, rec, RecordName(rec), known) then
          by, byTime = rec, t
        end
      end
      local wait = ns.RareFreeIn(item, player.key, byTime, now, weekEnd)
      local front = wait == math.huge or nil   -- добыча этого цикла фронта взята, а когда следующий, игра не говорит (Warfronts.lua)
      local againAt = wait > 0 and not front and now + wait or nil
      till = Sooner(till, againAt)
      local own = ns.OwnCovenant(item.id, player.key) or nil   -- условие «только своему ковенанту» у этого персонажа выполнено
      items[#items + 1] = { item = item, done = wait > 0, by = by, againAt = againAt, front = front, own = own }
      if wait <= 0 and counts then
        left = left + 1
      end
    elseif type(item) == "table" and item.sep and not ns.IsNotFarmed(hidden, item) then
      -- у каждой сложности своё сохранение: три попытки в неделю
      total = total + #ns.PARTS
      if not item.y or afterReset then
        local killed = {}
        if item.k and not afterReset then
          AddKilledParts(killed, item.k)
        end
        local by
        for _, rec in ipairs(recs) do
          if Fits(item, rec, RecordName(rec), known) then
            by = rec
            AddRecordPart(killed, rec)
          end
        end
        local partsLeft = CountPartsLeft(killed)
        items[#items + 1] = { item = item, done = partsLeft == 0, by = by, killed = killed, partsLeft = partsLeft }
        left = left + partsLeft
      else
        marked[#marked + 1] = item
      end
    elseif type(item) == "table" and ns.DungeonCycle(item) and not ns.IsNotFarmed(hidden, item) then
      local daily = ns.DungeonCycle(item) == "daily"
      local by, byTime, keys
      for _, rec in ipairs(recs) do
        local t, key = tonumber(rec.time) or 0, daily and tonumber(rec.difficultyID) == 8
        if (key or not byTime or t > byTime) and Fits(item, rec, RecordName(rec), known) then
          if key then
            keys = true   -- с ключом сохранения нет: день не занят, а «Да» в таблице - от такого же прохождения
          else
            by, byTime = rec, t
          end
        end
      end
      if not daily then
        items[#items + 1] = { item = item, done = false, by = by, repeatable = true }   -- своя группа, в счёт недели не входит
      else
        total = total + 1
        if item.y and not afterReset and not by and not keys then
          marked[#marked + 1] = item   -- отмечено в таблице, а когда убит, аддон не знает: верим на неделю
        else
          local wait = by and RareWait(byTime, "daily", now, weekEnd) or 0
          local againAt = wait > 0 and now + wait or nil
          till = Sooner(till, againAt)
          items[#items + 1] = { item = item, done = wait > 0, by = by, againAt = againAt }
          if wait <= 0 then
            left = left + 1
          end
        end
      end
    elseif type(item) == "table" and not ns.IsNotFarmed(hidden, item) then
      -- достижения и награды показываем, но не считаем: их не убить
      local counts = item.src ~= "reward"
      if counts then
        total = total + 1
      end
      if not item.y or afterReset then
        local by
        for _, rec in ipairs(recs) do
          if Closes(item, rec, RecordName(rec), known) then
            by = rec
            break
          end
        end
        items[#items + 1] = { item = item, done = by ~= nil, by = by }
        if not by and counts then
          left = left + 1
        end
      else
        marked[#marked + 1] = item
      end
    end
    local kind = type(item) == "table" and skip[item.kind] and item.src ~= "reward"
    local unwanted = type(item) == "table" and not kind and not ns.Wanted(item) or nil   -- таких игрок не собирает: там же, с пометкой
    if kind or unwanted then
      local later = unwanted and (ns.IsClosed(item, level) or ns.TooEarly(item, level) and not Did(item)) or nil   -- сейчас всё равно не убить
      for i = #items, items0 + 1, -1 do
        items[i].unwanted, items[i].later = unwanted, later
        skipped[#skipped + 1], items[i] = items[i], nil
      end
      for i = #marked, marked0 + 1, -1 do
        skipped[#skipped + 1], marked[i] = { item = marked[i], done = true, marked = true, unwanted = unwanted }, nil
      end
      left, total = left0, total0
    end
    local entry = #items > items0 and items[#items]
    if entry and not entry.done and ns.IsClosed(item, level) then
      closed[#closed + 1], items[#items] = entry, nil
      left, total = left0, total0
    elseif entry and not entry.done and ns.TooEarly(item, level) and not Did(item) then
      early[#early + 1], items[#items] = entry, nil
      left, total = left0, total0
    end
  end
  result.skipped = skipped
  result.early, result.closed, result.level, result.others = early, closed, level, others
  result.till = till
  -- в списке программы уже «Да» (убит на этой неделе): в «Осталось» персонажа таких строк нет, но сетке «Все персонажи»
  -- они нужны — иначе убитый босс выглядит как «не фармит»
  result.marked = marked
  result.state = "ok"
  result.name = ch.name
  result.items = items
  result.left = left
  result.total = total
  return result
end

-- Все персонажи из таблицы: { { name, classFile, current, r }, … }, r — как у ns.GetRemaining().
-- Текущий персонаж первым, дальше — у кого больше осталось, потом по имени. Пересчёт — только когда
-- поменялись список из таблицы, журнал, неделя или персонаж.
-- Кто из персонажей аккаунта какой строке списка соответствует: текущая строка, [строка] = персонаж, [персонаж] = его ключ.
local function Owners(data, player, db)
  -- персонажи этого аккаунта (класс и GUID) по ключу, как в таблице
  local byKey, byShort, taken, own, keyOf = {}, {}, {}, nil, {}
  for k, c in pairs(db and type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" and c.name then
      local realm = tostring(c.realm or "")
      keyOf[c] = k
      byKey[Norm(c.name .. "-" .. realm)] = c
      byKey[Norm(c.name .. "-" .. (realm:gsub(" ", "")))] = c
      local short = Norm(c.name)   -- в таблице ключ обычно просто имя листа
      byShort[short] = byShort[short] or {}
      table.insert(byShort[short], c)
      if player.key and c.guid == player.key then
        taken[c], own = true, c
      end
    end
  end
  local current = FindCharacter(data, player)
  -- сначала имя с сервером, потом короткое: у тёзок «Эйра» и «Эйра-Гордунни» журнал у каждого свой
  local knownOf = {}
  if current then
    knownOf[current] = own
  end
  local function assign(ch, c)
    if c and ch ~= current and not knownOf[ch] and not taken[c] then
      knownOf[ch], taken[c] = c, true
    end
  end
  for _, find in ipairs({ function(k) return { byKey[k] } end, function(k) return byShort[k] or {} end }) do
    for _, ch in ipairs(data.chars) do
      for _, k in ipairs(type(ch) == "table" and type(ch.keys) == "table" and ch.keys or {}) do
        local all = find(k)
        table.sort(all, function(a, b) return tostring(a.realm) < tostring(b.realm) end)
        for _, c in ipairs(all) do
          assign(ch, c)
        end
      end
    end
  end
  return current, knownOf, keyOf
end

local function OwnerKey(ch, knownOf, keyOf)
  local known = knownOf[ch]
  return ch.listKey or known and keyOf[known] or "sheet:" .. tostring(ch.name)
end

local function OwnerWho(ch, known)
  if known then
    return { name = known.name, realm = known.realm, key = known.guid or (known.name .. "-" .. tostring(known.realm or "?")) }
  end
  return { name = ch.name, key = "?" }   -- персонаж с другого аккаунта: его записей здесь нет
end

-- Что фармит каждый персонаж списка программы сейчас, с правками из игры, которых она ещё не видела («не фармлю», снятая
-- галочка персонажа): { { ch, items }, … } — для «сколько персонажей ещё могут» (Attempts.lua), чтобы сходилось с «Осталось».
function ns.ListedRows(data)
  local player, out = ns.GetPlayer(), {}
  local current, knownOf, keyOf = Owners(data, player, ns.GetDB())
  for _, ch in ipairs(data.chars) do
    if type(ch) == "table" and ns.IsListed(OwnerKey(ch, knownOf, keyOf)) then
      local key = ch == current and player.key or OwnerWho(ch, knownOf[ch]).key
      local source, _, hidden = ns.SplitRows(ch, key)
      local items = {}
      for _, item in ipairs(source) do
        if type(item) == "table" and not (#hidden > 0 and ns.IsNotFarmed(hidden, item)) and not OtherSide(item, key) then
          items[#items + 1] = item
        end
      end
      out[#out + 1] = { ch = ch, items = items, key = key }
    end
  end
  return out
end

local allFull = {}   -- и убранные из списка: для окна «Персонажи в списке»
local allKey, allResult, allAt, allTill

-- Списки заранее (3.3.0): открытие окна больше чем наполовину состояло из их расчёта (/mss perf), поэтому после входа и после
-- каждого изменения, пока окно закрыто, они считаются в сопрограмме — по персонажу за кадр, вне боя. Кто спросит раньше,
-- посчитает сам, как прежде: результат у обоих один и тот же.
local ahead, aheadRev, aheadFor, aheadAsked

local function Breathe()
  if ahead and coroutine.running() == ahead then
    coroutine.yield()
  end
end

local function AheadStep()
  local frame = ns.UI and ns.UI.state.frame
  if frame and frame:IsShown() then   -- открытое окно считает само
    ahead, aheadAsked = nil, nil
    return
  end
  if InCombatLockdown and InCombatLockdown() then
    ahead = nil
    C_Timer.After(5, function() AheadStep() end)
    return
  end
  if not ahead or aheadRev ~= ns.rev or aheadFor ~= MountSheetSyncSheet then   -- за это время что-то поменялось: сначала
    aheadRev, aheadFor = ns.rev, MountSheetSyncSheet
    ahead = coroutine.create(function() ns.GetSummary() end)
  end
  local ok, err = coroutine.resume(ahead)
  if ok and coroutine.status(ahead) ~= "dead" then
    C_Timer.After(0, function() AheadStep() end)
    return
  end
  ahead, aheadAsked = nil, nil
  if not ok then
    ns.SafeCall(error, err, 0)
  end
end

function ns.ListsAhead()
  if not aheadAsked then
    aheadAsked = true
    C_Timer.After(2, function() AheadStep() end)
  end
end

function ns.GetAllRemaining()
  local data = MountSheetSyncSheet
  if type(data) ~= "table" or type(data.chars) ~= "table" then
    allFull = {}
    return {}
  end
  local player = ns.GetPlayer()
  local weekEnd = ns.WeekEnd()
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local key = ListKey(data, player, weekEnd, kills)
  if key == allKey and Fresh(allAt, allTill) then
    return allResult
  end
  local at = time()
  local current, knownOf, keyOf = Owners(data, player, db)
  local list = {}
  -- Убранные из списка в игре (ns.SetListed). Без программы их нет уже в data; список программы целый, убираем здесь —
  -- только показ: в таблице персонаж и его отметки остаются.
  local skipped = not ns.standalone and db and type(db.standalone) == "table" and db.standalone.skipped or {}
  local full = {}
  for _, ch in ipairs(data.chars) do
    local known = type(ch) == "table" and knownOf[ch]
    local listKey = type(ch) == "table" and OwnerKey(ch, knownOf, keyOf)
    local before = known and "sheet:" .. tostring(ch.name)
    if before and skipped[before] then   -- убран, когда персонажа здесь ещё не знали, а потом им вошли
      skipped[listKey], skipped[before] = true, nil
      local dates = db.standalone.sheetAt   -- и дата галочки вместе с ней
      if not known.listedAt then
        known.listed, known.listedAt = false, dates and dates[before] or 1
      end
    end
    if listKey then
      full[#full + 1] = { key = listKey, name = known and known.name or tostring(ch.name), realm = known and known.realm,
        level = known and known.level, seen = known and known.seen }
    end
    if listKey and (ns.standalone or ns.IsListed(listKey)) then
      local who = ch == current and player or OwnerWho(ch, known)
      list[#list + 1] = {
        listKey = listKey,
        ch = ch,
        who = who,
        name = tostring(ch.name or who.name or "?"),
        classFile = known and known.classFile or nil,
        current = ch == current,
        r = ns.BuildRemaining(data, who, weekEnd, kills, ch),
      }
      Breathe()
    end
  end
  table.sort(list, function(a, b)
    if a.current ~= b.current then
      return a.current
    end
    if (a.r.left or 0) ~= (b.r.left or 0) then
      return (a.r.left or 0) > (b.r.left or 0)
    end
    return a.name < b.name
  end)
  allFull = full
  allKey, allResult, allAt, allTill = key, list, at, nil
  for _, c in ipairs(list) do
    allTill = Sooner(allTill, c.r.till)
  end
  return list
end

--- Все персонажи списка, убранные из него и те, кого помнит только аддон: { { key, name, realm, level, seen }, … }.
function ns.RosterList()
  if ns.standalone then
    return ns.ListCharacters()
  end
  ns.GetAllRemaining()
  local list, met = {}, {}
  for i, c in ipairs(allFull) do
    list[i], met[c.key] = c, true
  end
  for _, c in ipairs(ns.ListCharacters()) do
    if not met[c.key] then
      list[#list + 1] = c
    end
  end
  table.sort(list, function(a, b)
    if a.name ~= b.name then
      return a.name < b.name
    end
    return a.key < b.key
  end)
  return list
end

-- Сводка «кому что осталось»: { { kind, item, names = { имя, … }, done = { [имя] = true } }, … } — строки, которые хоть у кого-то ещё
-- не убиты; одна на босса + сложность + маунт. Порядок: ns.KIND_ORDER, потом у кого больше персонажей, потом босс.
local summaryFor, summaryResult
local rowKeys = setmetatable({}, { __mode = "k" })   -- строка таблицы → её ключ (строки живут до /reload)

--- Ключ строки: одна и та же у всех персонажей — вид, босс, сложность, маунт.
function ns.RowKey(item)
  local k = rowKeys[item]
  if not k then
    k = table.concat({ tostring(item.kind), Norm(item.boss), Norm(item.diff), Norm(item.mount) }, "|")
    rowKeys[item] = k
  end
  return k
end

function ns.GetSummary()
  local all = ns.GetAllRemaining()
  if all == summaryFor then
    return summaryResult
  end
  local rows, byKey, skip = {}, {}, ns.HiddenKinds()
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      for _, entry in ipairs(c.r.items) do
        local it = entry.item
        local k = ns.RowKey(it)
        local row = byKey[k]
        local group = not row and ns.GroupOf(it)
        if not row and (group == "reward" or group == "guaranteed" or group == "mobs") then
          row = false   -- достижения и награды — на своей вкладке, рары «100 %» и фарм мобов — не «на этой неделе»: не в сетке
        elseif not row then
          row = { kind = ns.GroupOf(it), item = it, names = {}, total = 0, done = {} }
          byKey[k] = row
          rows[#rows + 1] = row
        end
        if not row then   -- luacheck: ignore (награда)
        elseif entry.done then
          row.done[c.name] = entry.front and "front" or true   -- убит на этой неделе (рар фронта - в этом цикле); у кого строки нет, тот её не фармит
        else
          row.names[#row.names + 1] = c.name
          row.total = row.total + (entry.partsLeft or 1)
          if entry.killed then
            row.killed = row.killed or {}
            row.killed[c.name] = entry.killed
          end
        end
      end
      Breathe()
    end
  end
  -- убит и уже отмечен программой (r.marked): в сетке это «убит», а не «не фармит». Строки может ещё не быть
  -- (её убили все, кто фармит): тогда она заводится здесь — иначе «не фармлю» остальных делало её «никто не фармит»,
  -- убившие пропадали из меню «Кто фармит», а в клетке у них был крестик (3.0.12)
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      for _, it in ipairs(c.r.marked or {}) do
        local k = ns.RowKey(it)
        local row = byKey[k]
        local group = row == nil and ns.GroupOf(it)
        if group == "reward" or group == "guaranteed" or group == "mobs" then
          row = false   -- как в первом цикле: им в сетке не место и убитым
          byKey[k] = false
        elseif row == nil then
          row = { kind = group, item = it, names = {}, total = 0, done = {} }
          byKey[k] = row
          rows[#rows + 1] = row
        end
        if row then
          row.done[c.name] = true
          row.week = true   -- отметка таблицы: день убийства неизвестен
        end
      end
    end
  end
  -- кто строку не фармит (галочка «Фармлю» снята): row.off; строка, которую не фармит никто, — row.offOnly
  -- (в сетке — только с настройкой «показывать, что никто не фармит»)
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      for _, it in ipairs(c.r.off or {}) do
        local k = not (skip[it.kind] and it.src ~= "reward") and ns.Wanted(it) and ns.RowKey(it) or nil   -- nil: вид скрыт или таких не собирают
        local row = k and byKey[k]
        if k and row == nil and not ns.IsClosed(it, c.r.level) then
          row = { kind = ns.GroupOf(it), item = it, names = {}, total = 0, done = {} }
          byKey[k] = row
          rows[#rows + 1] = row
        end
        if row then
          row.off = row.off or {}
          row.off[c.name] = true
        end
      end
    end
  end
  -- кому рано по уровню: row.early = { [имя] = нужный уровень } — в клетке число, а не крестик
  for _, c in ipairs(all) do
    for _, e in ipairs(c.r.state == "ok" and c.r.early or {}) do
      local it = e.item
      local k = ns.RowKey(it)
      local row = byKey[k]
      local group = row == nil and ns.GroupOf(it)
      if group and group ~= "guaranteed" and group ~= "mobs" then
        row = { kind = group, item = it, names = {}, total = 0, done = {} }
        byKey[k] = row
        rows[#rows + 1] = row
      end
      if row then
        row.early = row.early or {}
        row.early[c.name] = ns.LevelNeed(it).from
      end
    end
  end
  -- кому её сейчас не добыть: row.closed; если не добыть никому - строки в сетке нет
  for _, c in ipairs(all) do
    for _, e in ipairs(c.r.state == "ok" and c.r.closed or {}) do
      local row = byKey[ns.RowKey(e.item)]
      if row then
        row.closed = row.closed or {}
        row.closed[c.name] = true
      end
    end
  end
  for _, row in ipairs(rows) do
    if #row.names == 0 then
      -- убивать до сброса некому: в сетке — только с настройкой «показывать, что никто не фармит», серой, чтобы правым
      -- щелчком можно было включить «Фармлю» ещё кому-то. Не фармит никто — offOnly; убили все, кто фармит, — idle
      -- (у них черта, у остальных крестик; 3.0.13), и так же, если фармят все (3.3.0: иначе босс как будто пропадал)
      if next(row.done) == nil and not row.early then
        row.offOnly = true
      else
        row.idle = true
      end
    end
  end
  local order = {}
  for i, kind in ipairs(ns.KIND_ORDER) do
    order[kind] = i
  end
  table.sort(rows, function(a, b)
    local ka, kb = order[a.kind] or 99, order[b.kind] or 99
    if ka ~= kb then
      return ka < kb
    end
    if #a.names ~= #b.names then
      return #a.names > #b.names
    end
    if (a.idle or false) ~= (b.idle or false) then
      return a.idle == true   -- убитые на этой неделе — перед теми, кого не фармит никто
    end
    if a.item.boss ~= b.item.boss then
      return tostring(a.item.boss) < tostring(b.item.boss)
    end
    if a.item.mount ~= b.item.mount then   -- два маунта с одного босса: порядок не должен прыгать
      return tostring(a.item.mount) < tostring(b.item.mount)
    end
    return tostring(a.item.diff) < tostring(b.item.diff)
  end)
  -- у кого строка есть (фармит, убил или не фармит) — им в меню можно менять «фармлю»
  local whoBy = {}
  for _, c in ipairs(all) do
    whoBy[c.name] = c.who
  end
  for _, row in ipairs(rows) do
    row.who = whoBy
  end
  summaryFor, summaryResult = all, rows
  return rows
end

-- Сколько строк сетки убрали галочки «Какие маунты собираю» - те, что без них были бы видны: кому-то ещё убить, а с настройкой
-- «никто не фармит» (showOff) - и остальные. only(маунт) — считать лишь подходящие (поиск).
function ns.GridUnwanted(showOff, only)
  local n, met, skip = 0, {}, ns.HiddenKinds()
  local function add(item)
    local group, key = ns.GroupOf(item), ns.RowKey(item)
    if group ~= "reward" and group ~= "guaranteed" and group ~= "mobs" and not met[key] and (not only or only(item)) then
      met[key], n = true, n + 1
    end
  end
  for _, c in ipairs(ns.MovesText() and ns.GetAllRemaining() or {}) do
    for _, e in ipairs(c.r.skipped or {}) do
      if e.unwanted and (showOff and (e.done or not ns.IsClosed(e.item, c.r.level)) or not e.done and not e.later) then
        add(e.item)
      end
    end
    for _, it in ipairs(showOff and c.r.off or {}) do
      if not skip[it.kind] and not ns.Wanted(it) and not ns.IsClosed(it, c.r.level) then
        add(it)
      end
    end
  end
  return n
end


---------------------------------------------------------------------------
-- Текст для окна и чата
---------------------------------------------------------------------------
function ns.KindTitle(kind)
  return L["kind_" .. kind]
end
ns.KIND_ORDER = { "raid", "party", "dungeon", "world", "rare", "repeat", "guaranteed", "mobs", "reward" }

-- Рейд или подземелье строки в путеводителе: journalInstanceID по боссу (item.je) или месту (item.im), из журнала, который читает аддон.
local journalFor, instanceByEncounter, instanceByMap, instanceName

function ns.ItemInstance(item)
  local journal = ns.GetDB().journal
  if type(journal) ~= "table" then
    return nil
  end
  if journalFor ~= journal then
    journalFor, instanceByEncounter, instanceByMap, instanceName = journal, {}, {}, {}
    for _, e in ipairs(journal.encounters or {}) do
      if e.j then
        instanceByEncounter[e.j] = e.i
      end
    end
    for _, i in ipairs(journal.instances or {}) do
      instanceName[i.id] = i.name
      if i.map then
        instanceByMap[i.map] = i.id
      end
    end
  end
  local je = tonumber(item.je)
  local id = instanceByEncounter[je] or instanceByMap[ns.MapOf(item)]
  if not id and je and instanceByEncounter[je] == nil and EJ_GetEncounterInfo then
    -- мировые боссы старых дополнений: в журнале аддона их нет (нет dungeonEncounterID), игра знает их и так
    local ok, _, _, _, _, _, instance = pcall(EJ_GetEncounterInfo, je)
    instanceByEncounter[je] = ok and instance or false
    id = instanceByEncounter[je] or nil
  end
  return id or nil
end

function ns.InstanceName(id)
  return instanceName and instanceName[id]
end

-- Вкладка «Достижения»: строки-награды всех персонажей, по одной на маунт и достижение (у всех они одни и те же).
local achFor, achGenerated, achRows

function ns.GetAchievementRows()
  local data = MountSheetSyncSheet
  if type(data) ~= "table" or type(data.chars) ~= "table" then
    return nil
  end
  if achFor == data and achGenerated == data.generated then
    return achRows
  end
  local rows, seen = {}, {}
  if type(data.rewards) == "table" then   -- программа 2.10+: все награды из таблицы, а не только недельные
    for _, item in ipairs(data.rewards) do
      if type(item) == "table" then
        rows[#rows + 1] = item
      end
    end
    achFor, achGenerated, achRows = data, data.generated, rows
    return rows
  end
  for _, ch in ipairs(data.chars) do
    for _, item in ipairs(type(ch) == "table" and type(ch.items) == "table" and ch.items or {}) do
      if type(item) == "table" and item.src == "reward" then
        local k = tostring(item.id or "") .. "|" .. tostring(item.ach or "") .. "|" .. Norm(item.boss)
        if not seen[k] then
          seen[k] = true
          rows[#rows + 1] = item
        end
      end
    end
  end
  achFor, achGenerated, achRows = data, data.generated, rows
  return rows
end

-- Группа строки в окне: достижения и награды (item.src, программа 2.10+) — отдельно, это не убийство босса. item.kind у них прежний.
-- Рары с гарантированной добычей и фарм мобов (item.group, программа 2.10.1) — свои группы, вид остаётся "rare".
local OWN_GROUPS = { guaranteed = true, mobs = true }

function ns.GroupOf(item)
  if item.src == "reward" then
    return "reward"
  end
  if item.kind == "rare" and OWN_GROUPS[item.group] then
    return item.group
  end
  if ns.NeedsGroup(item) then
    return "party"   -- нынешние рейды — отдельно от старых, которые проходят в одиночку (Basics.lua, 3.3.0)
  end
  return ns.DungeonCycle(item) == "repeat" and "repeat" or item.kind
end

-- «|» в тексте ячейки игра приняла бы за код цвета — удваиваем его.
local function Safe(value)
  if value == nil then
    return ""
  end
  return (tostring(value):gsub("|", "||"))
end

-- Строка того, что ещё осталось (/mss left).
function ns.FormatRemaining(entry)
  local item = entry.item
  local boss = Safe(ns.Shown(item, "boss")) ~= "" and Safe(ns.Shown(item, "boss")) or "?"
  local diff = Safe(ns.DiffText(item.diff))
  if entry.killed then
    local left = {}
    for _, p in ipairs(ns.PARTS) do
      if not entry.killed[p] then
        left[#left + 1] = L["dw_" .. p:lower()]
      end
    end
    diff = table.concat(left, ", ")
  end
  local text = boss
  if diff ~= "" then
    text = text .. " |cff8c8c8c(" .. diff .. ")|r"
  end
  if Safe(ns.Shown(item, "mount")) ~= "" then
    text = text .. " — |cffc9a0ff" .. Safe(ns.Shown(item, "mount")) .. "|r"
  end
  if Safe(ns.Shown(item, "place")) ~= "" then
    text = text .. " |cff8c8c8c- " .. Safe(ns.Shown(item, "place")) .. "|r"
  end
  return text
end

-- «сегодня в 21:14», «вчера в 21:14», «14.10 в 21:14»
function ns.FormatWhen(stamp)
  if not stamp then
    return "?"
  end
  local day, today = date("%Y%m%d", stamp), date("%Y%m%d", time())
  local clock = date("%H:%M", stamp)
  if day == today then
    return string.format(L.when_today, clock)
  elseif day == date("%Y%m%d", time() - 86400) then
    return string.format(L.when_yesterday, clock)
  end
  return string.format(L.when_date, ns.ShortDate(stamp), clock)
end

-- Пояснение под заголовком списка: неделя сброшена после списка или ещё не сброшена.
function ns.RemainingNote(r)
  if r.afterReset then
    return L.note_after_reset
  elseif r.notReset then
    return L.note_not_reset
  end
  return nil
end

--- Идёт ли строка «Осталось» в счёт недели: достижения, рары «100 %», фарм мобов и «Можно повторять» - нет.
function ns.InCount(entry)
  local item = entry.item
  return not entry.repeatable and item.src ~= "reward" and item.group ~= "guaranteed" and item.group ~= "mobs"
end

function ns.PrintRemaining()
  local r = ns.GetRemaining()
  if r.state == "nodata" then
    ns.Print(L.print_nodata)
    ns.Print(string.format(L.print_getprogram, ns.PROGRAM_URL))
    return
  end
  if r.state == "nochar" then
    ns.Print(string.format(L.print_nochar, Safe(r.name or "?")))
    return
  end
  ns.Print((ns.standalone and Safe(r.name) .. ": " .. string.format(L.left_live, r.left, r.total)   -- список живой: ни таблицы, ни даты
    or string.format(L.print_left, Safe(r.name), r.left, r.total, ns.FormatWhen(r.generated))) .. ns.HiddenNote())
  local note = ns.RemainingNote(r)
  if note then
    ns.Print(note)
  end
  local shown = 0
  for _, entry in ipairs(r.items) do
    if not entry.done and ns.InCount(entry) then
      shown = shown + 1
      if shown <= 25 then
        DEFAULT_CHAT_FRAME:AddMessage("   " .. ns.FormatRemaining(entry))
      end
    end
  end
  if shown > 25 then   -- строк, а не r.left: в счёт недели идут не все, а у раздельных сохранений строка — до трёх
    DEFAULT_CHAT_FRAME:AddMessage("   " .. string.format(L.print_more, shown - 25))
  end
end
