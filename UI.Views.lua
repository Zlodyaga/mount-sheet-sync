--[[
Mount Sheet Sync — окно: содержимое вкладок
Столбцы таблиц и виды: «Осталось», сетка, «Достижения», «Попытки», «Журнал», «Выпавшие».
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local COLUMN_GAP, CHANCE_BAR_WIDTH, GRID_SCROLL, GRID_ALL, MIN_TEXT_WIDTH, L = P.COLUMN_GAP, P.CHANCE_BAR_WIDTH, P.GRID_SCROLL, P.GRID_ALL, P.MIN_TEXT_WIDTH, P.L
local grid, Safe, ShortDiff, ShortBoss, BossAndDiff = P.grid, P.Safe, P.ShortDiff, P.ShortBoss, P.BossAndDiff
local PartsText, DONE_TEXTURE, ClassColored, Line, GroupLine = P.PartsText, P.DONE_TEXTURE, P.ClassColored, P.Line, P.GroupLine

---------------------------------------------------------------------------
-- Столбцы таблиц
---------------------------------------------------------------------------
-- spec: { key, w или flex, label — ключ надписи, right — по правому краю, sort, tip, span — заголовок шире столбца,
-- rule — перед столбцом стоит «!» строк с условием добычи (DrawCells): промежуток там шире }.
local RULE_GAP = 4
local function Columns(spec, width)
  local free, flex = width - 8 - COLUMN_GAP * (#spec - 1), 0
  for _, c in ipairs(spec) do
    if c.flex then
      flex = flex + c.flex
    else
      free = free - c.w
    end
    free = free - (c.rule and RULE_GAP or 0)
  end
  free = math.max(0, free)
  local out, x = {}, 4
  for i, c in ipairs(spec) do
    local col = {}
    for k, v in pairs(c) do
      col[k] = v
    end
    col.w = c.flex and math.floor(free * c.flex / flex) or c.w
    if c.rule then
      x = x + RULE_GAP
      out.rule = x - (COLUMN_GAP + RULE_GAP) / 2
    end
    col.x = x
    x = x + col.w + COLUMN_GAP
    out[i] = col
  end
  return out
end

local attemptsCols, leftCols, leftDone = nil, {}, {}   -- столбцы вкладок: ширина окна задаётся один раз

-- Пустых ячеек в таблице нет: нечего показать — серая «-», иначе кажется, что строка не загрузилась.
local function Muted(text)
  return text ~= "" and "|cffb7ae9a" .. text .. "|r" or "|cff8c8c8c-|r"
end

local function Grey(text)
  return "|cff8c8c8c" .. (text ~= "" and text or "-") .. "|r"
end

local function AttemptsColumns()
  if not attemptsCols then
    attemptsCols = Columns({
      { key = "icon", w = 18 },
      { key = "mount", flex = 1, label = "col_mount", sort = "name", rule = true },
      { key = "boss", flex = 1.2, label = "col_boss", sort = "boss" },
      { key = "diff", w = 46, label = "col_diff", tip = "tip_col_diff" },
      { key = "n", w = 52, right = true, bold = true, label = "col_attempts", sort = "n" },
      { key = "chance", w = 50, right = true, bold = true, label = "col_chance", sort = "p", tip = "tip_col_chance", span = CHANCE_BAR_WIDTH + COLUMN_GAP },
      { key = "bar", w = CHANCE_BAR_WIDTH },
      { key = "left", w = 66, right = true, bold = true, label = "col_can", sort = "left", tip = "tip_col_left" },
      { key = "min", w = 40, right = true, label = "col_min", sort = "min", tip = "tip_col_min" },
    }, S.listWidth)
  end
  return attemptsCols
end

-- Столбец «Уровень» — только пока кому-то из персонажей что-то рано (S.showLevels, ставит RemainingView): остальным он ни к чему.
local function LeftColumns()
  local wide = S.showLevels or false
  if not leftCols[wide] then
    local spec = {
      { key = "icon", w = 18 },
      { key = "boss", flex = 1.15, label = "col_boss", rule = true },
      { key = "diff", w = 46, label = "col_diff", tip = "tip_col_diff" },
      { key = "mount", flex = 1.25, label = "col_mount" },
      { key = "place", flex = wide and 1 or 0.9, label = "col_path", tip = "tip_col_where" },
      { key = "n", w = 52, right = true, bold = true, label = "col_attempts" },
      { key = "chance", w = 76, right = true, bold = true, label = "col_chance", tip = "tip_col_chance" },
    }
    if wide then
      table.insert(spec, 4, { key = "level", w = 48, label = "col_level", tip = "tip_col_level" })
    end
    leftCols[wide] = Columns(spec, S.listWidth)
    -- убитая строка: вместо шанса — «убит»; длинное «убит, ждёт таблицы» занимает и «Попыток», «снова через …» — и место
    local all, done = leftCols[wide], {}
    for first = #all, #all - 2, -1 do
      local cols, at, last = {}, all[first], all[#all]
      for i = 1, first - 1 do
        cols[i] = all[i]
      end
      cols[first] = { key = "status", x = at.x, w = last.x + last.w - at.x, right = true }
      done[#done + 1] = cols
    end
    leftDone[wide] = done
  end
  return leftCols[wide], leftDone[wide]
end

-- С какого уровня туда идти: рано — оранжевым, можно, но тяжело — жёлтым.
local function LevelCell(item, level)
  local need = ns.LevelNeed(item)
  if not need then
    return "|cff8c8c8c-|r"
  end
  local color = level and level < need.from and "ff9a4d" or level and need.easy and level < need.easy and "ffd24a" or "8c8c8c"
  return "|cff" .. color .. string.format(L.level_from, need.from) .. "|r"
end

-- Сетка: сколько столбцов показать и где они начинаются; лишние персонажи — за полосой прокрутки.
local function GridColumns(count)
  local view = ns.GetDB().gridView == "all" and GRID_ALL or GRID_SCROLL
  local fixed = 8 + 18 + 40 + 40 + COLUMN_GAP * 4 + RULE_GAP
  local shown = math.min(count, view.visible)
  while shown > 1 and S.listWidth - fixed - shown * view.cell < MIN_TEXT_WIDTH do
    shown = shown - 1
  end
  local cols = Columns({
    { key = "icon", w = 18 },
    { key = "boss", flex = 1, label = "col_boss", rule = true },
    { key = "diff", w = 40, label = "col_diff", tip = "tip_col_diff" },
    { key = "mount", flex = 1.3, label = "col_mount" },
    { key = "grid", w = shown * view.cell },
    { key = "total", w = 40, right = true, bold = true, label = "col_total", tip = "tip_col_total" },
  }, S.listWidth)
  grid.shown, grid.cell, grid.letters = shown, view.cell, view.letters
  grid.x = cols[5].x
  grid.overflow = count > shown
  return cols
end

-- Цвет шанса: от 63 % (ожидаемое выпадение уже прошло) — оранжевый, от 30 % — жёлтый.
local function ChanceColor(n, p)
  local v = n > 0 and (p > 0 and p < 1 and ns.ChanceValue(n, p) or p) or 0
  if v >= 0.63 then
    return "ff9a3c", { 1, 0.6, 0.24 }, v
  elseif v >= 0.3 then
    return "ffd24a", { 1, 0.82, 0.29 }, v
  end
  return "c8c2b4", { 0.78, 0.76, 0.71 }, v
end

---------------------------------------------------------------------------
-- Свёрнутое внутри раздела
---------------------------------------------------------------------------
-- Последняя строка раздела — что в нём ещё есть, но не главное: «Не фармлю: 12», «Получено: 23», «Собраны раньше: 40». Это часть
-- раздела, а не новый раздел: стрелка — в столбце значков, серая подпись — там же, где имена.
local function FoldLine(cols, title, open, tip, onClick)
  return { cols = cols, fold = onClick, icon = open and P.Skin.ARROW or P.Skin.ARROW_RIGHT, text = title, tip = { title, tip },
    values = { [cols[2].key] = "|cffb3aa95" .. title .. "|r" } }
end

-- items — строки раздела, make(item) — строка таблицы из неё; раскрытые — бледные, под подписью. Что раскрыто, помним до /reload (S.folds).
local function Folded(key, open)
  S.folds = S.folds or {}
  if S.folds[key] ~= nil then
    return S.folds[key]
  end
  return open
end

local function Toggle(key, open)
  return function()
    S.folds[key], S.foldRev = not open, (S.foldRev or 0) + 1
    UI.Refresh()
  end
end

local INNER = 24   -- на сколько сдвинута вложенная строка: значок — под началом названия

local function AddFold(list, key, cols, title, tip, items, make, open)
  open = Folded(key, open)
  list[#list + 1] = FoldLine(cols, title, open, tip, Toggle(key, open))
  for i, item in ipairs(open and items or {}) do
    local elem = make(item)
    elem.dim, elem.stripe = true, i % 2 == 0
    for column, text in pairs(elem.values) do
      elem.values[column] = column == elem.bright and text or "|cff8c8c8c" .. text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") .. "|r"
    end
    list[#list + 1] = elem
  end
end

---------------------------------------------------------------------------
-- Содержимое вкладок: { list, empty, url, summary, cols, attempts, grid }
---------------------------------------------------------------------------
-- Вкладка «Журнал»: записи аддона, новые сверху: когда, кто, что и где. Много отметок за раз («Фармить так же, как») — одной строкой.
local logCols
local function JournalView(db)
  logCols = logCols or Columns({
    { key = "when", w = 74, label = "col_when" },
    { key = "who", flex = 0.7, label = "col_who" },
    { key = "what", flex = 2, label = "col_log" },
    { key = "where", flex = 1.6, label = "col_where" },
  }, S.listWidth)
  local classes = {}
  for key, c in pairs(type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" then
      classes[key], classes[c.guid or key] = c.classFile, c.classFile
    end
  end
  local list, batches, places = {}, {}, {}
  for _, rec in ipairs(db.kills) do
    if rec.batch then batches[rec.batch] = (batches[rec.batch] or 0) + 1 end
  end
  -- мировые боссы, рары и отметки вручную пишутся без места: оно — в строке списка, имена босса там на нескольких языках
  local function Place(name, m)
    if places[name] == nil then
      places[name] = m
    elseif places[name] and places[name].place ~= m.place then
      places[name] = false   -- тёзка в другом месте: где именно, запись не говорит
    end
  end
  local sheet = type(MountSheetSyncSheet) == "table" and MountSheetSyncSheet or {}
  for _, rows in ipairs({ type(sheet.mounts) == "table" and sheet.mounts or {}, type(sheet.had) == "table" and sheet.had or {} }) do
    for _, m in ipairs(rows) do
      if type(m) == "table" and m.boss and m.place then
        for _, name in ipairs(type(m.names) == "table" and m.names or {}) do
          Place(name, m)
        end
        Place(ns.Norm(m.boss), m)
        Place(ns.Norm(ns.Shown(m, "boss")), m)
      end
    end
  end
  local function Where(rec)
    if rec.instance or rec.place then
      return rec.instance or ns.Shown(rec, "place")
    end
    local m = rec.boss and rec.kind ~= "mount" and rec.kind ~= "reset" and places[ns.Norm(rec.boss)]
    return m and ns.Shown(m, "place") or ""
  end
  for i = #db.kills, 1, -1 do
    local rec = db.kills[i]
    local n = rec.batch and batches[rec.batch]
    if n ~= false then   -- «Фармить так же, как»: все строки — одной
      if n then
        batches[rec.batch] = false
      end
      local line = { cols = logCols, stripe = #list % 2 == 1, values = {
        when = "|cff8c8c8c" .. ns.ShortDate(rec.time or 0, true) .. "|r",
        who = ClassColored(rec.char or "?", classes[rec.charKey]),
        what = P.LogText(rec, n),
        where = Grey(Safe(Where(rec))),
      } }
      if ns.Journal.CanForget(rec) then
        line.forget, line.tip = rec, { Safe(rec.boss), L.log_forget_tip }
      end
      list[#list + 1] = line
    end
  end
  return { list = list, cols = #list > 0 and logCols or nil, empty = L.journal_empty, log = true }
end

local NO_DATA = {
  list = {},
  url = true,
}

local function NoDataView()
  NO_DATA.empty = L.left_nodata .. "\n\n" .. L.left_alone .. "\n\n" .. L.left_getprogram   -- MSS-07: что уже работает, когда появятся данные
  return NO_DATA
end

-- ID маунта, которого знает игра (у него есть значок): только такой можно открыть в журнале.
local function KnownMount(id)
  return ns.MountIcon(id) and tonumber(id) or nil
end

-- Куда ведут щелчки по строке: путеводитель и путь к входу в рейд или подземелье, а к мировому боссу — метка, где его показывает игра.
local function WithPlace(elem, item)
  -- от чего ещё зависит добыча (Basics.lua): важнее совета, а иногда и говорит то же самое
  local said
  elem.ruleTip, said = ns.DropRule(item.raw or item)
  if ns.RaidSize(item.raw or item) then   -- 10 и 25 - две строки, а взять за неделю можно одного
    elem.ruleTip = elem.ruleTip .. "\n" .. L.lock_once
  end
  elem.farmTip = not said and ns.FarmTip(item.id) or nil
  elem.zoneFor = (ns.ASSAULT_MOUNTS[tonumber(item.id) or 0] or ns.FRONT_RARES[tonumber(item.id) or 0]) and item.id or nil
  elem.instance = ns.ItemInstance(item)
  elem.anchorTip = ns.AnchorTip(elem.instance)
  -- «~12 мин на заход (по 5)», по заходам игрока (Runs.lua); сложности — те же, что у столбца «Мин.» (строка «Попыток» — raw)
  elem.runTip = ns.RunTip and ns.RunTip(elem.instance, ns.RunDiffs(item))
  elem.encounter = tonumber(item.je)
  elem.world = item.kind == "world" or nil
  elem.spot = item.kind == "rare" and ns.RARE_SPOTS and ns.RARE_SPOTS[tonumber(item.id)] or nil
  elem.spotMount = elem.spot and tonumber(item.id) or nil
  elem.route = (elem.instance and (item.kind == "raid" or item.kind == "dungeon")) or (elem.world and elem.encounter ~= nil)
    or elem.spot ~= nil or nil
  elem.placeName = ns.Shown(item, "place")
  elem.bossName = ns.Shown(item, "boss")
  return elem
end

-- Последняя ячейка убитой строки: «убит» или «снова через …» (оставшееся время — на момент показа).
local function DoneWords(entry)
  return (ns.DoneText(entry):gsub("^%s*—%s*", ""))
end

local function DoneStatus(entry)
  return Grey(DoneWords(entry))
end

local ruler
local function TextWidth(text)
  ruler = ruler or S.frame:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  ruler:SetText(text)
  ruler:Hide()
  return ruler:GetStringWidth()
end

-- Имена через запятую: чему не хватило места - числом («Пылающий дракон +1»), а не обрезанным словом. Все - в подсказке строки.
function P.NamesIn(list, width)
  local text = Safe(table.concat(list, ", "))
  for n = #list - 1, 1, -1 do
    if TextWidth(text) <= width then
      break
    end
    text = Safe(table.concat(list, ", ", 1, n)) .. " |cff8c8c8c+" .. (#list - n) .. "|r"
  end
  local name = #list > 1 and list[1] or ""
  while name ~= "" and TextWidth(text) > width do   -- и одному имени с числом тесно: короче становится имя, число остаётся
    name = name:gsub("[%z\1-\127\194-\244][\128-\191]*$", ""):gsub("%s+$", "")
    text = Safe(name) .. "… |cff8c8c8c+" .. (#list - 1) .. "|r"
  end
  return text
end

-- Столбцы убитой строки: сколько места нужно последней ячейке, столько она и займёт. Текстов без времени единицы, меряем раз.
local widths = {}
local function DoneColumns(entry)
  local _, done = LeftColumns()
  -- «снова через …» меняется каждую минуту: место - под самый длинный срок
  local text = entry.againAt and (string.format(L.left_again, ns.FormatDuration(86399)):gsub("^%s*—%s*", "")) or DoneWords(entry)
  if (widths[text] or 0) == 0 then   -- 0 — шрифт ещё не готов: в следующий раз измерим снова
    widths[text] = TextWidth(text)
  end
  for i, cols in ipairs(done) do
    if i == #done or widths[text] + (entry.againAt and 4 or 0) <= cols[#cols].w then
      return cols
    end
  end
end

local function AgainLine(item)
  local again = ns.NextTry(item)
  return again and again > 0 and string.format(L.tip_again, ns.FormatDuration(again)) or nil
end

-- Строка таблицы у персонажа: осталось — со счётчиком попыток, убита — серая, с галочкой.
local function RemainingRow(entry, menu, stripe, level)
  local item = entry.item
  local tip = { Safe(ns.Shown(item, "mount")), BossAndDiff(ns.Shown(item, "boss"), item.diff) }
  if Safe(ns.Shown(item, "place")) ~= "" then
    tip[#tip + 1] = Safe(ns.Shown(item, "place"))
  end
  local n, p, id = ns.ItemAttempts(item)
  tip[#tip + 1] = ns.OddsText(item, p)
  tip[#tip + 1] = ns.LevelText(item)
  if entry.done then
    local again = not entry.againAt and not entry.front and AgainLine(item) or nil
    tip[#tip + 1] = again
    local later = again and { item = item, line = #tip }
    if n and n > 0 then
      tip[#tip + 1] = string.format(L.boss_hint, n, ns.FormatChance(n, p))
    end
    return WithPlace({ waiting = entry.againAt and entry, later = later, cols = DoneColumns(entry), done = true, icon = DONE_TEXTURE, mountID = KnownMount(item.id or id), stripe = stripe, tip = tip, values = {
      boss = "|cff8c8c8c" .. ShortBoss(ns.Shown(item, "boss")) .. "|r",
      diff = Grey(ShortDiff(item.diff)),
      level = LevelCell(item),
      mount = "|cff8c8c8c" .. Safe(ns.Shown(item, "mount")) .. "|r",
      place = Grey(Safe(ns.Shown(item, "place"))),
      n = Grey(n and n > 0 and tostring(n) or ""),
      status = DoneStatus(entry),
    } }, item)
  end
  local diff = Muted(ShortDiff(item.diff))
  if entry.killed then
    diff = PartsText(entry.killed, "ffd9d3c4")
  end
  local chance = ns.IsSure(item) and "|cff7fdc7f100%|r" or "|cff8c8c8c-|r"   -- падает всегда: видно и без подсказки
  if n and n > 0 then
    chance = "|cff" .. ChanceColor(n, p) .. ns.FormatChance(n, p) .. "|r"
    tip[#tip + 1] = string.format(L.boss_hint, n, ns.FormatChance(n, p))
  end
  if entry.repeatable then
    tip[#tip + 1] = ns.RepeatText(item)
  end
  local elem = WithPlace({ cols = LeftColumns(), icon = ns.MountIcon(item.id or id), mountID = KnownMount(item.id or id), stripe = stripe, repeats = entry.repeatable, tip = tip, entry = menu and entry or nil, values = {
    boss = ShortBoss(ns.Shown(item, "boss")),
    diff = diff,
    level = LevelCell(item, level),
    mount = "|cffc9a0ff" .. Safe(ns.Shown(item, "mount")) .. "|r",
    place = Grey(Safe(ns.Shown(item, "place"))),
    n = n and n > 0 and tostring(n) or "|cff8c8c8c-|r",
    chance = chance,
  } }, item)
  if entry.own then
    elem.ruleTip = nil   -- предупреждать не о чем
  end
  return elem
end

-- Вкладка «Осталось» у персонажа: строки «Нет» из таблицы, убитые после обновления списка — с галочкой внизу группы.
-- own — список текущего персонажа: только у него правый щелчок «Не фармлю».
local function RemainingView(r, own)
  if r.state == "nodata" then
    return NoDataView()
  end
  if r.state == "nochar" then
    return { list = {}, empty = string.format(L.left_hidden, r.name or "?") }
  end
  S.showLevels = false
  for _, c in ipairs(ns.GetAllRemaining()) do
    S.showLevels = S.showLevels or c.r.early ~= nil and #c.r.early > 0
  end
  local query = P.Query()
  if query then
    r = P.FoundList(r)
  end
  local list, shown, found = {}, 0, 0
  -- что этот персонаж не фармит — в том же разделе, свёрнуто: снятое возвращают там же, где сняли
  local off, skip, unwanted = {}, ns.HiddenKinds(), 0   -- unwanted - строки списка, которые убрали галочки «Какие маунты собираю»
  for _, item in ipairs(own and r.off or {}) do
    if item.src ~= "reward" and (item.kind == "raid" or item.kind == "dungeon") and not skip[item.kind] then
      if ns.Wanted(item) then
        local kind = ns.GroupOf(item)
        off[kind] = off[kind] or {}
        table.insert(off[kind], item)
      else
        unwanted = unwanted + 1
      end
    end
  end
  local function OffRow(item)
    local elem = RemainingRow({ item = item }, false, nil, r.level)
    elem.again = item
    return elem
  end
  -- кому сюда рано по уровню (Basics.lua) — тоже внутри раздела, ближайшее сверху
  local early = {}
  for _, e in ipairs(r.early or {}) do
    local kind = ns.GroupOf(e.item)
    early[kind] = early[kind] or {}
    table.insert(early[kind], e.item)
  end
  for _, list in pairs(early) do
    local at = {}
    for i, item in ipairs(list) do
      at[item] = i
    end
    table.sort(list, function(a, b)
      local x, y = ns.LevelNeed(a).from, ns.LevelNeed(b).from
      if x ~= y then
        return x < y
      end
      return at[a] < at[b]
    end)
  end
  local function EarlyRow(item)
    local elem = RemainingRow({ item = item }, false, nil, r.level)
    elem.bright = "level"
    return elem
  end
  -- чего сейчас не добыть вовсе (ns.IsClosed): почему, говорит подсказка строки
  local closed = {}
  for _, e in ipairs(r.closed or {}) do
    local kind = ns.GroupOf(e.item)
    closed[kind] = closed[kind] or {}
    table.insert(closed[kind], e.item)
  end
  local function ClosedRow(item)
    return RemainingRow({ item = item }, false, nil, r.level)
  end
  -- Убитые - в каждом разделе одной свёрнутой строкой (галочка в настройках, сначала выключена): и те, что программа уже отметила в
  -- таблице, - без галочки их тут нет совсем. Другу босс может быть ещё нужен, а дорога к нему - щелчком по этой же строке.
  local gather, killed = ns.GetDB().showKilled == true or query ~= nil, {}
  local function Gather(entry)
    local kind = ns.GroupOf(entry.item)
    if kind ~= "reward" then
      killed[kind] = killed[kind] or {}
      table.insert(killed[kind], entry)
    end
  end
  if gather then
    for _, entry in ipairs(r.items) do
      if entry.done then
        Gather(entry)
      end
    end
    for _, item in ipairs(r.marked or {}) do
      Gather({ item = item, done = true, known = true })
    end
  end
  local function KilledRow(entry)
    local elem = RemainingRow(entry, false, nil, r.level)
    elem.done, elem.icon = nil, ns.MountIcon(elem.mountID)   -- галочка у каждой ни к чему: что они убиты, говорит подпись
    return elem
  end
  -- Свёрнутая часть раздела. При поиске раскрыта, и свёрнутое тогда не запоминается: ищут как раз то, чего в списке не видно.
  local function Fold(name, kind, title, tip, items, make)
    if items then
      found = found + #items
      AddFold(list, (query and query .. "|" or "") .. name .. "_" .. kind, (LeftColumns()), string.format(title, #items), tip, items, make, query ~= nil)
    end
  end
  local note = ns.RemainingNote(r)
  if note then
    list[#list + 1] = Line((r.afterReset and "|cff8cff8c" or "|cffff9a4d") .. note .. "|r")
  end
  for _, kind in ipairs(ns.KIND_ORDER) do
    local group = {}
    for _, entry in ipairs(r.items) do
      if kind ~= "reward" and not (gather and entry.done) and ns.GroupOf(entry.item) == kind then   -- достижения — на своей вкладке
        group[#group + 1] = entry
      end
    end
    if #group > 0 or killed[kind] or off[kind] or early[kind] or closed[kind] then
      list[#list + 1] = GroupLine(kind)
      shown, found = shown + #group + #(killed[kind] or {}), found + #group
      local stripe = false
      for pass = 1, 2 do   -- сначала то, что осталось, потом убитые
        for _, entry in ipairs(group) do
          if entry.done == (pass == 2) then
            local menu = own and kind ~= "world" and kind ~= "rare" and kind ~= "guaranteed" and kind ~= "mobs" and not entry.done
            list[#list + 1] = RemainingRow(entry, menu, stripe, r.level)
            stripe = not stripe
          end
        end
      end
      Fold("killed", kind, L.left_killed_n, L.tip_left_killed, killed[kind], KilledRow)
      Fold("off", kind, L.left_off, L.tip_left_off, off[kind], OffRow)
      Fold("early", kind, L.left_early, L.tip_left_early, early[kind], EarlyRow)
      Fold("closed", kind, L.left_closed, L.tip_left_closed, closed[kind], ClosedRow)
    end
  end
  local hiddenText = ns.HiddenText()
  local from = ns.FirstLevel(r.early)
  for _, e in ipairs(r.skipped or {}) do
    if e.unwanted and e.item.src ~= "reward" and (gather or not e.marked) then
      unwanted = unwanted + 1
    end
  end
  if query then
    if found == 0 then
      local text = P.NotFound({ r })
      list[#list + 1] = Line("|cffb3aa95" .. text .. "|r", nil, { text })
    end
  elseif r.total == 0 and from then
    table.insert(list, note and 2 or 1, Line("|cffb3aa95" .. string.format(L.left_allearly, from) .. "|r"))
  elseif r.total == 0 and shown > 0 then
    -- строки есть, просто в счёт недели они не входят («Можно повторять», рары «100 %»)
  elseif r.total == 0 and next(off) then
    table.insert(list, note and 2 or 1, Line("|cffb3aa95" .. L.left_alloff .. "|r"))
  elseif r.total == 0 and not hiddenText and unwanted == 0 then
    list[#list + 1] = Line("|cff8c8c8c" .. L.left_norows .. "|r")
  elseif r.total > 0 and r.left == 0 then
    list[#list + 1] = Line("|cff8cff8c" .. (hiddenText and L.left_shown_done or L.left_alldone) .. "|r")
  end
  P.AddHiddenLine(list)
  P.AddMovesLine(list, unwanted)
  local function Summary()
    return query and P.FoundHead(found) or "|cff8c8c8c" .. (ns.standalone and string.format(L.left_live, r.left, r.total) or string.format(L.left_head, r.left, r.total, ns.FormatWhen(r.generated)))
      .. (ns.HolidayHead and ns.HolidayHead() or "") .. "|r"
  end
  -- Прошла минута, а список прежний: переписать только время — в шапке, у строк с откатом (3.2.3) и в подсказках убитых.
  local function Tick()
    S.summaryText:SetText(Summary())
    for _, elem in ipairs(list) do
      if elem.waiting then
        elem.values.status = DoneStatus(elem.waiting)
      end
      if elem.later then
        elem.tip[elem.later.line] = AgainLine(elem.later.item) or elem.tip[elem.later.line]
      end
    end
    S.listBox:ForEachFrame(function(button)
      if button.elem and button.elem.waiting then
        P.DrawCells(button, button.elem)
      end
    end)
  end
  return { list = list, cols = LeftColumns(), remaining = true, summary = Summary(), tick = Tick }
end

-- Вкладка «Достижения»: достижение (щелчок — открыть его), условие, маунт. Полученное — свёрнуто внизу раздела. Попыток у них нет.
local achCols
-- Следить за достижением (3.3.0): галочка в строке, а следит сама игра - её список заданий справа на экране. Не больше десяти сразу, так решила
-- игра; снимет или поставит его игрок в её окне достижений - галочка это покажет (CONTENT_TRACKING_UPDATE).
local TRACK = C_ContentTracking and C_ContentTracking.StartTracking and C_ContentTracking.StopTracking and C_ContentTracking.IsTracking
  and Enum and Enum.ContentTrackingType and Enum.ContentTrackingType.Achievement

function P.IsTracked(id)
  local ok, on = pcall(C_ContentTracking.IsTracking, TRACK, id)
  return ok and on == true
end

--- Отдаёт, следит ли игра за ним теперь; отказала - говорит почему.
function P.Track(id, on)
  if S.demo then   -- пример в «?»: чужого списка заданий не трогаем
    return false
  end
  if on then
    local ok, err = pcall(C_ContentTracking.StartTracking, TRACK, id)
    local full = Enum.ContentTrackingError and Enum.ContentTrackingError.MaxTracked
    if ok and err ~= nil and err == full then
      local most = Constants and Constants.ContentTrackingConsts and Constants.ContentTrackingConsts.MaxTrackedAchievements or 10
      ns.Print(string.format(L.track_full, most))
    elseif not ok or err ~= nil and not P.IsTracked(id) then
      ns.Print(L.track_failed)
    end
  else
    pcall(C_ContentTracking.StopTracking, TRACK, id, Enum.ContentTrackingStopType and Enum.ContentTrackingStopType.Manual or 2)
  end
  return P.IsTracked(id)
end

-- Номер достижения, за которым можно следить: игра его знает, и оно ещё не получено.
local function Trackable(item, info)
  return TRACK and info and not info.completed and tonumber(item.ach) or nil
end

if TRACK then
  local watch = CreateFrame("Frame")
  ns.Listen(watch, "CONTENT_TRACKING_UPDATE")
  watch:SetScript("OnEvent", function(_, _, kind)
    if kind == TRACK then
      S.story = S.story + 1   -- «Достижения» рисуются заново (UI.Plan.lua так же ждёт полученных)
      UI.RequestRefresh()
    end
  end)
end

local function AchievementColumns()
  if not achCols then
    achCols = Columns({
      { key = "icon", w = 18 },
      { key = "boss", flex = 1.3, label = "col_ach" },
      { key = "cond", flex = 1.6, label = "col_cond" },
      { key = "mount", flex = 1.4, label = "col_mount" },
      TRACK and { key = "track", w = 60, label = "col_track", tip = "tip_track" } or nil,
    }, S.listWidth)
  end
  return achCols
end

-- Достижение из игры: получено ли (на аккаунте) и его условие на языке игры. nil — игра его не знает.
local function AchievementInfo(id)
  if not id or not GetAchievementInfo then
    return nil
  end
  local ok, _, name, _, completed, _, _, _, description = pcall(GetAchievementInfo, id)
  if not ok or not name then
    return nil
  end
  return { completed = completed and true or false, description = type(description) == "string" and description or "" }
end

local ACH_GROUPS = { "raid", "dungeon", "mplus", "other" }

local function AchievementGroupTitle(group)
  if group == "mplus" then
    return L.ach_group_mplus
  elseif group == "other" then
    return L.ach_group_other
  end
  return ns.KindTitle(group)
end

-- Достижение получено: оно есть на аккаунте, маунт уже собран («Собрано?») или есть в коллекции.
local function AchievementDone(item, info)
  if item.demo ~= nil then   -- пример в «?» (UI.Tour.lua)
    return item.demo
  end
  -- у маунта за седло достижение — нынешнее, на седло: получено ли оно, о маунте не говорит
  if (info and info.completed and item.via ~= "saddle") or item.got then
    return true
  end
  local id = tonumber(item.id)
  if id and C_MountJournal and C_MountJournal.GetMountInfoByID then
    local ok, _, _, _, _, _, _, _, _, _, _, collected = pcall(C_MountJournal.GetMountInfoByID, id)
    return ok and collected == true
  end
  return false
end

-- Маунты за «Затерянное во времени седло»: одно достижение, один маунт на выбор. Поэтому и строка одна, а маунты — внутри неё:
-- значок и название под названием достижения, дальше — чьей наградой маунт был (место на оба столбца).
local pickCols
local function PickColumns()
  if not pickCols then
    local cols = AchievementColumns()
    local name, cond, mount = cols[2], cols[3], cols[4]
    pickCols = { cols[1], { key = "mount", x = name.x + INNER + 2, w = name.w - INNER - 2 }, { key = "was", x = cond.x, w = mount.x + mount.w - cond.x } }
  end
  return pickCols
end

-- Без маунтов, которых игрок не собирает (галочки в настройках), и сколько их было.
local function Collecting(rows)
  local out = {}
  for _, m in ipairs(rows) do
    if ns.Wanted(m) then
      out[#out + 1] = m
    end
  end
  return out, #rows - #out
end

local function AchievementsView(rows)
  if not rows then
    return NoDataView()
  end
  if #rows == 0 then
    return { list = {}, empty = L.ach_empty }
  end
  local unwanted
  rows, unwanted = Collecting(rows)
  local cols = AchievementColumns()
  local groups = {}
  for _, item in ipairs(rows) do
    local info = AchievementInfo(tonumber(item.ach))
    local group = item.group or (item.kind == "raid" and "raid" or "dungeon")
    groups[group] = groups[group] or {}
    local saddle = item.via == "saddle"
    -- маунт прошлого сезона: «Затерянное во времени седло», а чьей наградой он был — в подсказке
    -- какой он, говорит сама строка списка («Мастер ключей … / седло», «Мифик ключей > седло» — новая расцветка): переводы
    -- называют только достижение
    local raw, shown = Safe(item.boss), Safe(ns.Shown(item, "boss"))
    local was = saddle and raw:find("%s/%s") and (shown:match("^(.-)%s+/%s+") or shown) or nil
    table.insert(groups[group], { item = item, info = info, saddle = saddle, was = was, fresh = saddle and raw:find(">", 1, true) ~= nil,
      name = saddle and L.ach_saddle or shown, done = AchievementDone(item, info) })
  end
  local list, earned, total = {}, 0, 0
  for _, group in ipairs(ACH_GROUPS) do
    local items = groups[group]
    if items then
      table.sort(items, function(a, b)
        if a.saddle ~= b.saddle then
          return not a.saddle   -- сначала достижения этого сезона, за ними маунты за седло
        end
        if a.done ~= b.done then
          return not a.done   -- ещё не полученные — сверху
        end
        if a.name ~= b.name then
          return a.name < b.name
        end
        return Safe(ns.Shown(a.item, "mount")) < Safe(ns.Shown(b.item, "mount"))
      end)
      list[#list + 1] = { text = "|cffffd200" .. AchievementGroupTitle(group) .. "|r", group = true }
      local done, open, pick = {}, 0, {}
      local function Condition(a)
        return Safe(ns.ConditionText(tonumber(a.item.ach), a.info and a.info.description ~= "" and a.info.description or nil) or a.item.diff)
      end
      local function Row(a)
        local item = a.item
        local past = a.done and a.was   -- собранный маунт прошлого сезона: за что он был, а не за что его дают теперь
        local name, cond = past or a.name, past and L.ach_past or Condition(a)
        local mount = Safe(ns.Shown(item, "mount"))
        local tip = { mount, name, cond }
        if a.done then
          tip[#tip + 1] = "|cff8cff8c" .. L.ach_done .. "|r"
        end
        if a.was and not past then
          tip[#tip + 1] = "|cff8c8c8c" .. string.format(L.ach_saddle_was, a.was) .. "|r"
        elseif a.fresh and not past then
          tip[#tip + 1] = "|cff8c8c8c" .. L.ach_saddle_new .. "|r"
        end
        return { cols = cols, icon = ns.MountIcon(item.id), mountID = KnownMount(item.id), achievement = not past and tonumber(item.ach) or nil,
          track = not a.done and Trackable(item, a.info) or nil,
          tip = tip, values = { boss = name, cond = Muted(cond), mount = "|cffc9a0ff" .. mount .. "|r" } }
      end
      for _, a in ipairs(items) do
        total = total + 1
        if a.done then
          earned = earned + 1
          done[#done + 1] = a
        elseif a.saddle then
          pick[#pick + 1] = a
        else
          local elem = Row(a)
          elem.stripe = open % 2 == 1
          open = open + 1
          list[#list + 1] = elem
        end
      end
      if #pick == 1 then   -- выбирать не из чего: обычная строка
        local elem = Row(pick[1])
        table.insert(elem.tip, L.tip_saddle)
        if pick[1].info and pick[1].info.completed then
          table.insert(elem.tip, 4, "|cff8cff8c" .. L.ach_earned .. "|r")
        end
        list[#list + 1] = elem
      elseif #pick > 1 then
        local first = pick[1]
        local shown = Folded("ach_pick", true)
        local tip = { first.name, Condition(first), L.tip_saddle, "|cff8c8c8c" .. L.tip_row_fold .. "|r" }
        if first.info and first.info.completed then
          table.insert(tip, 3, "|cff8cff8c" .. L.ach_earned .. "|r")
        end
        list[#list + 1] = { cols = cols, stripe = open % 2 == 1, fold = Toggle("ach_pick", shown), icon = shown and P.Skin.ARROW or P.Skin.ARROW_RIGHT,
          achievement = tonumber(first.item.ach), track = Trackable(first.item, first.info), tip = tip, values = { boss = first.name, cond = Muted(Condition(first)), mount = string.format(L.ach_pick, #pick) } }
        for i, a in ipairs(shown and pick or {}) do
          local elem = Row(a)
          elem.cols, elem.inner, elem.achievement, elem.track, elem.stripe = PickColumns(), INNER, nil, nil, (open + i) % 2 == 1
          elem.values.was = Grey(a.was and string.format(L.ach_saddle_was, a.was) or a.fresh and L.ach_saddle_new or "")
          list[#list + 1] = elem
        end
      end
      if #done > 0 then
        AddFold(list, "ach_" .. group, cols, string.format(L.ach_got, #done), L.tip_fold, done, Row)
      end
    end
  end
  P.AddMovesLine(list, unwanted)
  return { list = list, cols = cols, summary = "|cff8c8c8c" .. string.format(L.ach_head, total, earned) .. "|r" }
end

-- Вкладка «Выпавшие» (ns.GetDrops): маунт, босс, с какой попытки, когда и кому. С 3.0.8 — по группам, как «Осталось»
-- (рейды, подземелья, мировые боссы, рары; d.group), внутри группы — как пришло: новые сверху, собранное раньше — внизу.
local dropCols

-- Собран до аддона, и о нём известно только имя: ни даты, ни попыток.
function UI.DroppedBefore(d)
  return d.old and not d.bought and not (tonumber(d.n) and d.n > 0) or false
end

function UI.DropsView(rows)
  if not rows then
    return NoDataView()
  end
  if #rows == 0 then
    return { list = {}, empty = L.drops_empty }
  end
  dropCols = dropCols or Columns({
    { key = "icon", w = 18 },
    { key = "mount", flex = 1.3, label = "col_mount" },
    { key = "boss", flex = 1.3, label = "col_boss" },
    { key = "n", w = 64, right = true, bold = true, label = "col_attempts" },
    { key = "chance", w = 80, right = true, label = "col_drop_chance" },
    { key = "total", w = 84, right = true, bold = true, label = "col_drop_total", tip = "tip_col_drop_total" },
    { key = "when", w = 84, right = true, label = "col_when" },
  }, S.listWidth)
  local cols, list, stripe = dropCols, {}, false
  local rank, sorted = {}, {}
  for i, kind in ipairs(ns.KIND_ORDER) do
    rank[kind] = i
  end
  for i, d in ipairs(rows) do
    sorted[i] = { d = d, i = i, r = rank[d.group] or #ns.KIND_ORDER + 1 }   -- без группы (старый список) — в конце
  end
  table.sort(sorted, function(a, b)
    if a.r ~= b.r then
      return a.r < b.r
    end
    return a.i < b.i
  end)
  local function Row(d)
    -- без дыр в списке: подсказка идёт до первого nil
    local tip = { Safe(d.name), Safe(d.boss) }
    if d.bought then
      tip[2] = L.drops_bought .. (d.char and ": " .. Safe(d.char) or "")
      tip[3] = L.drops_bought_tip
      tip[4] = d.n and d.n > 0 and string.format(L.drops_bought_n, d.n, Safe(d.boss)) or nil
    elseif d.char then
      tip[#tip + 1] = string.format(L.drops_who, Safe(d.char))   -- кому выпал (раньше — столбец «Персонаж»)
    end
    if d.rarity then
      tip[#tip + 1] = "|cff8c8c8c" .. L.drops_rarity .. "|r"
    end
    return { cols = cols, icon = ns.MountIcon(d.id), mountID = KnownMount(d.id), drop = d.id and d or nil,
      tip = tip, values = {
        mount = "|cffc9a0ff" .. Safe(d.name) .. "|r",
        boss = d.bought and Grey(L.drops_bought) or Safe(d.boss),
        n = d.n and d.n > 0 and tostring(d.n) or "-",
        chance = d.bought and "-" or ns.FormatDropChance(d.p) or "",
        when = d.time and d.time > 0 and ns.FullDate(d.time) or (d.old and "|cff8c8c8c" .. L.drops_earlier .. "|r" or "-"),
        -- шанс за все попытки к выпадению (как «Шанс за все попытки» на листе «Выпавшие маунты»): 1 - (1 - p)^n
        total = not d.bought and d.n and d.n > 0 and tonumber(d.p) and "|cff" .. ChanceColor(d.n, d.p) .. ns.FormatChance(d.n, d.p) .. "|r" or "-",
      } }
  end
  -- собранное до аддона, о чём известно только имя, — свёрнуто внизу раздела; нет ничего другого — раскрыто
  local before, known, group = {}, false, nil
  local function Before()
    if #before > 0 then
      AddFold(list, "before_" .. tostring(group), cols, string.format(L.drops_before, #before), L.tip_drops_before, before, Row, not known)
      before = {}
    end
  end
  for _, s in ipairs(sorted) do
    s.before = UI.DroppedBefore(s.d)
    known = known or not s.before
  end
  for _, s in ipairs(sorted) do
    local d = s.d
    if d.group ~= group then
      Before()
      group = d.group
      stripe = false
      if rank[group] then
        list[#list + 1] = GroupLine(group)
      end
    end
    if s.before then
      before[#before + 1] = d
    else
      local elem = Row(d)
      elem.stripe = stripe
      stripe = not stripe
      list[#list + 1] = elem
    end
  end
  Before()
  return { list = list, cols = cols }
end

-- Персонажи для столбцов сетки: имя, цвет класса (без класса — серый: персонаж другого аккаунта).
local function GridChars(all)
  local chars = {}
  for i, c in ipairs(all) do
    local color = c.classFile and RAID_CLASS_COLORS and RAID_CLASS_COLORS[c.classFile]
    chars[i] = { name = c.name, classFile = c.classFile, colored = ClassColored(c.name, c.classFile),
      hex = color and color.colorStr or "ffd9d9d9",
      r = color and color.r or 0.85, g = color and color.g or 0.85, b = color and color.b or 0.85 }
  end
  return chars
end

-- «Все персонажи»: строка таблицы и столбец на каждого персонажа.
local function GridView(rows, all)
  grid.chars = GridChars(all)
  local cols = GridColumns(#all)
  grid.offset = math.min(grid.offset, math.max(0, #all - grid.shown))
  local g, last = cols[5], cols[6]
  local repeatCols = { rule = cols.rule, cols[1], cols[2], cols[3], cols[4], { key = "status", x = g.x, w = last.x + last.w - g.x, right = true } }
  local list, kind, stripe = {}, nil, false
  local toKill, attempts = 0, 0
  local query = P.Query()
  local showOff = ns.GetDB().showOff == true or query ~= nil   -- ищут и то, что уже никому не нужно убивать
  local shown = 0
  for _, row in ipairs(rows) do
   if (showOff or not (row.offOnly or row.idle)) and (not query or P.Found(row.item)) then
    shown = shown + 1
    local repeats = row.kind == "repeat"   -- не в счёте недели и без кружков: попытки и шанс одной строкой
    if row.kind ~= "reward" and not repeats and not row.offOnly and not row.idle then
      toKill = toKill + 1
      attempts = attempts + row.total
    end
    if row.kind ~= kind then
      kind = row.kind
      stripe = false
      list[#list + 1] = GroupLine(kind)
    end
    local item = row.item
    local names, shownNames = {}, {}
    for i, name in ipairs(row.names) do
      names[name] = true
      shownNames[i] = Safe(name)
      local killed = row.killed and row.killed[name]
      if killed then
        local left = {}
        for _, p in ipairs(ns.PARTS) do
          if not killed[p] then
            left[#left + 1] = p
          end
        end
        shownNames[i] = shownNames[i] .. " (" .. table.concat(left, ", ") .. ")"
      end
    end
    local n, p, id = ns.ItemAttempts(item)
    -- кто фармит: коротко, полный список — под Alt (tipLong)
    local who = table.concat(shownNames, ", ")
    local whoShort = who
    if #shownNames > 3 and #shownNames == #all then
      whoShort = string.format(L.grid_tip_all, #all)
    elseif #shownNames > 3 then
      whoShort = string.format(L.grid_tip_more, Safe(row.names[1]), Safe(row.names[2]), #shownNames - 2)
    end
    local tip = { Safe(ns.Shown(item, "mount")), BossAndDiff(ns.Shown(item, "boss"), item.diff), whoShort ~= "" and whoShort or nil }
    local killedThisWeek, notFarming, tooEarly, taken, shut = {}, {}, {}, {}, {}
    for _, c in ipairs(all) do
      if row.done and row.done[c.name] == "front" then
        taken[#taken + 1] = Safe(c.name)
      elseif row.done and row.done[c.name] then
        killedThisWeek[#killedThisWeek + 1] = Safe(c.name)
      elseif row.off and row.off[c.name] then
        notFarming[#notFarming + 1] = Safe(c.name)
      elseif row.early and row.early[c.name] then
        tooEarly[#tooEarly + 1] = Safe(c.name) .. " (" .. string.format(L.level_from, row.early[c.name]) .. ")"
      elseif row.closed and row.closed[c.name] then
        shut[#shut + 1] = Safe(c.name)
      end
    end
    -- строка, где убивать некому (никто не фармит или все, кто фармит, уже убили), — серая
    local grey = row.offOnly or row.idle
    local mountColor, totalColor = grey and "|cff8c8c8c" or "|cffc9a0ff", grey and "|cff8c8c8c" or "|cffd8c98f"
    if #killedThisWeek > 0 then
      tip[#tip + 1] = "|cff8c8c8c" .. string.format((item.kind == "rare" and item.every ~= "weekly" or ns.DungeonCycle(item) == "daily" and not row.week) and L.grid_tip_today or L.grid_tip_done, table.concat(killedThisWeek, ", ")) .. "|r"
    end
    if #taken > 0 then   -- рар фронта: добычу дают раз в цикл, а он длиннее недели
      tip[#tip + 1] = "|cff8c8c8c" .. string.format(L.grid_tip_front, table.concat(taken, ", ")) .. "|r"
    end
    if #notFarming > 0 then
      tip[#tip + 1] = "|cff8c8c8c" .. string.format(L.grid_tip_none, table.concat(notFarming, ", ")) .. "|r"
    end
    if #tooEarly > 0 then
      tip[#tip + 1] = "|cff8c8c8c" .. string.format(L.grid_tip_early, table.concat(tooEarly, ", ")) .. "|r"
    end
    if #shut > 0 then
      tip[#tip + 1] = "|cff8c8c8c" .. string.format(L.grid_tip_closed, table.concat(shut, ", ")) .. "|r"
    end
    if repeats then
      tip[#tip + 1] = ns.RepeatText(item)
    end
    list[#list + 1] = WithPlace({ cols = repeats and repeatCols or cols, names = not repeats and names or nil, farm = names, repeats = repeats, killed = row.killed or false, done = row.done or false,
      off = row.off or false, early = row.early or false, closed = row.closed or false, who = row.who, gridItem = item, quiet = grey or nil, icon = ns.MountIcon(item.id or id), mountID = KnownMount(item.id or id), stripe = stripe,
      tip = tip, tipLong = who ~= whoShort and { [3] = who } or nil, values = {
        boss = ShortBoss(ns.Shown(item, "boss")),
        diff = Muted(ShortDiff(item.diff)),
        mount = mountColor .. Safe(ns.Shown(item, "mount")) .. "|r",
        total = totalColor .. (grey and "-" or row.total) .. "|r",
        status = repeats and (n and n > 0 and string.format(L.boss_hint, n, ns.FormatChance(n, p)) or "|cff8c8c8c" .. L.boss_hint_none .. "|r") or nil,
      } }, item)
    stripe = not stripe
   end
  end
  if shown == 0 and query then
    local lists = {}
    for i, c in ipairs(all) do
      lists[i] = c.r
    end
    local text = P.NotFound(lists)
    list[#list + 1] = Line("|cffb3aa95" .. text .. "|r", nil, { text })
  elseif shown == 0 then
    list[#list + 1] = Line("|cff8cff8c" .. (ns.HiddenText() and L.left_shown_done or L.all_empty) .. "|r")
  end
  P.AddHiddenLine(list)
  P.AddMovesLine(list, ns.GridUnwanted(showOff, query and P.Found))
  return { list = list, cols = shown > 0 and cols or nil, grid = shown > 0, remaining = true,
    summary = "|cff8c8c8c" .. (query and string.format(L.search_found, shown) or string.format(L.all_head, toKill, attempts)) .. "       " .. P.GridLegend() .. "|r" }
end

-- Сортировка и фильтры вкладки «Попытки» (запоминаются): db.attemptsView.
local function AttemptsState()
  local db = ns.GetDB()
  if type(db.attemptsView) ~= "table" then
    db.attemptsView = {}
  end
  local st = db.attemptsView
  st.sort = st.sort or "p"
  if st.sort == "value" then   -- до 3.2.2 «Мин.» сортировала по шансу за минуту
    st.sort, st.desc = "min", false
  end
  st.kind = st.kind or "all"
  if st.desc == nil then
    st.desc = true
  end
  return st
end

local function AttemptsSorted(rows, st)
  local out, query = {}, P.Query()
  for _, m in ipairs(rows) do
    if (st.kind == "all" or m.kind == st.kind) and not (st.hideZero and m.n == 0) and (not query or P.Found(m.raw)) then
      out[#out + 1] = m
    end
  end
  for _, m in ipairs(out) do
    m.runAvg = ns.RunAverage and ns.RunAverage(ns.ItemInstance(m), ns.RunDiffs(m)) or nil   -- средний заход, секунды (Runs.lua)
  end
  local function value(m)
    if st.sort == "min" then
      return m.runAvg or 0
    elseif st.sort == "name" or st.sort == "boss" then
      return tostring(m[st.sort] or "")
    elseif st.sort == "p" then
      return ns.ChanceRank(m)
    end
    return m[st.sort] or 0
  end
  table.sort(out, function(a, b)
    if st.sort == "min" and (a.runAvg == nil) ~= (b.runAvg == nil) then
      return a.runAvg ~= nil   -- без замеров - в конце при любом порядке
    end
    local x, y = value(a), value(b)
    if x == y then
      return a.name < b.name
    end
    if st.desc then
      return x > y
    end
    return x < y
  end)
  return out
end

-- Вкладка «Попытки»: маунт, босс, сложность, попыток, шанс с полоской, сколько персонажей ещё могут.
local function AttemptsView(rows, chars)
  if #rows == 0 then
    return { list = {}, empty = ns.standalone and L.attempts_all or L.attempts_empty, attempts = true }
  end
  local cols = AttemptsColumns()
  local sorted, unwanted = Collecting(AttemptsSorted(rows, AttemptsState()))   -- не собираемые - из тех, что прошли фильтр
  local list = {}
  for i, m in ipairs(sorted) do
    local count = m.n > 0 and string.format(L.boss_hint, m.n, ns.FormatChance(m.n, m.p)) or L.boss_hint_none
    local tip = { Safe(m.name), BossAndDiff(m.boss, m.diff), count }
    local p = tonumber(m.p)
    if m.n > 0 and p and p > 0 and p <= 1 and ns.FormatChance(m.n, p) ~= "-" then
      local dry = p == 1 and 0 or math.max(1e-100, (1 - p) ^ m.n)
      tip[#tip + 1] = string.format(L.dry, ns.FormatChance(1, dry))
    end
    if (m.coins or 0) > 0 then
      tip[#tip + 1] = "|cff8c8c8c" .. string.format(L.attempts_coins, m.coins) .. "|r"
    end
    if m.left > 0 then
      tip[#tip + 1] = string.format(L.boss_hint_left, m.left)
    end
    local hasTries = m.n > 0
    local color, bar, v = "8c8c8c", nil, nil
    if hasTries then
      color, bar, v = ChanceColor(m.n, m.p)
    end
    list[i] = WithPlace({ cols = cols, attempt = m, icon = ns.MountIcon(m.id), mountID = KnownMount(m.id), stripe = i % 2 == 0, tip = tip, bar = v, barColor = bar, values = {
      mount = "|cffc9a0ff" .. Safe(m.name) .. "|r",
      boss = ShortBoss(m.boss),
      diff = Muted(ShortDiff(m.diff)),
      n = hasTries and tostring(m.n) or "|cff8c8c8c-|r",
      chance = "|cff" .. color .. (hasTries and ns.FormatChance(m.n, m.p) or "-") .. "|r",
      left = (m.nobody or ns.DungeonCycle(m.raw or m) == "repeat") and "|cff8c8c8c-|r"
        or (m.left > 0 and "|cff7fdc7f" or "|cff8c8c8c") .. m.left .. "/" .. chars .. "|r",
      min = m.runAvg and ("~" .. ns.RunMinutes(m.runAvg)) or "|cff8c8c8c-|r",
    } }, m)
  end
  P.AddMovesLine(list, unwanted)
  local behind = not P.Query()   -- нашлось бы без кнопок и галочки: тогда дело в них
  for _, m in ipairs(#sorted == 0 and not behind and rows or {}) do
    behind = behind or P.Found(m.raw)
  end
  return { list = list, cols = cols, attempts = true, count = #sorted,
    empty = behind and string.format(L.attempts_none, L.attempts_filter_all, L.attempts_hide_zero) or P.NotFound() }
end

-- нужны следующим файлам окна
P.JournalView, P.RemainingView, P.AchievementsView, P.GridView, P.AttemptsState, P.AttemptsView = JournalView, RemainingView, AchievementsView, GridView, AttemptsState, AttemptsView

P.PlanColumns, P.PlanPlace = Columns, WithPlace
