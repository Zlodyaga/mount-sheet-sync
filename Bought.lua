-- Маунты списка, которые не выпали, а приобретены: куплены, подарены, получены иначе (3.3.0, просьба игрока). На «Выпавших» они стоят
-- со своим днём и персонажем, но в удачу, в «Историю» и гильдии как выпавшие не идут.
-- db.bought[номер маунта] = { n - попыток к этому дню, time, char, owner, row, was - прежняя запись db.drops }.
-- db.brought[номер маунта] = когда его предмет появился в сумках, хотя босса за сутки не убивали: почта, банк, обмен, покупка.
local _, ns = ...

local function Table(key)
  local db = ns.GetDB()
  db[key] = type(db[key]) == "table" and db[key] or {}
  return db[key]
end

function ns.BoughtOf(mountID)
  local db = ns.GetDB()
  local b = type(db.bought) == "table" and db.bought[tostring(mountID)]
  return type(b) == "table" and b or nil
end

-- Вопросы, на которые пока нечем ответить: босса, убитого без имени, находит только скан сохранений (секунд через шесть). { ask, till, item }:
-- ask(last) возвращает true, когда решено; last - ждать больше нечего. Спрашиваем после каждого скана, в till и при выходе из игры.
-- item - номер маунта: вопрос о предмете в сумке, а не об изученном маунте.
local open = {}

function ns.ItemAsked(mountID)
  for _, q in ipairs(open) do
    if q.item == mountID then
      return true
    end
  end
  return false
end

--- leaving - выход из игры или /reload: скан после убийства уже был (till - на полминуты позже него), другого не будет.
function ns.AskAgain(leaving)
  local now, asked, settled = GetTime(), open, false
  open = {}
  for _, q in ipairs(asked) do
    local done = true
    ns.SafeCall(function() done = q.ask(now >= q.till - (leaving and 22 or 0)) end)
    if done then
      settled = true
    else
      open[#open + 1] = q
    end
  end
  if settled then
    ns.Changed()
  end
end

function ns.AskLater(till, ask, item)
  local q = { ask = ask, till = till, item = item }
  open[#open + 1] = q
  C_Timer.After(till - GetTime(), function()
    q.till = 0
    ns.AskAgain()
  end)
end

--- Предмет маунта появился в сумках, а босса, с которого он падает, этот персонаж за сутки не убивал (MountSheetSync.lua, OnMountItem).
function ns.BroughtIn(mountID)
  Table("brought")[tostring(mountID)] = time()
end

--- Изучен маунт списка (drop - ns.DropInfo): выпал он или приобретён? Без единой попытки и без убитого сегодня босса - приобретён; с
--- попытками - если предмет пришёл со стороны. Решает день, когда предмет попал в сумки: убит босс после этого или нет, уже не важно.
--- Ошиблись - игрок поправит щелчком (ns.SetBought).
function ns.IsBought(mountID, drop)
  local key = tostring(mountID)
  local brought = Table("brought")[key]
  ns.GetDB().brought[key] = nil
  if ns.COVENANT_MOUNTS[mountID] then   -- ни купить, ни подарить: из яйца или за задание они приходят через дни после рара (Shadowlands.lua)
    return ns.BoughtOf(mountID) ~= nil
  end
  return brought ~= nil or ns.BoughtOf(mountID) ~= nil or (tonumber(drop.n) or 0) == 0 and not drop.killed
end

function ns.NoteBought(mountID, drop, stamp, player)
  local bought = Table("bought")
  bought[tostring(mountID)] = bought[tostring(mountID)]
    or { n = tonumber(drop.n) or 0, time = stamp, char = player.name, owner = player.key, row = drop.row }
end

--- Один раз, приобретённое до 3.3.0: в «Историю» из старого журнала попали и маунты без единой попытки (History.lua, H.Init), а те, что туда
--- не попали, известны только по записи журнала - с нею пропали бы их день и персонаж.
function ns.TidyDrops()
  local db = ns.GetDB()
  local rows = db.boughtTidy ~= 2 and #open == 0 and ns.GetDrops()   -- 1 (true) - альфа 3.3.0 перенесла не всё
  if not rows then
    return
  end
  db.boughtTidy = 2
  for _, d in ipairs(rows) do
    if d.bought and d.time > 0 and not ns.BoughtOf(d.id) then
      ns.SetBought(d, true)
    end
  end
end

--- «Не выпал, а приобретён» и обратно (правый щелчок на «Выпавших»). d - строка ns.GetDrops.
function ns.SetBought(d, on)
  local db, key = ns.GetDB(), tostring(d.id)
  local drops, bought = Table("drops"), Table("bought")
  if on then
    local was = type(drops[key]) == "table" and drops[key] or nil
    ns.History.Undrop(db, d.id)
    drops[key] = nil
    bought[key] = { n = was and was.n or d.n, time = d.time, char = d.char, owner = was and was.owner, row = was and was.row or d.row, was = was }
  else
    local b = ns.BoughtOf(d.id) or { n = d.n, time = d.time, char = d.char, row = d.row }
    bought[key] = nil
    if (tonumber(b.time) or 0) > 0 then   -- собранный до аддона возвращается к «собранным раньше» сам
      ns.History.Drop(db, d.id, b.time, b.owner, b.char)
      drops[key] = b.was or { time = b.time, char = b.char, owner = b.owner, row = b.row }
      drops[key].n = drops[key].n or b.n   -- без числа (запись из старого журнала) его снова сочли бы приобретённым
    end
  end
  for _, rec in ipairs(db.kills) do   -- программа пишет лист «Выпавшие маунты» по этой записи, если ещё не прочла её
    if rec.kind == "mount" and tostring(rec.mountID) == key then
      rec.bought = on or nil
    end
  end
  ns.rev = (ns.rev or 0) + 1
  if ns.Guild and ns.Guild.Current() and ns.Guild.Current()[4] then ns.Guild.Changed() end
  ns.Changed()
end
