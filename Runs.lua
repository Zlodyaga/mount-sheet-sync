--[[
Mount Sheet Sync — сколько длится заход в подземелье (3.0.7)

Оценка — по заходам самого игрока (решение пользователя: общие оценки из гайдов не годятся). Заход: от входа в
подземелье, где есть несобранный маунт из списка, до убийства последнего такого босса. Убиты все такие боссы — заход
закрыт; вышел раньше — в заход идёт время до последнего убитого такого босса. Вернулся в то же подземелье за 10 минут
(/reload, вылет, вышел и зашёл) — тот же заход. Без убийств заход не хранится.

db.runOpen — идущий заход; db.runs[<номер подземелья в путеводителе>] — последние 20: { start, secs, char, diff,
kills, long, off, on }. long — дольше 2 ч: в среднее не идёт, пока игрок не вернёт (on); off — игрок сам убрал.
Строка при входе (3.0.8, ns.EnterNote): «Здесь маунт: Непобедимый (Король-лич, 1%) - попытка 87» — маунты этого подземелья
на текущей сложности, один раз на вход (db.enterSeen: тот же персонаж, карта и сложность — молчим, пока он внутри, и 10 мин после выхода); следом — особое условие
(ns.EnterRules) и не та сложность (ns.WrongDiffText), 3.3.0; выкл. — «Не писать в чат» или
галочка «При входе в подземелье - его маунты» (db.enterNote = false).

Среднее — ns.RunAverage(inst, d): d — сложности строки (item.d, номера DifficultyID), заходы на других сложностях в него
не идут (25 героический и 10 обычный в ЦЛК — разное время); заход без известной сложности идёт в любое.
Сложность при входе игра называет не сразу (GetInstanceInfo даёт 0): тогда её спрашиваем ещё раз через DIFF_RETRY сек
(LaterDiff, до DIFF_TRIES раз) и берём из ENCOUNTER_END; строка «Здесь маунт» ждёт её. 0 в старых заходах (3.0.8) — «неизвестна». Правка — правый щелчок по строке «Попыток» > «Заходы» (UI.Rows.lua).
]]

local _, ns = ...
local L = ns.L

local RESUME = 600       -- секунд: вернулся в то же подземелье — тот же заход
local DIFF_RETRY, DIFF_TRIES = 2, 5   -- сложность при входе ещё 0: спросить снова через 2 сек, не больше 5 раз
local LONG = 2 * 3600    -- дольше — «долгий»
local KEEP = 20          -- заходов на подземелье

local function DB()
  return ns.GetDB and ns.GetDB()
end

local function Secret(v)
  return issecretvalue and issecretvalue(v)
end

-- карта подземелья (8-е значение GetInstanceInfo) и бой (ENCOUNTER_END) → путеводитель, по журналу аддона
local journalFor, instByMap, byEncounter

local function Journal()
  local db = DB()
  local journal = db and db.journal
  if type(journal) ~= "table" then
    return false
  end
  if journalFor ~= journal then
    journalFor, instByMap, byEncounter = journal, {}, {}
    for _, i in ipairs(journal.instances or {}) do
      if i.map then
        instByMap[i.map] = i.id
      end
    end
    for _, e in ipairs(journal.encounters or {}) do
      if e.id then
        byEncounter[e.id] = e
      end
    end
  end
  return true
end

-- в поиске рейда этого маунта даёт другой босс, не тот, что в строке (lfr - номер его боя)
local function OtherBoss(m, diff)
  return diff == 17 and (m.raw or m).lfr
end

-- босс строки: бой в путеводителе, а где каталог его не знает — сам маунт
local function BossKey(m, diff)
  return not OtherBoss(m, diff) and tonumber(m.je) or "m" .. tostring(m.id or m.name)
end


-- Какие боссы из need убиты этим боем. Сперва по журналу путеводителя, затем по самой строке — номер боя (e) или имя: игра
-- отдаёт боссов не всех подземелий (у игрока — 38 из 214; Душа Дракона, Каражан, все старые подземелья — без боссов), и
-- до 3.2.0-alpha3 такие заходы не замерялись никогда.
local function KilledOf(run, encounterID, name)
  local out = {}
  local e = encounterID and byEncounter[encounterID]
  if e and e.i == run.inst and e.j and run.need[e.j] then
    out[e.j] = true
  end
  local match, data = ns.Match, MountSheetSyncSheet
  if type(data) ~= "table" then
    return out
  end
  local known = match.KnownIds(data)
  for _, m in ipairs(ns.GetAttemptsList and ns.GetAttemptsList() or {}) do
    local key, row = BossKey(m, run.diff), m.raw or m
    if run.need[key] and not out[key] and ns.ItemInstance(m) == run.inst then
      local rec = { boss = name or "", encounterID = encounterID, kind = row.kind == "raid" and "raid" or "party",
                    difficultyID = OtherBoss(m, run.diff) and run.diff or nil }
      if match.Gives(row, rec, match.RecordName(rec), known) then
        out[key] = true
      end
    end
  end
  return out
end

-- заход на одной из сложностей строки (d пусто — любая; сложность захода неизвестна — тоже)
local function DiffFits(r, d)
  local id = tonumber(r.diff)
  if type(d) ~= "table" or #d == 0 or not id or id <= 0 then   -- 0: игра ещё не знала сложность (заходы 3.0.8)
    return true
  end
  for _, x in ipairs(d) do
    if tonumber(x) == id then
      return true
    end
  end
  return false
end

-- бои с несобранным маунтом из списка в подземелье inst на сложности diff (nil — ещё не известна, любая):
-- { [босс, BossKey] = true }, сколько их
local function MountBosses(inst, diff)
  local out, n = {}, 0
  for _, m in ipairs(ns.GetAttemptsList and ns.GetAttemptsList() or {}) do
    local key = BossKey(m, diff)
    if not out[key] and ns.ItemInstance(m) == inst and (OtherBoss(m, diff) or DiffFits({ diff = diff }, (m.raw or m).d)) then
      out[key] = true
      n = n + 1
    end
  end
  return out, n
end

-- Сложность идущего захода стала известна: боссы — только её. Маунтов на ней нет — это не заход за маунтом.
local function SetDiff(db, run, diff)
  if run.diff ~= diff then
    local n
    run.diff = diff
    run.need, n = MountBosses(run.inst, diff)
    if n == 0 then
      db.runOpen = nil
      db.runEnter = { owner = run.owner, map = run.map, start = run.start + (tonumber(run.away) or 0) }   -- время вне игры - не время захода
    end
  end
end

--- Строка каталога с этим боем и название её босса; nil - такой строки нет.
function ns.RowByFight(id)
  for _, m in ipairs(ns.CATALOG and ns.CATALOG.items or {}) do
    if type(m.e) == "table" and m.e[1] == id then
      return m, tostring(ns.Shown(m, "boss"))
    end
  end
end

local NOTE_MAX = 3   -- маунтов в строке, остальные — «и ещё N»

-- Поиск рейда считает добычу отдельно от остальных сложностей, и босс у маунта там бывает другой (Match.Gives): был ли у этого персонажа на
-- этой неделе бросок именно в нём. m — строка «Попыток»: номер другого босса (lfr) есть только у неё.
local function TriedInFinder(m)
  local M, me, week = ns.Match, ns.GetPlayer().key, ns.WeekEnd()
  local known = M.KnownIds(MountSheetSyncSheet or {})
  for _, rec in ipairs(ns.GetDB().kills) do
    if rec.charKey == me and rec.weekEnd == week and tonumber(rec.difficultyID) == 17 and M.Gives(m, rec, M.RecordName(rec), known) then
      return true
    end
  end
  return false
end

-- Строки, где персонаж до сброса уже ничего не получит: босс убит (у раздельных сохранений — на этой сложности).
local function DeadRows(diff)
  local r, dead = ns.GetRemaining and ns.GetRemaining() or {}, {}
  local part = ({ [14] = "N", [15] = "H", [16] = "M" })[diff]
  for _, list in ipairs(diff == 17 and {} or { r.items or {}, r.skipped or {} }) do   -- 17: TriedInFinder
    for _, e in ipairs(list) do
      if e.done or e.killed and part and e.killed[part] then
        dead[ns.AttemptKey(e.item)] = true
      end
    end
  end
  for _, list in ipairs({ r.marked or {}, r.off or {} }) do   -- и то, что этот персонаж не фармит
    for _, item in ipairs(list) do
      dead[ns.AttemptKey(item)] = true
    end
  end
  return dead
end

-- Строки подземелья inst, которые этому персонажу ещё нужны: из «Попыток» и из «Осталось» — там и те, у кого шанс — «всегда»
-- (sure, Сартарион) или неизвестен (blind, Мешок Каши). fits — на сложности diff маунт выпасть может.
-- closed — ему оно здесь не достанется (ns.IsClosed): не обещаем и другую сложность не советуем, а почему - говорим.
local function Wanted(inst, diff)
  local out, dead, seen, level = {}, DeadRows(diff), {}, ns.CharLevel(ns.GetPlayer().key)
  local function fits(item)   -- сложности игра так и не назвала: обещаем только то, что падает на любой
    return DiffFits({ diff = diff }, item.d) and (diff ~= nil or type(item.d) ~= "table" or #item.d == 0)
  end
  for _, m in ipairs(ns.GetAttemptsList and ns.GetAttemptsList() or {}) do
    local item = m.raw or m
    seen[ns.AttemptKey(item)] = true
    if ns.Wanted(m) and ns.ItemInstance(m) == inst and not dead[ns.AttemptKey(item)] and not (diff == 17 and TriedInFinder(item)) then
      local other = diff == 17 and item.lfr and select(2, ns.RowByFight(item.lfr))   -- в поиске рейда его даёт другой босс
      out[#out + 1] = { item = item, name = tostring(m.name), boss = other or tostring(m.boss or "?"), p = m.p, n = tonumber(m.n) or 0,
                        fits = other and true or fits(item),
                        closed = ns.IsClosed(item, level) }
    end
  end
  local r = ns.GetRemaining()
  for _, list in ipairs({ r.items or {}, r.early or {} }) do   -- пришёл, хоть и рано: говорим и ему
    for _, e in ipairs(list) do
      local item, sure = e.item, ns.IsSure(e.item)
      -- сложность не известна — «всегда» не обещаем: на 10 и на 25 маунты разные
      if item.src ~= "reward" and not e.done and not seen[ns.AttemptKey(item)] and (diff or not sure) and ns.ItemInstance(item) == inst then
        out[#out + 1] = { item = item, name = tostring(ns.Shown(item, "mount")), boss = tostring(ns.Shown(item, "boss")), sure = sure, blind = not sure, n = 0, fits = fits(item) }
      end
    end
  end
  return out
end

ns.EntryRows = Wanted   -- окошко у входа (Door.lua) сравнивает сложности по тем же строкам

--- Маунты подземелья inst на сложности diff, которые ещё могут выпасть: строка для чата или nil (нет таких).
function ns.EnterNoteText(inst, diff, rows)
  local parts, more = {}, 0
  for _, w in ipairs(rows or Wanted(inst, diff)) do
    if w.fits and not w.blind and not w.closed then
      if #parts >= NOTE_MAX then
        more = more + 1
      elseif w.sure then
        parts[#parts + 1] = string.format(L.enter_sure, w.name, w.boss)
      else
        parts[#parts + 1] = string.format(L.enter_item, w.name, w.boss, ns.FormatDropChance(w.p) or "?", w.n + 1)
      end
    end
  end
  if #parts == 0 then
    return nil
  end
  local text = string.format(L.enter_note, table.concat(parts, "; "))
  if more > 0 then
    text = text .. " " .. string.format(L.enter_more, more)
  end
  return text
end

local RULE_TRIES = 5   -- столько попыток об условии напоминаем: потом игрок его знает (в подсказке строки оно всегда)

--- От чего здесь ещё зависит добыча (Basics.lua): «Важно: не принимай помощь хранителей…» — по строке на условие.
function ns.EnterRules(inst, diff, rows)
  local out, said = {}, {}
  for _, w in ipairs(rows or Wanted(inst, diff)) do
    local rule = w.fits and w.n < RULE_TRIES and ns.DropRule(w.item)
    if rule and not said[rule] then
      said[rule] = true
      out[#out + 1] = string.format(L.enter_rule, rule)
    end
  end
  return out
end

--- Маунты, которых на этой сложности не бывает. Второе значение — здесь на ней не выпадет вообще ничего. В старом рейде сохранение одно на все
-- сложности: зовя на другую, говорим и это, и что менять надо до первого босса; а если убитые на этой уже есть (map, ns.SavedOn) - что игра
-- может вернуть сюда же.
-- Только старое, что проходят в одиночку (есть оценка времени): в нынешних рейдах сложность выбирает группа, а в поиске
-- подземелий её не выбирают.
function ns.WrongDiffText(inst, diff, rows, map)
  local now = ns.DiffNow(diff)
  if not now or ns.InFinder() then
    return nil
  end
  local parts, more, some = {}, 0, false
  for _, w in ipairs(rows or Wanted(inst, diff)) do
    if w.closed then
      -- сменить сложность не поможет
    elseif w.fits then
      some = true
    elseif ns.RunGuess(w.item) and ns.DiffOf(w.item) then
      if #parts < NOTE_MAX then
        parts[#parts + 1] = string.format(L.wrong_item, w.name, w.boss, ns.DiffOf(w.item))
      else
        more = more + 1
      end
    end
  end
  if #parts == 0 then
    return nil
  end
  local list = table.concat(parts, "; ") .. (more > 0 and " " .. string.format(L.enter_more, more) or "")
  local lock = diff >= 3 and diff <= 6
    and (some and L.lock_once or map and ns.SavedOn(map) == diff and string.format(L.lock_other, now) or L.lock_first)
  return (some and string.format(L.wrong_more, list) or string.format(L.wrong_all, now, list)) .. (lock and " " .. lock or ""), not some
end

local function EnterNote(db, inst, map, diff, now)
  if db.quiet or db.enterNote == false then
    return
  end
  local last, who = type(db.enterSeen) == "table" and db.enterSeen or nil, ns.GetPlayer().key
  -- уже сказано: внутри (границы зон, /reload) — сколько бы ни прошло, а вышел — ещё 10 минут. t — в сохранениях до 3.3.0
  if last and last.who == who and last.map == map and (not diff or last.diff == diff) and now - (tonumber(last.out or last.t) or now) <= RESUME then
    last.out, last.t = nil, nil
    return
  end
  db.enterSeen = { who = who, map = map, diff = diff }   -- другая сложность или другой персонаж — другой заход, скажем снова
  local rows = Wanted(inst, diff)
  local text = ns.EnterNoteText(inst, diff, rows)
  if text then
    ns.Print(text)
  end
  for _, rule in ipairs(ns.EnterRules(inst, diff, rows)) do
    ns.Print("|cffff9a4d" .. rule .. "|r")
  end
  local wrong, all = ns.WrongDiffText(inst, diff, rows, map)
  if wrong then
    ns.Print((all and "|cffff9a4d" or "|cff8c8c8c") .. wrong .. "|r")
  end
end

-- Вышел из подземелья или из игры: с этого момента и считаются 10 минут молчания (EnterNote).
local function NoteLeft(db, now)
  local last = type(db.enterSeen) == "table" and db.enterSeen
  if last and not last.t then
    last.out = last.out or now
  end
end

local function Close(db)
  local run = db.runOpen
  db.runOpen = nil
  if type(run) ~= "table" or not run.last or not run.inst then
    return
  end
  local secs = run.last - run.start - (tonumber(run.lastAway) or 0)
  if secs <= 0 then
    return
  end
  db.runs = type(db.runs) == "table" and db.runs or {}
  local key = tostring(run.inst)
  local list = type(db.runs[key]) == "table" and db.runs[key] or {}
  list[#list + 1] = { start = run.start, secs = secs, char = run.char, owner = run.owner, diff = run.diff, kills = run.kills,
                      long = secs > LONG or nil }
  while #list > KEEP do
    table.remove(list, 1)
  end
  db.runs[key] = list
  ns.runsRev = (ns.runsRev or 0) + 1   -- столбец «Мин.» открытого окна считается заново
  ns.History.Run(db, list[#list], 1)
end

local function Where()
  local _, kind, diff, _, _, _, _, map = GetInstanceInfo()
  if Secret(kind) or Secret(map) or (kind ~= "party" and kind ~= "raid") then
    return nil
  end
  map = tonumber(map)
  if not map or not Journal() then
    return nil
  end
  local inst = instByMap[map]
  diff = not Secret(diff) and tonumber(diff) or nil
  return inst, map, diff and diff > 0 and diff or nil   -- 0 — сразу после входа игра сложность ещё не знает
end
ns.RunsWhere = Where   -- /mss check: в каком подземелье путеводителя игрок сейчас

-- Новый заход с момента start, если здесь есть за чем идти. Не за чем на этой сложности — помним вход, db.runEnter = { owner, map, start,
-- gone }: сменит её внутри — заход от входа (RunsOnKill).
local function Begin(db, inst, map, diff, start)
  local player = ns.GetPlayer()
  local need, n = MountBosses(inst, diff)
  db.runEnter = n == 0 and { owner = player.key, map = map, start = start } or nil
  if n > 0 then
    db.runOpen = { owner = player.key, inst = inst, map = map, diff = diff, start = start, char = player.name,
                   kills = 0, need = need, got = {}, week = ns.WeekEnd() }
  end
end

-- Сложность не известна при входе: спросить игру ещё раз чуть позже; узнали (или так и нет) — в заход и строка «Здесь маунт».
local function LaterDiff(db, inst, map, tries, since)
  C_Timer.After(DIFF_RETRY, function()
    local inst2, map2, diff = Where()
    if inst2 ~= inst or map2 ~= map then
      return   -- уже вышел
    end
    if not diff and tries < DIFF_TRIES then
      LaterDiff(db, inst, map, tries + 1, since)
      return
    end
    local run = db.runOpen
    ns.NoteVisit(inst, diff)
    if diff and type(run) == "table" and run.map == map then
      if run.diff and run.diff ~= diff then   -- вернулся на другую сложность: это уже другой заход
        Close(db)
        Begin(db, inst, map, diff, since)
      else
        SetDiff(db, run, diff)
      end
    end
    EnterNote(db, inst, map, diff, time())
  end)
end

local awaited   -- run.left, на который в этом сеансе уже стоит таймер

--- Вход в зону / подземелье (PLAYER_ENTERING_WORLD, ZONE_CHANGED_NEW_AREA).
function ns.RunsOnZone()
  local db = DB()
  if not db then
    return
  end
  local now = time()
  local run = type(db.runOpen) == "table" and db.runOpen or nil
  if run and run.gone then   -- время вне игры, где бы игрок из неё ни вышел
    run.away, run.gone = (tonumber(run.away) or 0) + now - run.gone, nil
  end
  local entered = type(db.runEnter) == "table" and db.runEnter or nil
  if entered and entered.gone then
    entered.start, entered.gone = entered.start + now - entered.gone, now - entered.gone > RESUME and 0 or nil
  end
  local inst, map, diff = Where()
  if entered and (entered.gone or entered.map ~= map or entered.owner ~= ns.GetPlayer().key) then
    entered, db.runEnter = nil, nil
  end
  if inst then
    ns.NoteVisit(inst, diff)
    if diff or not C_Timer then
      EnterNote(db, inst, map, diff, now)
    else
      LaterDiff(db, inst, map, 1, now)
    end
    local player = ns.GetPlayer()
    if run and run.map == map and (not run.owner or run.owner == player.key)
      and (not run.diff or not diff or run.diff == diff) and (not run.left or now - run.left <= RESUME)
      and (not run.week or run.week == ns.WeekEnd()) then
      run.left = nil   -- тот же заход
      if diff and not run.diff then
        SetDiff(db, run, diff)
      end
      return
    end
    if run then
      Close(db)
    end
    Begin(db, inst, map, diff, not run and entered and entered.start or now)
    return
  end
  NoteLeft(db, now)
  if run then
    run.left = run.left or now
    if now - run.left > RESUME then
      Close(db)
    elseif C_Timer and awaited ~= run.left then   -- остался в городе: другой смены зоны может долго не быть, а заход закончен
      local left = run.left
      awaited = left   -- после /reload таймера нет: ставим его снова, на остаток
      C_Timer.After(left + RESUME + 1 - now, function()
        if db.runOpen == run and run.left == left then
          Close(db)
        end
      end)
    end
  end
end

--- Выход из игры или /reload внутри: время вне игры — не время захода. Вернулся вовремя — RunsOnZone продолжит тот же.
function ns.RunsOnLogout()
  local db = DB()
  local run = db and type(db.runOpen) == "table" and db.runOpen or nil
  if run then
    run.gone = time()
    run.left = run.left or run.gone
  end
  if db and type(db.runEnter) == "table" then
    db.runEnter.gone = time()
  end
  if db then
    NoteLeft(db, time())
  end
end

--- Убит босс (ENCOUNTER_END, успех): босс с маунтом в идущем заходе — время до него идёт в заход.
function ns.RunsOnKill(encounterID, difficultyID, name)
  local db = DB()
  local run = db and type(db.runOpen) == "table" and db.runOpen or nil
  local diff = not Secret(difficultyID) and tonumber(difficultyID) or nil
  local entered = db and not run and type(db.runEnter) == "table" and db.runEnter
  if entered and diff and diff > 0 then
    local inst, map = Where()
    if map == entered.map then
      Begin(db, inst, map, diff, entered.start)
      run = db.runOpen
    end
  end
  if not run or run.left or not Journal() then
    return
  end
  if not run.diff and diff and diff > 0 then
    SetDiff(db, run, diff)   -- при входе игра сложность не назвала — бой называет
  elseif diff and diff > 0 and run.diff ~= diff and (run.kills or 0) == 0 then
    SetDiff(db, run, diff)   -- в старых рейдах сложность меняют и внутри: заход идёт на той, где дрались
  end
  if db.runOpen ~= run or type(run.need) ~= "table" then
    return
  end
  local new = false
  local enc = not Secret(encounterID) and tonumber(encounterID) or nil   -- скрыт или 0 - номера нет, босса узнаём по имени
  run.got = type(run.got) == "table" and run.got or {}
  for key in pairs(KilledOf(run, enc ~= 0 and enc or nil, not Secret(name) and type(name) == "string" and name or nil)) do
    new = new or not run.got[key]
    run.got[key] = true
  end
  if not new then
    return
  end
  run.last, run.lastAway = time(), run.away   -- away - сколько до этого времени прошло вне игры
  run.kills = (run.kills or 0) + 1
  for j in pairs(run.need) do
    if not run.got[j] then
      return
    end
  end
  Close(db)   -- все боссы с маунтом убиты
end

local function Counted(r)
  return not r.off and (not r.long or r.on) and true or false
end
ns.RunCounted = Counted

--- Заходы подземелья (старые — первыми), nil — нет.
function ns.Runs(inst)
  local db = DB()
  local list = inst and db and type(db.runs) == "table" and db.runs[tostring(inst)]
  return type(list) == "table" and #list > 0 and list or nil
end


--- Сложности строки, заходы на которых идут в её «Мин.»: у маунта, которого в поиске рейда даёт другой босс (lfr), — и поиск.
function ns.RunDiffs(item)
  local row = item.raw or item
  if not row.lfr or type(row.d) ~= "table" then
    return row.d
  end
  local d = { 17 }
  for _, id in ipairs(row.d) do
    d[#d + 1] = id
  end
  return d
end

--- Среднее по учитываемым заходам на сложностях d (item.d; nil — все): секунды, сколько заходов; nil — нет ни одного.
function ns.RunAverage(inst, d)
  local sum, n = 0, 0
  for _, r in ipairs(ns.Runs(inst) or {}) do
    if Counted(r) and tonumber(r.secs) and DiffFits(r, d) then
      sum, n = sum + r.secs, n + 1
    end
  end
  if n == 0 then
    return nil
  end
  return sum / n, n
end

-- Пока своего захода нет — грубая оценка для «Плана»: минуты одному, со снаряжением нынешнего уровня, от входа до босса с маунтом.
-- [бой в путеводителе] или map = { [карта] } — где боя каталог не знает. Сложностей и подземелий последнего дополнения
-- здесь нет: одному их не пройти. Окулуса — тоже: сундук только в случайном героическом. В «Попытках» и «Мин.» оценок нет — там только свои заходы (решение пользователя, 3.0.7).
local GUESS = {
  [726] = 12, [819] = 6, [828] = 15, [869] = 35, [959] = 25, [1438] = 30, [1737] = 25, [1861] = 12, [1987] = 6, [2031] = 30,
  [2334] = 15, [2343] = 30, [2375] = 18, [2439] = 12, [2441] = 30, [2464] = 35, [2519] = 30, [1651] = 3, [1553] = 3,
  [1576] = 12, [1649] = 25, [1616] = 3, [1617] = 4, [1636] = 25, [198] = 12, [194] = 4, [155] = 4, [331] = 13, [333] = 20,
  [1835] = 3, [2095] = 12, [2172] = 12, [2158] = 12, [2331] = 18, [2355] = 12, [2396] = 12, [2455] = 18, [2561] = 20,
  [2582] = 20, [456] = 6, [542] = 8, [643] = 8, [533] = 6, [115] = 6, [111] = 4, [176] = 4, [181] = 6,
  map = { [1651] = 15, [2289] = 15, [568] = 10, [595] = 20 },
}

--- Оценка захода к боссу строки, секунды; nil — не знаем (нынешние рейды и подземелья).
function ns.RunGuess(item)
  local need = ns.LevelNeed(item)
  if need and need.raised then
    return nil   -- подземелье нынешней ротации ключей: его эпохальный режим сейчас как у новых, одному не пройти
  end
  local min = GUESS[tonumber(item.je)] or not item.je and GUESS.map[tonumber(item.im)]
  return min and min * 60 or nil
end

function ns.RunMinutes(secs)
  return math.max(1, math.floor(secs / 60 + 0.5))
end

--- «~12 мин на заход (по 5)» для подсказки строки.
function ns.RunTip(inst, d)
  local avg, n = ns.RunAverage(inst, d)
  return avg and string.format(L.runs_tip, ns.RunMinutes(avg), n) or nil
end

function ns.SetRunCounted(inst, i, yes)
  local r = (ns.Runs(inst) or {})[i]
  if type(r) ~= "table" then
    return
  end
  ns.History.Run(DB(), r, -1)
  ns.runsRev = (ns.runsRev or 0) + 1
  r.off = not yes or nil
  if r.long then
    r.on = yes or nil
  end
  ns.History.Run(DB(), r, 1)
end

function ns.DeleteRun(inst, i)
  local list = ns.Runs(inst)
  if list and list[i] then
    ns.History.Run(DB(), list[i], -1)
    table.remove(list, i)
    ns.runsRev = (ns.runsRev or 0) + 1
  end
end

local frame = CreateFrame("Frame")
ns.Listen(frame, "PLAYER_ENTERING_WORLD", "ZONE_CHANGED_NEW_AREA", "ENCOUNTER_END", "BOSS_KILL", "PLAYER_LOGOUT")
frame:SetScript("OnEvent", function(_, event, ...)
  local call = ns.SafeCall or pcall
  if event == "ENCOUNTER_END" then
    local encounterID, name, difficultyID, _, success = ...
    if not Secret(success) and (success == 1 or success == true) then
      call(ns.RunsOnKill, encounterID, difficultyID, name)
    end
  elseif event == "BOSS_KILL" then   -- о том же бое: в первом событии игра могла скрыть и номер, и имя
    local encounterID, name = ...
    call(ns.RunsOnKill, encounterID, select(3, GetInstanceInfo()), name)
  elseif event == "PLAYER_LOGOUT" then
    call(ns.RunsOnLogout)
  else
    call(ns.RunsOnZone)
  end
end)
