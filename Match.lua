--[[
Mount Sheet Sync — сравнение имён, сложностей и записей журнала
==================================================
Общее для Remaining.lua («Осталось», сетка) и Attempts.lua («Попытки», подсказки): имена — как norm_() в
Code.gs, подходит ли запись журнала строке (Fits), части N/H/M, откат раров, выборки журнала (KillsWhere).
Вынесено из Remaining.lua в 3.0.13 без изменений; другим файлам — через ns.Match.
]]

local _, ns = ...

local WEEK = 7 * 24 * 60 * 60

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
  s = s:gsub("\197\146", "\197\147")   -- Œ → œ (французский)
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
  local other = false
  if enc and type(item.e) == "table" and #item.e > 0 then
    for i = 1, #item.e do
      if tonumber(item.e[i]) == enc then
        named = true
        break
      end
    end
    -- T05 (3.0.15): номер боя есть у другой строки списка — это её тёзка (Аттумен Каражана 652 и Возвращения 1960),
    -- имя не засчитывает. Запись без номера и с номером, которого нет в списке, — по имени, как раньше.
    -- То же по признаку программы 2.10.5: у имени несколько боёв (amb), а номер записи не этой строки — как RowMatch в C#.
    other = not named and (item.amb == true or (type(known) == "table" and type(known._enc) == "table" and known._enc[enc] == true))
  end
  local names = type(item.names) == "table" and item.names or {}
  for i = 1, not named and not other and #names or 0 do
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

-- Мог ли с этого убийства выпасть маунт строки «Попыток». В поиске рейда добыча бывает у другого босса (lfr - номер боя, из программы или
-- каталога): ГМЖС там даёт Джайна, а на остальных сложностях - Меггакрут.
local function Gives(m, rec, recName, known)
  if m.lfr and tonumber(rec.difficultyID) == 17 then
    return tonumber(rec.encounterID) == m.lfr
  end
  -- добыча с рара: у двух строк одной зоны название одно, а существа не все общие (Харандар)
  local npc = m.npcs and rec.kind == "world" and tonumber(tostring(rec.id):match("^D%-.*%-(%d+)%-%d+$"))
  if npc and ns.RowHasNpc(m, npc) == false then
    return false
  end
  return Fits(m, rec, recName, known)
end

-- Закрывает ли убийство строку до сброса. Кроме своей сложности — те, с которыми сохранение общее. В старых рейдах оно одно на все четыре
-- (3-6: 10 и 25 игроков, обычная и героическая; MapDifficulty.LockID у всех 27 таких рейдов игры), и босса там убивают раз в неделю:
-- Король-лич, убитый на обычной, героического Непобедимого уже не даст, Сартарион на 10 - дракона с 25. Попыткой это не становится.
local function HasDiff(d, id)
  for i = 1, #d do
    if tonumber(d[i]) == id then
      return true
    end
  end
  return false
end

local function SameLock(item, rec, recName, known)   -- тот же босс, но маунт строки падает не на этой сложности
  local diff = tonumber(rec.difficultyID) or 0
  -- таких строк в каталоге четыре: на остальных вторую сверку не делаем
  if diff < 3 or diff > 6 or item.kind ~= "raid" or item.sep or type(item.d) ~= "table" or HasDiff(item.d, diff) then
    return false
  end
  for id = 3, 6 do
    if HasDiff(item.d, id) then
      return Fits(item, setmetatable({ difficultyID = id }, { __index = rec }), recName, known)
    end
  end
  return false
end

local function Closes(item, rec, recName, known)
  if tonumber(rec.difficultyID) == 8 then   -- у прохождения с ключом сохранения нет: эпохальный режим того же подземелья остаётся открытым (3.3.0)
    return false
  end
  return Fits(item, rec, recName, known) or SameLock(item, rec, recName, known)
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

-- known[ID сложности] = true; known._enc[номер боя] = true — номера боёв всех строк списка (Fits, T05)
local function KnownIds(data)
  if not data._known then
    local known = {}
    for _, id in ipairs(type(data.known) == "table" and data.known or {}) do
      if tonumber(id) then
        known[tonumber(id)] = true
      end
    end
    local enc = {}
    local function add(item)
      if type(item) == "table" and type(item.e) == "table" then
        for _, e in ipairs(item.e) do
          if tonumber(e) then
            enc[tonumber(e)] = true
          end
        end
      end
    end
    for _, ch in ipairs(type(data.chars) == "table" and data.chars or {}) do
      for _, item in ipairs(type(ch) == "table" and type(ch.items) == "table" and ch.items or {}) do
        add(item)
      end
    end
    for _, m in ipairs(type(data.mounts) == "table" and data.mounts or {}) do
      add(m)
    end
    known._enc = enc
    data._known = known
  end
  return data._known
end

local function FindCharacter(data, player)
  if not player.name then
    return nil
  end
  -- T07 (3.0.15): сначала имя с сервером, потом короткое — у тёзок «Мирна» и «Мирна-Гордунни» своя строка у каждого
  local full = {}
  if player.realm then
    full[Norm(player.name .. "-" .. player.realm)] = true
    full[Norm(player.name .. "-" .. player.realm:gsub(" ", ""))] = true
  end
  for _, keys in ipairs({ full, { [Norm(player.name)] = true } }) do
    for _, ch in ipairs(data.chars) do
      if type(ch) == "table" then
        for _, key in ipairs(type(ch.keys) == "table" and ch.keys or {}) do
          if keys[key] then
            return ch
          end
        end
      end
    end
    if data.standalone and player.realm then   -- без программы сервер известен у всех: короткое имя - это тёзка
      return nil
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
-- Подземелья не ждут недели: на обычной сложности сохранения нет совсем ("repeat" - выйти, сбросить и зайти снова),
-- на героической оно до ежедневного сброса ("daily"), на эпохальной - до недельного. Исключения - из таблиц игры (ns.RESETS в Levels.lua):
-- героические с Shadowlands без сохранения, эпохальные нынешнего сезона - с ежедневным.
local USUAL = { [1] = "repeat", [2] = "daily", [23] = "weekly" }
local function ResetOf(map, id)
  local own = ns.RESETS[tonumber(map) or 0]
  return own and own[id] or USUAL[id]
end

-- "repeat", "daily" или nil (раз в неделю, путешествия во времени); у строки с двумя сложностями - по той, что проще: её номер - второе значение.
function ns.DungeonCycle(item)
  if item.kind ~= "dungeon" or item.src == "reward" or item.ach then
    return nil
  end
  local diff = ns.DiffWords(item)
  local id = diff:find("^Normal") and 1 or diff:find("^Heroic") and 2 or diff:find("^Mythic") and 23
  local cycle = id and ResetOf(ns.MapOf(item), id)
  return cycle ~= "weekly" and cycle or nil, id
end

--- true - на этой сложности подземелье сохранения не даёт: босса можно убивать сколько угодно раз.
function ns.CanRepeat(map, difficultyID)
  return ResetOf(map, tonumber(difficultyID)) == "repeat"
end

--- true - эпохальное подземелье этой карты сбрасывается каждый день: пометка записи журнала (daily), самой карты в ней нет.
function ns.DailyMythic(map, difficultyID)
  return tonumber(difficultyID) == 23 and ResetOf(map, 23) == "daily" or nil
end

--- Две записи об одном боссе, хотя бы имена в них и были на разных языках: обе подходят строке каталога с одним боем (у строки с двумя
--- боссами это могли быть разные). known - сложности, с которыми сверяется вторая; первая тогда - отметка рукой, и строки, где сложность
--- решает всё, не в счёт.
function ns.SameBoss(a, b, known)
  local function his(row, rec, diffs)
    local name = RecordName(rec)
    return Fits(row, rec, name, diffs) or SameLock(row, rec, name, diffs)
  end
  for _, row in ipairs(ns.CATALOG and ns.CATALOG.items or {}) do
    if type(row.e) == "table" and #row.e == 1 and not row.any and not (known and (row.amb or row.sep))
      and his(row, a, {}) and his(row, b, known or {}) then
      return true
    end
  end
  return false
end

-- Рейд или подземелье: этот босс в журнале уже есть, но под именем на другом языке - язык игры сменили после убийства (3.3.0).
-- Возвращает "kill"; "hand" - он пока только отмечен рукой: попытку даёт сохранение (в отметке нет сложности), но убийство это одно.
-- Отметка идёт в счёт одной записи: вторая сложность того же босса - уже следующее убийство. live - босса убили сейчас, это не "kill".
-- others - сложности, под которыми это же сохранение могло быть раньше (MountSheetSync.lua, Others).
function ns.SameKill(rec, key, live, others)
  local day = ns.LockoutDay(rec.kind, rec.difficultyID, rec.time, rec.daily)
  local marks, used = 0, 0
  for _, k in ipairs(ns.GetDB().kills) do
    if k ~= rec and k.charKey == key and k.weekEnd == rec.weekEnd and not k.coin
      and ns.LockoutDay(rec.kind, rec.difficultyID, k.time, rec.daily) == day then
      if k.kind == "manual" then
        if ns.SameBoss(k, rec, ns.Match.KnownIds(type(MountSheetSyncSheet) == "table" and MountSheetSyncSheet or {})) then
          marks = marks + 1
        end
      elseif k.kind == rec.kind and (k.hand or not live and k.boss ~= rec.boss) then
        local same = k.boss == rec.boss or ns.SameBoss(k, rec)
        local diff = tonumber(k.difficultyID) or 0
        if same and not live and k.boss ~= rec.boss and (diff == (tonumber(rec.difficultyID) or 0) or others and HasDiff(others, diff)) then
          return "kill"
        end
        used = used + (same and k.hand and 1 or 0)
      end
    end
  end
  return marks > used and "hand" or nil
end

-- Номер игрового дня записи: героическое подземелье (и эпохальное с пометкой daily) можно убить каждый день, и сохранение игры
-- сегодняшнего дня - новое убийство, даже если на этой неделе босс уже записан. У остальных - пусто: они сбрасываются раз в неделю.
function ns.LockoutDay(kind, difficultyID, stamp, daily)
  if kind ~= "party" or tonumber(difficultyID) ~= 2 and not daily then
    return ""
  end
  local untilReset = ns.UntilDaily()
  if not untilReset then
    return ""
  end
  local phase = math.floor((time() + untilReset) / 60 + 0.5) * 60 % 86400
  return tostring(math.floor(((tonumber(stamp) or 0) - phase) / 86400))
end

-- Секунд до ежедневного сброса; nil — игра (ещё) не сказала.
local function UntilDaily()
  local api = C_DateAndTime and C_DateAndTime.GetSecondsUntilDailyReset
  if not api then
    return nil
  end
  local ok, untilReset = pcall(api)
  if not ok or (issecretvalue and issecretvalue(untilReset)) then
    return nil
  end
  return tonumber(untilReset)
end
ns.UntilDaily = UntilDaily

-- Что в ключах кэшей зависит от времени (3.2.3; раньше — номер минуты, и списки всех персонажей собирались заново каждую
-- минуту): момент ежедневного сброса. Меняется в сам сброс и когда игра наконец его назвала. Когда закончится ближайший
-- откат, хранит сам список (till), проверяет Fresh.
local function RareDay(data)
  if data._hasRare == nil then
    data._hasRare = false
    for _, ch in ipairs(type(data.chars) == "table" and data.chars or {}) do
      for _, items in ipairs(type(ch) == "table" and { type(ch.items) == "table" and ch.items or {}, type(ch.off) == "table" and ch.off or {} } or {}) do
        for _, item in ipairs(items) do   -- off — «не фармлю»: строку могут вернуть в игре
          if type(item) == "table" and (item.kind == "rare" or ns.DungeonCycle(item) == "daily") then
            data._hasRare = true
          end
        end
      end
    end
  end
  if not data._hasRare then
    return 0
  end
  local untilReset = UntilDaily()
  return untilReset and math.floor((time() + untilReset) / 60 + 0.5) or "?"
end

-- Готовый список ещё верен: ни один откат в нём не закончился, и часы не перевели назад. at — когда собран, till — когда
-- закончится ближайший откат (nil — откатов нет).
local function Fresh(at, till)
  local now = time()
  return at ~= nil and now >= at and (till == nil or now < till)
end

-- Ближайший из двух моментов (nil — нет).
local function Sooner(a, b)
  return a and b and math.min(a, b) or a or b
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
  local untilReset = UntilDaily()
  if not untilReset then
    return math.max(0, t + 86400 - now)   -- игра не сказала, когда сброс: сутки с убийства
  end
  return t >= now + untilReset - 86400 and untilReset or 0
end

-- Выборки из журнала убийств (порядок журнала сохранён), одна на его состояние: тот же журнал, столько же записей,
-- та же последняя. Раньше «Попытки» на каждый маунт проходили весь журнал (и ещё раз на каждого персонажа строки):
-- 100 маунтов, 6 персонажей и 400 записей — ~40 мс в имитации, в игре — заметный рывок при входе в подземелье и
-- раз в минуту при рарах в списке (3.0.13). KILL_KEEP — какие записи берёт выборка, key — её параметр.
local killView = {}
local KILL_KEEP = {
  after = function(rec, t) return (tonumber(rec.time) or 0) > t end,   -- новее списка из таблицы
  unseen = function(rec, seen) return not (rec.id ~= nil and seen[rec.id]) end,   -- программа ещё не учла (SheetData.seen)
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

-- Чьи отметки «Да» в списке программы. Первое — afterReset: прошлой недели, все строки снова открыты. Так после «Сброса недели», который
-- новее списка, и когда сам список собран до начала этой недели: игрок был в игре во время сброса или программа с тех пор не работала.
-- Второе — notReset: список уже этой недели, а был ли в таблице сброс, неизвестно.
local function WeekState(data, kills, weekEnd)
  local resetT, generated = ResetTime(kills, weekEnd), tonumber(data.generated)
  if resetT then
    return not generated or generated < resetT, false
  elseif not weekEnd or data.standalone then   -- без программы список живой: ждать сброса незачем
    return false, false
  elseif generated and generated < weekEnd - WEEK then
    return true, false
  end
  local resetAt = tonumber(data.resetAt)   -- сброс мог прийти и с другого компьютера или аккаунта — тогда о нём знает таблица
  return false, not (resetAt and resetAt >= weekEnd - WEEK - 3600)
end

ns.Match = {
  WEEK = WEEK,
  Norm = Norm,
  Prepare = Prepare,
  MatchPrepared = MatchPrepared,
  KIND_FITS = KIND_FITS,
  AddKilledParts = AddKilledParts,
  AddRecordPart = AddRecordPart,
  CountPartsLeft = CountPartsLeft,
  Fits = Fits,
  Gives = Gives,
  Closes = Closes,
  RecordName = RecordName,
  KnownIds = KnownIds,
  FindCharacter = FindCharacter,
  RareDay = RareDay,
  Fresh = Fresh,
  Sooner = Sooner,
  RareWait = RareWait,
  KILL_KEEP = KILL_KEEP,
  KillsWhere = KillsWhere,
  WeekState = WeekState,
}
