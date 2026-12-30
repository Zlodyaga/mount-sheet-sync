--[[
Mount Sheet Sync - "Farm the same as..." (3.2.3)
The "Farming" marks of raids and dungeons are taken over from another character, once: nothing stays linked. A new character
has every row on; the card above its "Left" list (UI.Farm.lua) asks whom it should farm like.
Who has not answered yet is c.askFarm in db.chars (Collection.lua sets it at the first login). The card can be undone until /reload.
]]

local _, ns = ...

local Norm = ns.Norm
local rowKeys = setmetatable({}, { __mode = "k" })

local function Key(item)
  local k = rowKeys[item]
  if not k then
    k = table.concat({ tostring(item.kind), Norm(item.boss), Norm(item.diff), Norm(item.mount) }, "|")
    rowKeys[item] = k
  end
  return k
end

-- What the character farms and what not: { [row] = item }, { [row] = item }. Killed and hidden rows are here too; world bosses
-- and rares have no mark of their own, achievements are not a matter of a character.
function ns.FarmRows(c)
  local source, off, hidden = ns.SplitRows(c.ch, c.who.key)
  local on, no = {}, {}
  local function put(into, item)
    if type(item) == "table" and (item.kind == "raid" or item.kind == "dungeon") and item.src ~= "reward" then
      into[Key(item)] = item
    end
  end
  for _, item in ipairs(source) do
    if type(item) == "table" and not ns.IsNotFarmed(hidden, item) and not ns.OtherSide(item, c.who.key) then put(on, item) end
  end
  for _, item in ipairs(off) do put(no, item) end
  return on, no
end

local function Usable(c)
  return c and c.ch and c.who and c.r and c.r.state == "ok"
end

--- Can the marks of this character be changed? Not of a stranger in the list (a character of another account).
function ns.CanFarmLike(c)
  return Usable(c) and c.who.key ~= nil and c.who.key ~= "?" and c.listKey ~= nil
end

--- What changes if the character farms like the source: { { item, farm }, ... }. Only rows both have.
local function Diff(on, off, theirsOn, theirsOff)
  local rows = {}
  for k, item in pairs(on) do
    if theirsOff[k] then rows[#rows + 1] = { item = item, farm = false } end
  end
  for k, item in pairs(off) do
    if theirsOn[k] then rows[#rows + 1] = { item = item, farm = true } end
  end
  table.sort(rows, function(a, b)
    if a.farm ~= b.farm then return b.farm end
    return Key(a.item) < Key(b.item)
  end)
  return rows
end

function ns.FarmDiff(c, source)
  local on, off = ns.FarmRows(c)
  return Diff(on, off, ns.FarmRows(source))
end

function ns.SameFarmDiff(a, b)
  if #a ~= #b then return false end
  for i, row in ipairs(a) do
    if row.farm ~= b[i].farm or Key(row.item) ~= Key(b[i].item) then return false end
  end
  return true
end

--- Who can be the example, the best first: the one whose marks the others share most. forNew: only those that switch something off -
-- the rest is what "Keep all" does.
function ns.FarmSources(c, all, forNew)
  local list, votes = {}, {}
  local faction = (ns.GetDB().chars[c.listKey] or {}).faction
  for _, other in ipairs(all) do
    if other ~= c and Usable(other) then
      local on, off = ns.FarmRows(other)
      if next(on) or next(off) then
        local known = ns.GetDB().chars[other.listKey]
        list[#list + 1] = { c = other, on = on, off = off, near = known and faction and known.faction == faction or false }
        for k in pairs(on) do votes[k] = votes[k] or { 0, 0 } votes[k][1] = votes[k][1] + 1 end
        for k in pairs(off) do votes[k] = votes[k] or { 0, 0 } votes[k][2] = votes[k][2] + 1 end
      end
    end
  end
  local mine = forNew and ns.FarmRows(c) or {}
  for i = #list, 1, -1 do
    local s = list[i]
    local useful = not forNew
    local same, of = 0, 0
    for k in pairs(s.on) do same, of = same + votes[k][1], of + votes[k][1] + votes[k][2] end
    for k in pairs(s.off) do
      same, of = same + votes[k][2], of + votes[k][1] + votes[k][2]
      useful = useful or mine[k] ~= nil
    end
    s.score = of > 0 and same / of or 0
    if not useful then table.remove(list, i) end
  end
  table.sort(list, function(a, b)
    if a.score ~= b.score then return a.score > b.score end
    if a.near ~= b.near then return a.near end
    return a.c.name < b.c.name
  end)
  for i, s in ipairs(list) do list[i] = s.c end
  return list
end

-- The last change of each character, until /reload: { key, like, rows = { [row] = { item, farm } }, asked }
local undo = {}

--- Take the marks over. Returns how many rows have changed.
function ns.FarmLike(c, source)
  if not ns.CanFarmLike(c) or not Usable(source) then return 0 end
  local known = ns.GetDB().chars[c.listKey]
  local rows = ns.FarmDiff(c, source)
  local last = { key = c.who.key, like = source.name, rows = {}, asked = known and known.askFarm, n = 0 }
  for _, row in ipairs(ns.AddPlans(rows, c.who, source.name)) do
    last.rows[Key(row.item)], last.n = row, last.n + 1
  end
  if last.n > 0 then undo[c.listKey] = last end   -- the same already: the way back from the change before stays
  if known then known.askFarm = nil end
  return last.n
end

function ns.FarmChanged(c)
  return undo[c.listKey]
end

-- The player has marked a row (or a whole place) by hand after that: it is no longer ours to undo (ns.AddPlan).
function ns.FarmTouched(key, rec)
  for listKey, last in pairs(undo) do
    if last.key == key then
      for k, row in pairs(last.rows) do
        if ns.IsNotFarmed({ rec }, row.item) then last.rows[k] = nil end
      end
      if next(last.rows) == nil then undo[listKey] = nil end
    end
  end
end

--- Back as it was: only the rows changed then and not touched since, neither here nor in the table.
function ns.FarmUndo(c)
  local last = undo[c.listKey]
  if not last then return 0 end
  local rows = {}
  local on, off = ns.FarmRows(c)
  for k, row in pairs(last.rows) do
    local item = (row.farm and on or off)[k]
    if item then rows[#rows + 1] = { item = item, farm = not row.farm } end
  end
  undo[c.listKey] = nil
  local known = ns.GetDB().chars[c.listKey]
  if known then known.askFarm = last.asked end
  return #ns.AddPlans(rows, c.who)
end

--- "Leave everything on", or the card of the result closed.
function ns.FarmKeep(c)
  local known = ns.GetDB().chars[c.listKey]
  if known then known.askFarm = nil end
end
