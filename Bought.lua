-- Маунты списка, которые не выпали, а приобретены: куплены, подарены, получены иначе (3.3.0, просьба игрока). На «Выпавших» они стоят
-- со своим днём и персонажем, но в удачу, в «Историю» и гильдии как выпавшие не идут.
-- db.bought[номер маунта] = { n - попыток к этому дню, time, char, owner, row, was - прежняя запись db.drops }.
-- db.brought[номер маунта] = когда его предмет появился в сумках без свежего убийства: почта, банк, обмен, покупка.
local _, ns = ...

local DAY = 86400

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

--- Предмет маунта появился в сумках, а убийств у персонажа давно не было (OnBagsChanged).
function ns.BroughtIn(mountID)
  Table("brought")[tostring(mountID)] = time()
end

--- Убивал ли этот персонаж за сутки того, с кого маунт падает (rows - его строки «Попыток»): добычу могли забрать не сразу.
function ns.KilledToday(rows)
  local M, kills, from, me = ns.Match, ns.GetDB().kills, time() - DAY, ns.GetPlayer().key
  local known = M.KnownIds(MountSheetSyncSheet or {})
  for i = #kills, 1, -1 do
    local rec = kills[i]
    if (tonumber(rec.time) or 0) < from then
      return false
    end
    if rec.charKey == me and not rec.again and rec.kind ~= "mount" then
      for _, e in ipairs(rows) do
        if M.Gives(e.raw or e, rec, M.RecordName(rec), known) then
          return true
        end
      end
    end
  end
  return false
end

--- Изучен маунт списка (drop - ns.DropInfo): выпал он или приобретён? Без единой попытки - приобретён; с попытками - если предмет
--- пришёл со стороны (чёрный рынок, почта), а босса за сутки не убивали. Ошиблись - игрок поправит щелчком (ns.SetBought).
function ns.IsBought(mountID, drop)
  local key = tostring(mountID)
  local brought = Table("brought")[key]
  ns.GetDB().brought[key] = nil
  if ns.BoughtOf(mountID) or (tonumber(drop.n) or 0) == 0 then
    return true
  end
  return brought ~= nil and not drop.killed
end

function ns.NoteBought(mountID, drop, stamp, player)
  local bought = Table("bought")
  bought[tostring(mountID)] = bought[tostring(mountID)]
    or { n = tonumber(drop.n) or 0, time = stamp, char = player.name, owner = player.key, row = drop.row }
end

--- Один раз: в «Историю» из старого журнала попали и подарки - маунты без единой попытки (History.lua, H.Init).
function ns.TidyDrops()
  local db = ns.GetDB()
  local rows = not db.boughtTidy and ns.GetDrops()
  if not rows then
    return
  end
  db.boughtTidy = true
  for _, d in ipairs(rows) do
    if d.bought and type(db.drops) == "table" and db.drops[tostring(d.id)] then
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
      drops[key] = b.was or { n = b.n, time = b.time, char = b.char, owner = b.owner, row = b.row }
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
