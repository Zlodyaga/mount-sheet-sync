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

local ADDON_NAME, ns = ...

local WEEK = 7 * 24 * 60 * 60
local L = ns.L

---------------------------------------------------------------------------
-- Имена — так же, как norm_() в Code.gs
---------------------------------------------------------------------------

-- Кириллица в UTF-8: А–П = D0 90–9F, Р–Я = D0 A0–AF, Ё = D0 81;
-- строчные а–п = D0 B0–BF, р–я = D1 80–8F, ё = D1 91.
-- Латиница с диакритикой: À–Þ = C3 80–9E (кроме × = C3 97) → à–þ = C3 A0–BE.
local function Lower(s)
  s = s:lower()
  s = s:gsub("\208([\144-\159])", function(c) return "\208" .. string.char(c:byte() + 32) end)
  s = s:gsub("\208([\160-\175])", function(c) return "\209" .. string.char(c:byte() - 32) end)
  s = s:gsub("\195([\128-\150\152-\158])", function(c) return "\195" .. string.char(c:byte() + 32) end)
  s = s:gsub("\208\129", "\208\181")   -- Ё → е
  s = s:gsub("\209\145", "\208\181")   -- ё → е
  return s
end
ns.LowerText = Lower   -- и для /mss forget (Collection.lua)

local UTF8_CHAR = "[%z\1-\127\192-\255][\128-\191]*"

local APOSTROPHES = {
  ["'"] = true, ["`"] = true, ["\226\128\153"] = true, ["\226\128\152"] = true,   -- ’ ‘
  ["\202\188"] = true, ["\194\180"] = true,                                     -- ʼ ´
}
-- Не буквы и не цифры — в Code.gs они тоже разделяют слова: знаки U+0080–U+00BF
-- (« » - неразрывный пробел…), × и ÷, всё из U+2000–U+2FFF (— – “ ” … → № …)
-- и знаки препинания U+3000–U+303F.
local function IsSeparator(ch)
  local b1, b2 = ch:byte(1, 2)
  return b1 == 194 or b1 == 226 or (b1 == 195 and (b2 == 151 or b2 == 183)) or (b1 == 227 and b2 == 128)
end

-- Нормальная форма имени не меняется — запоминаем: списки, подсказки и «Попытки» нормализуют одни и те же названия
-- сотни раз за пересчёт (по строке на букву — это и время, и мусор; 3.0.13). Больше NORM_KEEP имён — забываем все.
local normMemo, normMemoN, NORM_KEEP = {}, 0, 4000

local function Norm(s)
  if s == nil then
    return ""
  end
  local key = tostring(s)
  local hit = normMemo[key]
  if hit then
    return hit
  end
  local out = {}
  for ch in Lower(key):gmatch(UTF8_CHAR) do
    if APOSTROPHES[ch] then
      -- «Н'Зот» → «нзот», как в таблице
    elseif #ch == 1 then
      out[#out + 1] = ch:find("^[0-9a-z]$") and ch or " "
    else
      out[#out + 1] = IsSeparator(ch) and " " or ch
    end
  end
  local result = (table.concat(out):gsub(" +", " "):match("^ ?(.-) ?$"))
  if normMemoN >= NORM_KEEP then
    normMemo, normMemoN = {}, 0
  end
  normMemo[key], normMemoN = result, normMemoN + 1
  return result
end
ns.Norm = Norm

local function CharLen(s)
  return select(2, s:gsub("[^\128-\191]", ""))
end

local function Split(s)
  local words = {}
  for w in s:gmatch("[^ ]+") do
    words[#words + 1] = w
  end
  return words
end

local function WordSet(words)
  local set = {}
  for _, w in ipairs(words) do
    set[w] = true
  end
  return set
end

-- Имя, разобранное на слова один раз (список строится заново при каждом обновлении окна).
local prepared = {}

local function Prepare(name)
  local p = prepared[name]
  if not p then
    local words = Split(name)
    p = { name = name, words = words, set = WordSet(words), len = CharLen(name) }
    prepared[name] = p
  end
  return p
end

local function Subset(words, set)
  for i = 1, #words do
    if not set[words[i]] then
      return false
    end
  end
  return true
end

-- nameMatches_(): «Фиракк» в таблице совпадает с «Фиракк Пылающий» из игры;
-- loose (ручная отметка) — хватает одного слова. a — из игры, b — из таблицы.
local function MatchPrepared(a, b, loose)
  if a.name == "" or b.name == "" then
    return false
  end
  if a.name == b.name then
    return true
  end
  if b.len >= 4 and Subset(b.words, a.set) then
    return true
  end
  local minWords = (loose and a.len >= 4) and 1 or 2
  return #a.words >= minWords and Subset(a.words, b.set)
end

local function Chars(s)
  local list = {}
  for ch in s:gmatch(UTF8_CHAR) do
    list[#list + 1] = ch
  end
  return list
end

-- sameWord_(): одно слово в разных падежах («Склеп Аркавона» ↔ «Склепа Аркавона»).
local function SameWord(a, b)
  if a == b then
    return true
  end
  local ca, cb = Chars(a), Chars(b)
  local i = 0
  while i < #ca and i < #cb and ca[i + 1] == cb[i + 1] do
    i = i + 1
  end
  return i >= math.max(4, math.min(#ca, #cb) - 2)
end

local PLACE_STOP_WORDS = {
  ["любой"] = true, ["любые"] = true, ["все"] = true, ["всех"] = true, ["босс"] = true,
  ["боссы"] = true, ["боссов"] = true, ["any"] = true, ["boss"] = true, ["bosses"] = true, ["the"] = true,
}

local function PlaceWords(text)
  local words = {}
  for _, w in ipairs(Split(Norm(text))) do
    if CharLen(w) >= 3 and not PLACE_STOP_WORDS[w] then
      words[#words + 1] = w
    end
  end
  return words
end

local function Covers(xs, ys)
  for _, x in ipairs(xs) do
    local found = false
    for _, y in ipairs(ys) do
      if SameWord(x, y) then
        found = true
        break
      end
    end
    if not found then
      return false
    end
  end
  return true
end

local function PlaceMentioned(a, b)
  if type(a) ~= "table" or type(b) ~= "table" or #a == 0 or #b == 0 then
    return false
  end
  return Covers(a, b) or Covers(b, a)
end

---------------------------------------------------------------------------
-- Запись журнала ↔ строка списка (rowMatch_ и markInWorld_ в Code.gs)
---------------------------------------------------------------------------
local KIND_FITS = {
  raid = { raid = true, manual = true },
  dungeon = { party = true, scenario = true, manual = true },
  world = { world = true, manual = true },
  rare = { world = true, manual = true },   -- рар приходит из игры как мировой босс
}

-- Строки с раздельными сохранениями (item.sep от программы): какие сложности убиты.
ns.PARTS = { "N", "H", "M" }
local PART_OF_DIFFICULTY = { [14] = "N", [15] = "H", [16] = "M" }

local function AddKilledParts(killed, text)
  for part in tostring(text):gmatch("[NHM]") do
    killed[part] = true
  end
end

-- Запись без подходящей сложности (ручная отметка) закрывает все.
local function AddRecordPart(killed, rec)
  local part = PART_OF_DIFFICULTY[tonumber(rec.difficultyID)]
  if part then
    killed[part] = true
  else
    for _, p in ipairs(ns.PARTS) do
      killed[p] = true
    end
  end
end

local function CountPartsLeft(killed)
  local n = 0
  for _, p in ipairs(ns.PARTS) do
    if not killed[p] then
      n = n + 1
    end
  end
  return n
end

-- d — DifficultyID, при которых строка засчитывается (пусто — любая сложность).
-- Неизвестную игре сложность обычная строка принимает, «Любой босс …» — нет.
local function DifficultyFits(item, rec, strict, known)
  local d = item.d
  if type(d) ~= "table" or #d == 0 then
    return true
  end
  local id = tonumber(rec.difficultyID)
  if not id or not known[id] then
    return not strict
  end
  for _, x in ipairs(d) do
    if x == id then
      return true
    end
  end
  return false
end

local function Fits(item, rec, recName, known)
  local fits = KIND_FITS[item.kind]
  if not fits or not fits[rec.kind] then
    return false
  end
  local manual = rec.kind == "manual"
  local named = false
  -- номер боя из игры (ENCOUNTER_END / BOSS_KILL) — надёжнее имени: Blizzard пишет имена по-разному («Галеон» / «Галлеон»)
  local enc = tonumber(rec.encounterID)
  if enc and type(item.e) == "table" then
    for i = 1, #item.e do
      if tonumber(item.e[i]) == enc then
        named = true
        break
      end
    end
  end
  local names = type(item.names) == "table" and item.names or {}
  for i = 1, not named and #names or 0 do
    if MatchPrepared(recName, Prepare(names[i]), manual) then
      named = true
      break
    end
  end
  if item.kind == "world" or item.kind == "rare" or manual then
    return named   -- мировые боссы и ручная отметка: сложность не проверяется
  end
  if named and DifficultyFits(item, rec, false, known) then
    return true
  end
  if item.any and DifficultyFits(item, rec, true, known) then
    if item.tw then
      return true
    end
    local where = PlaceWords(rec.instance)
    local aw = type(item.aw) == "table" and item.aw or {}
    return PlaceMentioned(where, aw[1]) or PlaceMentioned(where, aw[2])
  end
  return false
end

---------------------------------------------------------------------------
-- Список для текущего персонажа
---------------------------------------------------------------------------
local normCache = setmetatable({}, { __mode = "k" })

local function RecordName(rec)
  local n = normCache[rec]
  if not n then
    n = Prepare(Norm(rec.boss))
    normCache[rec] = n
  end
  return n
end

local function KnownIds(data)
  if not data._known then
    local known = {}
    for _, id in ipairs(type(data.known) == "table" and data.known or {}) do
      if tonumber(id) then
        known[tonumber(id)] = true
      end
    end
    data._known = known
  end
  return data._known
end

local function FindCharacter(data, player)
  if not player.name then
    return nil
  end
  local keys = { [Norm(player.name)] = true }
  if player.realm then
    keys[Norm(player.name .. "-" .. player.realm)] = true
    keys[Norm(player.name .. "-" .. player.realm:gsub(" ", ""))] = true
  end
  for _, ch in ipairs(data.chars) do
    if type(ch) == "table" then
      for _, key in ipairs(type(ch.keys) == "table" and ch.keys or {}) do
        if keys[key] then
          return ch
        end
      end
    end
  end
  return nil
end

--[[
Что осталось текущему персонажу:
  state = "nodata" — программа ещё не прислала список;
  state = "nochar" — персонажа нет в таблице;
  state = "ok"     — items = { { item = строка, done = убит после обновления списка, by = запись }, … }
                     (строки «Да» сюда не входят), left — сколько осталось, total — сколько всего строк.
generated — когда список взят из таблицы;
afterReset — «Сброс недели» нажат уже после этого: строки «Да» снова в списке;
notReset — на этой неделе «Сброса недели» не было: в таблице могут остаться «Да» прошлой недели.
]]
local cacheKey, cacheResult

-- Есть ли в списке рары: откат зависит от времени, такой список устаревает сам — номер минуты в ключах кэшей.
local function RareMinute(data)
  if data._hasRare == nil then
    data._hasRare = false
    for _, ch in ipairs(type(data.chars) == "table" and data.chars or {}) do
      for _, item in ipairs(type(ch) == "table" and type(ch.items) == "table" and ch.items or {}) do
        if type(item) == "table" and item.kind == "rare" then
          data._hasRare = true
        end
      end
    end
  end
  return data._hasRare and math.floor(time() / 60) or 0
end

-- Сколько секунд рар ещё недоступен после убийства в момент t (0 — уже можно). every — откат из таблицы:
-- "daily" — ежедневный сброс игры, "weekly" — недельный, число — секунды с убийства.
local function RareWait(t, every, now, weekEnd)
  if every == "weekly" then
    return weekEnd and t >= weekEnd - WEEK and weekEnd - now or 0
  end
  local seconds = tonumber(every)
  if seconds then
    return math.max(0, t + seconds - now)
  end
  local api = C_DateAndTime and C_DateAndTime.GetSecondsUntilDailyReset
  local ok, untilReset = false, nil
  if api then
    ok, untilReset = pcall(api)
  end
  if not ok or (issecretvalue and issecretvalue(untilReset)) or not tonumber(untilReset) then
    return math.max(0, t + 86400 - now)   -- игра не сказала, когда сброс: сутки с убийства
  end
  untilReset = tonumber(untilReset)
  return t >= now + untilReset - 86400 and untilReset or 0
end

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

function ns.GetRemaining()
  local data = MountSheetSyncSheet
  if type(data) ~= "table" or type(data.chars) ~= "table" then
    return { state = "nodata" }
  end
  local player = ns.GetPlayer()
  local weekEnd = ns.WeekEnd()
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local last = kills[#kills]
  local key = table.concat({ tostring(data), tostring(data.generated), tostring(data.resetAt), player.key or "?",
    tostring(weekEnd), #kills, last and tostring(last.id) or "", RareMinute(data), ns.HiddenText() or "" }, "|")   -- и «Скрыть»
  if key == cacheKey then
    return cacheResult
  end
  local result = ns.BuildRemaining(data, player, weekEnd, kills)
  cacheKey, cacheResult = key, result
  return result
end

-- Выборки из журнала убийств (порядок журнала сохранён), одна на его состояние: тот же журнал, столько же записей,
-- та же последняя. Раньше «Попытки» на каждый маунт проходили весь журнал (и ещё раз на каждого персонажа строки):
-- 100 маунтов, 6 персонажей и 400 записей — ~40 мс в имитации, в игре — заметный рывок при входе в подземелье и
-- раз в минуту при рарах в списке (3.0.13). KILL_KEEP — какие записи берёт выборка, key — её параметр.
local killView = {}
local KILL_KEEP = {
  after = function(rec, t) return (tonumber(rec.time) or 0) > t end,   -- новее списка из таблицы
  coin = function(rec) return rec.coin and true or false end,          -- бонусные броски
  reset = function(rec, weekEnd) return rec.kind == "reset" and rec.weekEnd == weekEnd end,
  -- by (персонаж списка) — ниже, после RecordBy
}

local function KillsWhere(kills, slot, key)
  local v = killView
  local last = kills[#kills]
  if v.kills ~= kills or v.n ~= #kills or v.last ~= last then
    v = { kills = kills, n = #kills, last = last }
    killView = v
  end
  v[slot] = v[slot] or {}
  local list = v[slot][key]
  if not list then
    list = {}
    local keep = KILL_KEEP[slot]
    for _, rec in ipairs(kills) do
      if keep(rec, key) then
        list[#list + 1] = rec
      end
    end
    v[slot][key] = list
  end
  return list
end

-- Последний «Сброс недели» этой недели в журнале (его мог нажать любой персонаж аккаунта).
local function ResetTime(kills, weekEnd)
  local last
  if weekEnd then
    for _, rec in ipairs(KillsWhere(kills, "reset", weekEnd)) do
      local t = tonumber(rec.time)
      if t and (not last or t > last) then
        last = t
      end
    end
  end
  return last
end

-- Строка маунта одной фракции (в каталоге имя кончается на «[Орда]» / «[Альянс]») у персонажа другой фракции.
-- Фракцию персонажа запоминает Collection.lua при входе (c.faction); не знаем её — строку показываем.
-- Маунт с двойником у другой фракции (номера журнала маунтов): строка каталога одна на обе стороны — Альянсу с тех же
-- боссов падает свой мамонт, а в коллекции аккаунта они считаются одним. Такую строку не прячем и показываем без пометки.
local SIDE_MARKS = { ["[Орда]"] = "Horde", ["[Альянс]"] = "Alliance" }
ns.SIDE_TWINS = { [287] = 286, [286] = 287 }   -- Большой черный боевой мамонт (Склеп Аркавона): Орда / Альянс
local function OtherSide(item, key)
  if ns.SIDE_TWINS[tonumber(item.id) or 0] then
    return false
  end
  local mount = type(item.mount) == "string" and item.mount or ""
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
  for mark, side in pairs(SIDE_MARKS) do
    if side ~= faction and mount:sub(-#mark) == mark then
      return true
    end
  end
  return false
end

-- ch — строка персонажа из таблицы, если она уже известна (список всех персонажей), иначе ищется по player.
function ns.BuildRemaining(data, player, weekEnd, kills, ch)
  local result = { generated = tonumber(data.generated) }
  local resetT = ResetTime(kills, weekEnd)
  result.afterReset = resetT ~= nil and (not result.generated or result.generated < resetT)
  if weekEnd and not resetT then
    -- сброс мог прийти и с другого компьютера или аккаунта — тогда о нём знает таблица
    local resetAt = tonumber(data.resetAt)
    result.notReset = not (resetAt and resetAt >= weekEnd - WEEK - 3600)
  end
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
  local hidden = ns.NotFarmed and ns.NotFarmed(player.key, tonumber(data.generated)) or {}
  local again = ns.FarmAgain and ns.FarmAgain(player.key, tonumber(data.generated)) or {}
  local afterReset = result.afterReset
  local skip = ns.HiddenKinds()   -- «Скрыть»: только показ
  local items, left, total = {}, 0, 0
  local now = time()
  -- строки персонажа: из списка и те «не фармлю» (ch.off), что в игре уже вернули, а программа ещё не видела;
  -- result.off — что этот персонаж не фармит (для меню и сетки «Все персонажи»)
  local source, off = type(ch.items) == "table" and ch.items or {}, {}
  if #hidden > 0 then
    for _, item in ipairs(source) do
      if type(item) == "table" and ns.IsNotFarmed(hidden, item) and not OtherSide(item, player.key) then
        off[#off + 1] = item
      end
    end
  end
  if type(ch.off) == "table" and #ch.off > 0 then
    local copied
    for _, item in ipairs(ch.off) do
      if type(item) == "table" and not OtherSide(item, player.key) then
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
  result.off = off
  local marked = {}
  for _, item in ipairs(source) do
    if type(item) == "table" and OtherSide(item, player.key) then
      -- маунт другой фракции («… [Орда]»): этому персонажу он не выпадет — ни в списке, ни в счёте
    elseif type(item) == "table" and skip[item.kind] and item.src ~= "reward" then
      -- скрыто кнопкой «Скрыть» (вкладка «Осталось»): ни в списке, ни в счёте, пока игрок не вернёт
    elseif type(item) == "table" and item.kind == "rare" then
      -- откат свой, неделя ни при чём: последнее убийство этим персонажем из всего журнала. Рары «100 %» и фарм мобов
      -- (item.group) показываем своими группами, но не считаем: это не «убить на этой неделе»
      local counts = item.group ~= "guaranteed" and item.group ~= "mobs"
      if counts then
        total = total + 1
      end
      local by, byTime
      for _, rec in ipairs(kills) do
        local t = tonumber(rec.time) or 0
        if rec.kind ~= "reset" and rec.kind ~= "mount" and (not byTime or t > byTime)
          and (rec.charKey == player.key or (not rec.charKey and rec.char == player.name))
          and Fits(item, rec, RecordName(rec), known) then
          by, byTime = rec, t
        end
      end
      local wait = by and RareWait(byTime, item.every, now, weekEnd) or 0
      items[#items + 1] = { item = item, done = wait > 0, by = by, again = wait > 0 and wait or nil }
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
    elseif type(item) == "table" and not ns.IsNotFarmed(hidden, item) then
      -- достижения и награды показываем, но не считаем: их не убить
      local counts = item.src ~= "reward"
      if counts then
        total = total + 1
      end
      if not item.y or afterReset then
        local by
        for _, rec in ipairs(recs) do
          if Fits(item, rec, RecordName(rec), known) then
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
  end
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
local allKey, allResult

function ns.GetAllRemaining()
  local data = MountSheetSyncSheet
  if type(data) ~= "table" or type(data.chars) ~= "table" then
    return {}
  end
  local player = ns.GetPlayer()
  local weekEnd = ns.WeekEnd()
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local last = kills[#kills]
  local key = table.concat({ tostring(data), tostring(data.generated), tostring(data.resetAt), player.key or "?",
    tostring(weekEnd), #kills, last and tostring(last.id) or "", RareMinute(data), ns.HiddenText() or "" }, "|")
  if key == allKey then
    return allResult
  end
  -- персонажи этого аккаунта (класс и GUID) по ключу, как в таблице
  local byKey = {}
  for _, c in pairs(db and type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" and c.name then
      local realm = tostring(c.realm or "")
      byKey[Norm(c.name .. "-" .. realm)] = c
      byKey[Norm(c.name .. "-" .. (realm:gsub(" ", "")))] = c
      local short = Norm(c.name)   -- в таблице ключ обычно просто имя листа
      byKey[short] = byKey[short] or c
    end
  end
  local current = FindCharacter(data, player)
  local list = {}
  for _, ch in ipairs(data.chars) do
    if type(ch) == "table" then
      local known
      for _, k in ipairs(type(ch.keys) == "table" and ch.keys or {}) do
        if byKey[k] then
          known = byKey[k]
          break
        end
      end
      local who
      if ch == current then
        who = player
      elseif known then
        who = { name = known.name, realm = known.realm, key = known.guid or (known.name .. "-" .. tostring(known.realm or "?")) }
      else
        who = { name = ch.name, key = "?" }   -- персонаж с другого аккаунта: его записей здесь нет
      end
      list[#list + 1] = {
        who = who,
        name = tostring(ch.name or who.name or "?"),
        classFile = known and known.classFile or nil,
        current = ch == current,
        r = ns.BuildRemaining(data, who, weekEnd, kills, ch),
      }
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
  allKey, allResult = key, list
  return list
end

-- Сводка «кому что осталось»: { { kind, item, names = { имя, … }, done = { [имя] = true } }, … } — строки, которые хоть у кого-то ещё
-- не убиты; одна на босса + сложность + маунт. Порядок: ns.KIND_ORDER, потом у кого больше персонажей, потом босс.
local summaryFor, summaryResult
local summaryKey = setmetatable({}, { __mode = "k" })   -- строка таблицы → её ключ (строки живут до /reload)

function ns.GetSummary()
  local all = ns.GetAllRemaining()
  if all == summaryFor then
    return summaryResult
  end
  local rows, byKey = {}, {}
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      for _, entry in ipairs(c.r.items) do
        local it = entry.item
        local k = summaryKey[it]
        if not k then
          k = table.concat({ tostring(it.kind), Norm(it.boss), Norm(it.diff), Norm(it.mount) }, "|")
          summaryKey[it] = k
        end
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
          row.done[c.name] = true   -- убит на этой неделе; у кого строки нет совсем, тот её не фармит
        else
          row.names[#row.names + 1] = c.name
          row.total = row.total + (entry.partsLeft or 1)
          if entry.killed then
            row.killed = row.killed or {}
            row.killed[c.name] = entry.killed
          end
        end
      end
    end
  end
  -- убит и уже отмечен программой (r.marked): в сетке это «убит», а не «не фармит». Строки может ещё не быть
  -- (её убили все, кто фармит): тогда она заводится здесь — иначе «не фармлю» остальных делало её «никто не фармит»,
  -- убившие пропадали из меню «Кто фармит», а в клетке у них был крестик (3.0.12)
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      for _, it in ipairs(c.r.marked or {}) do
        local k = summaryKey[it]
        if not k then
          k = table.concat({ tostring(it.kind), Norm(it.boss), Norm(it.diff), Norm(it.mount) }, "|")
          summaryKey[it] = k
        end
        local row = byKey[k]
        if row == nil then
          row = { kind = ns.GroupOf(it), item = it, names = {}, total = 0, done = {} }
          byKey[k] = row
          rows[#rows + 1] = row
        end
        if row then
          row.done[c.name] = true
        end
      end
    end
  end
  -- кто строку не фармит (галочка «Фармлю» снята): row.off; строка, которую не фармит никто, — row.offOnly
  -- (в сетке — только с настройкой «показывать, что никто не фармит»)
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      for _, it in ipairs(c.r.off or {}) do
        local k = summaryKey[it]
        if not k then
          k = table.concat({ tostring(it.kind), Norm(it.boss), Norm(it.diff), Norm(it.mount) }, "|")
          summaryKey[it] = k
        end
        local row = byKey[k]
        if row == nil then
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
  local open = {}
  for _, row in ipairs(rows) do
    if #row.names > 0 then
      open[#open + 1] = row
    elseif row.off then
      -- убивать на этой неделе некому, но кто-то строку не фармит: в сетке — только с настройкой «показывать, что никто
      -- не фармит», серой, чтобы правым щелчком можно было включить «Фармлю» ещё кому-то. Не фармит никто — offOnly;
      -- убили все, кто фармит, — idle (у них черта, у остальных крестик; 3.0.13). Убили все, и фармят все, — не в сетке
      if next(row.done) == nil then
        row.offOnly = true
      else
        row.idle = true
      end
      open[#open + 1] = row
    end
  end
  rows = open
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
    return tostring(a.item.boss) < tostring(b.item.boss)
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

---------------------------------------------------------------------------
-- Счётчик попыток (таблица программы 2.8+: строки «mounts» в списке)
---------------------------------------------------------------------------
-- В строке: те же поля, что у строк «Осталось» (имена босса, d — сложности), n — попыток по таблице на момент
-- списка, p — шанс за попытку. Убийства после списка аддон досчитывает сам — так в чате и в подсказке
-- уже есть попытка, которую программа ещё не отправила.

-- Попытка ли эта запись для строки: ручная отметка (без сложности) — только для мировых боссов, как в программе.
local function IsAttempt(m, rec, recName, known)
  if rec.kind == "manual" and m.kind ~= "world" and m.kind ~= "rare" then
    return false
  end
  return Fits(m, rec, recName, known)
end

-- Маунт уже собран (игра знает его ID) — счётчик ему больше не нужен.
local function Collected(m)
  local id = tonumber(m.id)
  if not id or not C_MountJournal or not C_MountJournal.GetMountInfoByID then
    return false
  end
  local ok, _, _, _, _, _, _, _, _, _, _, isCollected = pcall(C_MountJournal.GetMountInfoByID, id)
  return ok and isCollected == true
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

-- Перевод из names в SheetData.lua; нет языка — английский (но не вместо русского).
local function Translated(want, key)
  local data = MountSheetSyncSheet
  local names = type(data) == "table" and type(data.names) == "table" and data.names or nil
  local words = names and (names[want] or (want ~= "ru" and names.en)) or nil
  local v = type(words) == "table" and words[key] or nil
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

-- Совет по фарму из каталога (Tips.lua) на языке аддона; нет на нём — по-английски, потом по-русски.
-- Выключается в настройках (db.tips == false).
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

local function CountNow(m, data, kills, known)
  local generated = tonumber(data.generated) or 0
  local n = tonumber(m.n) or 0
  -- число поправили в игре, а программа списка с ним ещё не прислала: считаем от правки
  local db = MountSheetSyncDB
  local edits = type(db) == "table" and type(db.attemptEdits) == "table" and db.attemptEdits or nil
  local key = edits and ns.AttemptKey(m)
  local edit = key and edits[key]
  if type(edit) == "table" then
    if (tonumber(edit.time) or 0) >= generated and tonumber(edit.n) then
      n, generated = tonumber(edit.n), tonumber(edit.time)
    else
      edits[key] = nil   -- список новее правки: в нём уже её число
    end
  end
  -- правка не старше списка (edit.time >= data.generated): её записи — среди записей новее списка
  for _, rec in ipairs(KillsWhere(kills, "after", tonumber(data.generated) or 0)) do
    if (tonumber(rec.time) or 0) > generated and IsAttempt(m, rec, RecordName(rec), known) then
      n = n + 1
    end
  end
  return n
end

-- 1 − (1 − p)^n: «31%», «4,9%» (меньше 10 % — с десятой; десятичный знак — L.decimal языка аддона).
function ns.FormatChance(n, p)
  local v = (1 - (1 - p) ^ n) * 100
  local text = v < 10 and string.format("%.1f", v) or string.format("%d", math.floor(v + 0.5))
  text = text:gsub("%.0$", "")
  if L.decimal == "," then
    text = text:gsub("%.", ",")
  end
  return text .. "%"
end

-- Шанс выпадения за одно убийство, 0..1 → «1%», «0,5%» (тот же вид, что у ns.FormatChance); nil — шанса нет.
function ns.FormatDropChance(p)
  p = tonumber(p)
  if not p or p <= 0 then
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
    if p and p > 0 and p < 1 and IsAttempt(m, rec, recName, known) and not Collected(m) then
      local n = CountNow(m, data, kills, known)
      if (tonumber(rec.time) or 0) <= (tonumber(data.generated) or 0) then
        n = n + 1   -- запись старше списка (часы?) — эту попытку таблица ещё не видела
      end
      out[#out + 1] = { name = MountName(m), n = n, p = p }
    end
  end
  return out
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
          return true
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
      for _, n in ipairs(m.npcs) do
        if tonumber(n) == npc then
          return m.boss
        end
      end
    end
  end
  return nil
end

-- Персонаж из списка — тот, кто сделал запись (имена записи нормализуются один раз на запись).
local whoCache = setmetatable({}, { __mode = "k" })

local function RecordBy(ch, rec)
  local keys = type(ch.keys) == "table" and ch.keys or {}
  local who = whoCache[rec]
  if not who then
    who = { [Norm(rec.char)] = true }
    if rec.realm then
      who[Norm(tostring(rec.char) .. "-" .. tostring(rec.realm))] = true
    end
    whoCache[rec] = who
  end
  for _, k in ipairs(keys) do
    if who[k] then
      return true
    end
  end
  return false
end
KILL_KEEP.by = function(rec, ch) return RecordBy(ch, rec) end   -- записи этого персонажа списка (KillsWhere)
KILL_KEEP.rare = function(rec, ch) return KIND_FITS.rare[rec.kind] and RecordBy(ch, rec) or false end   -- …которые могут подойти рару

-- Строки персонажей по маунту, один раз на список из таблицы: [kind|маунт] = { { ch, item }, … }
-- (у персонажа — первая такая строка). Без него вкладка «Попытки» нормализовала бы имена сотни тысяч раз.
local function MountIndex(data)
  if not data._byMount then
    local index = {}
    for _, ch in ipairs(type(data.chars) == "table" and data.chars or {}) do
      local seen = {}
      for _, item in ipairs(type(ch) == "table" and type(ch.items) == "table" and ch.items or {}) do
        if type(item) == "table" then
          local k = tostring(item.kind) .. "|" .. Norm(item.mount)
          if not seen[k] then
            seen[k] = true
            index[k] = index[k] or {}
            index[k][#index[k] + 1] = { ch = ch, item = item }
          end
        end
      end
    end
    data._byMount = index
  end
  return data._byMount
end

-- Сколько персонажей из таблицы ещё не убивали этого босса на этой неделе (строка с этим маунтом у них есть).
local function CharactersLeft(m, data, kills, known, weekEnd)
  local resetT = ResetTime(kills, weekEnd)
  local afterReset = resetT ~= nil and (not tonumber(data.generated) or tonumber(data.generated) < resetT)
  local left = 0
  for _, e in ipairs(MountIndex(data)[tostring(m.kind) .. "|" .. Norm(m.mount)] or {}) do
    local done = e.item.y and not afterReset
    if e.item.kind == "rare" then
      local now = time()
      for _, rec in ipairs(KillsWhere(kills, "rare", e.ch)) do
        if rec.kind ~= "reset" and rec.kind ~= "mount" and Fits(e.item, rec, RecordName(rec), known)
          and RareWait(tonumber(rec.time) or 0, e.item.every, now, weekEnd) > 0 then
          done = true
          break
        end
      end
    elseif not done and weekEnd then
      local killed = e.item.sep and {} or nil
      if killed and e.item.k and not afterReset then
        AddKilledParts(killed, e.item.k)
      end
      for _, rec in ipairs(KillsWhere(kills, "by", e.ch)) do
        if rec.weekEnd == weekEnd and Fits(e.item, rec, RecordName(rec), known) then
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
    if not done then
      left = left + 1
    end
  end
  return left
end

-- Подсказка юнита обновляется много раз, пока на НИП наведена мышь: ответ по имени запоминаем, пока не
-- поменялись список из таблицы, журнал убийств, коллекция или неделя (иначе на каждый показ — проход по журналу).
local hintCache, hintStamp = {}, {}
local hintCount = 0

local function SameStamp(data, kills, weekEnd, collected)
  local last = kills[#kills]
  return hintStamp.minute == RareMinute(data) and hintStamp.data == data and hintStamp.generated == data.generated and hintStamp.kills == #kills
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
  local collected = db0 and type(db0.collection) == "table" and db0.collection.collected or nil
  if not SameStamp(data, kills0, weekEnd0, collected) then
    hintCache, hintCount = {}, 0
    hintStamp = { lang = ns.CurrentLanguage(), data = data, generated = data.generated, kills = #kills0, last = kills0[#kills0], weekEnd = weekEnd0,
                  collected = collected, minute = RareMinute(data) }
  end
  npc = tonumber(npc)
  local cacheKey = npc and npc > 0 and (bossName .. "|" .. npc) or bossName
  local cached = hintCache[cacheKey]
  if cached then
    return cached
  end
  local out = ns.BossHintNow(bossName, data, npc)
  if hintCount < 200 then   -- имён за неделю немного; на всякий случай не копим без конца
    hintCache[cacheKey] = out
    hintCount = hintCount + 1
  end
  return out
end

function ns.BossHintNow(bossName, data, npc)
  npc = tonumber(npc)
  local want = Prepare(Norm(bossName))
  local db = ns.GetDB()
  local kills = db and db.kills or {}
  local known = KnownIds(data)
  local weekEnd = ns.WeekEnd and ns.WeekEnd()
  local out = {}
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    local mine = p and ns.RowHasNpc(m, npc)
    if p and p > 0 and p < 1 and mine ~= false and Collected(m) then
      if mine then
        out[#out + 1] = { name = MountName(m), kind = m.kind, have = true }
      end
    elseif p and p > 0 and p < 1 and mine ~= false then
      local named = mine or false
      for _, n in ipairs(not named and type(m.names) == "table" and m.names or {}) do
        if MatchPrepared(want, Prepare(n), false) then
          named = true
          break
        end
      end
      if named then
        out[#out + 1] = { name = MountName(m), kind = m.kind, n = CountNow(m, data, kills, known), p = p,
          left = CharactersLeft(m, data, kills, known, weekEnd), diff = m.diff }
      end
    end
  end
  -- собранное по таблице (data.had, программа 2.10.2 шлёт и его `npcs`): маунт этого существа уже в коллекции
  for _, m in ipairs(type(data.had) == "table" and data.had or {}) do
    if ns.RowHasNpc(m, npc) then
      out[#out + 1] = { name = MountName(m), kind = m.kind, have = true }
    end
  end
  return out
end

-- Вкладка «Попытки»: несобранные маунты со счётчиком { name, n, p, left, diff, kind, boss, id }.
-- keep — номер маунта, который оставить, хоть игра уже и числит его собранным: к NEW_MOUNT_ADDED он уже собран
-- (3.0.11; без этого выпавший маунт не находился в списке — ни строки «выпал с попытки», ни записи во «Выпавших»).
-- Пересчёт — только когда поменялись список, журнал, неделя или коллекция (тот же признак, что у подсказки).
local attemptsStamp, attemptsResult

function ns.GetAttemptsList(keep)
  keep = tonumber(keep)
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
    tostring(weekEnd), tostring(db and type(db.collection) == "table" and db.collection.collected), RareMinute(data), ns.CurrentLanguage(), tostring(keep) }, "|")
  if stamp == attemptsStamp then
    return attemptsResult
  end
  local out = {}
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    if p and p > 0 and p < 1 and ((keep and tonumber(m.id) == keep) or not Collected(m)) then
      local n = CountNow(m, data, kills, known)
      -- бонусные броски этого маунта в журнале (3.0.7): сколько из попыток — «монетки»
      local coins = 0
      for _, rec in ipairs(KillsWhere(kills, "coin", true)) do
        if IsAttempt(m, rec, RecordName(rec), known) then
          coins = coins + 1
        end
      end
      out[#out + 1] = { name = MountName(m), n = n, p = p, left = CharactersLeft(m, data, kills, known, weekEnd), diff = m.diff, kind = m.kind, boss = ns.Shown(m, "boss"), id = m.id, je = m.je, im = m.im, raw = m, coins = coins }
    end
  end
  table.sort(out, function(a, b)
    if a.n * a.p > b.n * b.p then
      return true
    elseif a.n * a.p < b.n * b.p then
      return false
    else
      return a.name < b.name
    end
  end)
  attemptsStamp, attemptsResult = stamp, out
  return out
end

-- Вкладка «Выпавшие»: маунты списка, которые выпали, пока стоит аддон, { id, name, boss, n, p, time, char, group }, новые сверху;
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
  for _, m in ipairs(data.mounts) do
    local p = type(m) == "table" and tonumber(m.p)
    if p and p > 0 and p < 1 and tonumber(m.id) then
      byId[tonumber(m.id)] = m
    end
  end
  local kills = db.kills or {}
  local known = KnownIds(data)
  local out, seen = {}, {}
  local function Add(id, n, when, char)
    local m = byId[id]
    if m and not seen[id] then
      seen[id] = true
      out[#out + 1] = { id = id, name = MountName(m), boss = ns.Shown(m, "boss"), p = tonumber(m.p),
        n = tonumber(n) or CountNow(m, data, kills, known), time = tonumber(when) or 0, char = char, group = ns.GroupOf(m) }
    end
  end
  for id, d in pairs(type(db.drops) == "table" and db.drops or {}) do
    if type(d) == "table" then
      Add(tonumber(id), d.n, d.time, d.char)
    end
  end
  for i = #kills, 1, -1 do
    local rec = kills[i]
    if rec.kind == "mount" and tonumber(rec.mountID) then
      Add(tonumber(rec.mountID), nil, rec.time, rec.char)
    end
  end
  -- собранное раньше, чем аддон начал запоминать выпадения (data.had, программа 2.10.2): без даты и персонажа,
  -- попытки — сколько записано в таблице, а где там 0 — с какой попытки выпал по Rarity (если он включён)
  local finds = ns.RarityFinds and ns.RarityFinds() or {}
  local names = {}
  for _, d in ipairs(out) do
    names[d.name] = true
  end
  for _, m in ipairs(type(data.had) == "table" and data.had or {}) do
    local p = type(m) == "table" and tonumber(m.p)
    local id = p and tonumber(m.id)
    local name = p and MountName(m)
    if p and p > 0 and p < 1 and not (id and seen[id]) and not names[name] then
      if id then
        seen[id] = true
      end
      names[name] = true
      local n = tonumber(m.n) or 0
      local rarity = n == 0 and id and finds[id] or nil
      out[#out + 1] = { id = id, name = name, boss = ns.Shown(m, "boss"), p = p, n = rarity or n, time = 0, old = true, rarity = rarity and true or nil,
        group = ns.GroupOf(m) }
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
function ns.NotFarmed(charKey, generated)
  local db = ns.GetDB()
  local all = db and type(db.notFarmed) == "table" and db.notFarmed or nil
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

-- «Снова фармлю», которое таблица ещё не видела (устроено как ns.NotFarmed).
function ns.FarmAgain(charKey, generated)
  local db = ns.GetDB()
  local all = db and type(db.farmAgain) == "table" and db.farmAgain or nil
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

function ns.IsNotFarmed(hidden, item)
  for _, e in ipairs(hidden) do
    if e.list == item.kind then
      if e.scope == "place" then
        if e.place and Norm(e.place) == Norm(item.place) then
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

---------------------------------------------------------------------------
-- Текст для окна и чата
---------------------------------------------------------------------------
function ns.KindTitle(kind)
  return L["kind_" .. kind]
end
ns.KIND_ORDER = { "raid", "dungeon", "world", "rare", "guaranteed", "mobs", "reward" }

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
  local id = instanceByEncounter[je] or instanceByMap[tonumber(item.im)]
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
  return item.kind
end

-- «|» в тексте ячейки игра приняла бы за код цвета — удваиваем его.
local function Safe(value)
  if value == nil then
    return ""
  end
  return (tostring(value):gsub("|", "||"))
end

local DONE_ICON = "|TInterface\\RaidFrame\\ReadyCheck-Ready:12:12|t "

function ns.FormatRemaining(entry)
  local item = entry.item
  local boss = Safe(ns.Shown(item, "boss")) ~= "" and Safe(ns.Shown(item, "boss")) or "?"
  local diff = Safe(item.diff)
  if entry.killed and not entry.done then
    local left = {}
    for _, p in ipairs(ns.PARTS) do
      if not entry.killed[p] then
        left[#left + 1] = p
      end
    end
    diff = table.concat(left, ", ")
  end
  if entry.done then
    local tail = entry.again and string.format(L.left_again, ns.FormatDuration(entry.again)) or L.left_done
    return DONE_ICON .. "|cff8c8c8c" .. boss .. (diff ~= "" and (" (" .. diff .. ")") or "")
      .. tail .. "|r"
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
  return string.format(L.when_date, date("%d.%m", stamp), clock)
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
  ns.Print(string.format(L.print_left, Safe(r.name), r.left, r.total, ns.FormatWhen(r.generated)))
  local note = ns.RemainingNote(r)
  if note then
    ns.Print(note)
  end
  local shown = 0
  for _, entry in ipairs(r.items) do
    if not entry.done then
      shown = shown + 1
      if shown > 25 then
        DEFAULT_CHAT_FRAME:AddMessage("   " .. string.format(L.print_more, r.left - 25))
        break
      end
      DEFAULT_CHAT_FRAME:AddMessage("   " .. ns.FormatRemaining(entry))
    end
  end
end
