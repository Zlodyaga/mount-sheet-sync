--[[
Mount Sheet Sync - rares of the warfront zones: Arathi Highlands and Darkshore.

They can be found on any day, but give a character their loot once per warfront cycle, not once a day (Blizzard's support and players on its
forums, 2019-2024). The game does not tell when the next cycle begins. What it does have is a hidden quest for every such rare, done while this character has
already taken the loot of this cycle: the numbers are from HandyNotes (Battle for Azeroth), read through C_QuestLog.IsQuestFlaggedCompleted.
The character played now is asked every time; what was seen on the others is kept in db.chars[...].front and trusted until there is a sign of a
new cycle: the same loot has become free for somebody of the same side, that side has taken the zone back, or two weeks have passed.
]]
local _, ns = ...

-- The collector of the Horde's contributions: while it gathers (1) or may attack (2), the Alliance holds the zone.
local ZONES = { [14] = 11, [62] = 118 }
-- mount = { zone, hidden quests (any of them), the side that has to hold the zone for the rare to be there }. "own" - the character's side; a side
-- by name - the rare is also there for nobody but that side's characters; the fourth value - only the creature of that side needs it.
local RARES = {
  [1180] = { 14, { 53083, 53504 } },            -- Beastrider Kama
  [1185] = { 14, { 53091, 53517 } },            -- Nimar the Slayer
  [1182] = { 14, { 53014, 53518 } },            -- Overseer Krix
  [1183] = { 14, { 53022, 53526 } },            -- Skullripper
  [1173] = { 14, { 53088 }, "Horde" },          -- Knight-Captain Aldrin
  [1174] = { 14, { 53085 }, "Alliance" },       -- Doomrider Helgrim
  [1200] = { 62, { 54695, 54696 } },            -- Alash'anir
  [1203] = { 62, { 54431, 54277 } },            -- Athil Dewfire / Commander Moxo
  [1199] = { 62, { 54890, 54883 }, "own" },     -- Blackpaw / Agathe Wyrmwood
  [1205] = { 62, { 54892, 54886 }, nil, "Alliance" },   -- Shadowclaw at any time / Croz Bloodrage only while the Alliance holds it
}
ns.FRONT_RARES = RARES
ns.FRONT_KEEP = 14 * 86400
local JUST = 600   -- a kill whose quest was noticed before the corpse was opened is still an attempt
local noticed = {}   -- [mount] = when the quest was seen to become done in this session, no loot yet
local asked = {}     -- [character] = true: the game has answered in this session, what is new now is new
local looted = {}    -- [mount] = when its corpse was opened: the quest done right after is this loot, not a kill still to be counted

local function Read(f, ...)
  if not f then return nil end
  local ok, value = pcall(f, ...)
  if not ok or issecretvalue and issecretvalue(value) then return nil end
  return value
end

--- The side that holds the zone now, nil while the game does not say.
function ns.FrontSide(map)
  local api = C_ContributionCollector
  local state = ZONES[map] and tonumber(Read(api and api.GetState, ZONES[map]))
  if not state or state < 1 then return nil end
  return state <= 2 and "Alliance" or "Horde"
end

local function Character(key)
  local db = ns.GetDB()
  for name, c in pairs(db and type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" and (name == key or c.guid == key) then return c end
  end
end

local function Zone(map)
  local db = ns.GetDB()
  db.fronts = type(db.fronts) == "table" and db.fronts or {}
  local z = type(db.fronts[map]) == "table" and db.fronts[map] or {}
  db.fronts[map], z.free = z, type(z.free) == "table" and z.free or {}
  return z
end

-- Everything this side had taken by then can be taken again.
local function Renew(map, side, stamp)
  local free = Zone(map).free
  if side and stamp and stamp > (tonumber(free[side]) or 0) then
    free[side] = stamp
    return true
  end
end

--- What the character played now has taken in this cycle, and who holds the zones. Called at login, on entering a zone, on seeing a rare
--- and after its loot; the lists are counted anew only when something has changed.
function ns.ScanFronts()
  local quest = C_QuestLog and C_QuestLog.IsQuestFlaggedCompleted
  local c = quest and Character(ns.GetPlayer().key)
  if not c then return false end
  local now, first = time(), type(c.front) ~= "table"
  local changed, seen, silent = first, first and {} or c.front, false
  c.front = seen
  for map in pairs(ZONES) do
    local side, z = ns.FrontSide(map), Zone(map)
    if side then
      if z.side and z.side ~= side then changed = Renew(map, side, tonumber(z.at)) or changed end
      z.side, z.at = side, now
    end
  end
  for mount, rare in pairs(RARES) do
    local taken, told = false, true
    for _, id in ipairs(rare[2]) do
      local done = Read(quest, id)
      taken, told = taken or done == true, told and done ~= nil
    end
    if taken or told then   -- the game does not say: what was known stays
      if taken ~= (seen[mount] ~= nil) then
        if not taken then Renew(rare[1], c.faction, tonumber(seen[mount]))
        elseif asked[c] and asked[c][mount] and now - (looted[mount] or 0) >= JUST then noticed[mount] = now end
        changed = true
      end
      seen[mount] = taken and now or nil
      asked[c] = asked[c] or {}
      local kills = ns.GetDB().kills
      local last = kills and kills[#kills]
      local told = type(c.frontTold) == "table" and c.frontTold or {}
      -- the journal no longer decides about it (FrontTaken)
      changed = changed or last ~= nil and (tonumber(last.time) or 0) > (tonumber(told[mount]) or tonumber(c.frontAt) or 0)
      c.frontTold, told[mount] = told, now
      asked[c][mount] = true   -- by the rare: one the game is silent about must not hold back the others
    end
  end
  if changed then ns.rev = (ns.rev or 0) + 1 end
  return changed
end

-- A loot at that time belongs to the cycle that is on now: nothing has said since that this side can loot the rare again.
local function Current(rare, c, at)
  local free = c and c.faction and tonumber(Zone(rare[1]).free[c.faction]) or 0
  return at > free and time() < at + ns.FRONT_KEEP
end

--- The same for a kill of the journal, for the marks made by hand.
function ns.FrontSame(mount, key, at)
  local rare = RARES[tonumber(mount) or 0]
  return rare and at and Current(rare, Character(key), at) or false
end

--- Has this character already taken the rare's loot of the cycle? nil - not a warfront rare. killed: when the journal saw the last kill, all there
--- is to go by if the game has not been asked since (a character not played with this version yet, a logout right after the loot).
function ns.FrontTaken(mount, key, killed)
  local rare = RARES[tonumber(mount) or 0]
  if not rare then return nil end
  local c = Character(key)
  local at = tonumber(c and type(c.front) == "table" and c.front[tonumber(mount)] or nil)
  if at and key == ns.GetPlayer().key then return true end
  -- frontTold: when the game last spoke of this very rare; frontAt - of all of them, before 3.3.0
  local told = c and (type(c.frontTold) == "table" and tonumber(c.frontTold[tonumber(mount)]) or tonumber(c.frontAt)) or 0
  if killed and killed > told and killed > (at or 0) then at = killed end
  return at and Current(rare, c, at) or false
end

--- Seconds until this character can loot the rare again after the kill at t (nil - no kill known): 0 - now, math.huge - in the next cycle.
--- On the day of the kill a warfront rare waits for the daily reset like the others, even if the game has said nothing yet - unless it has shown
--- since then that a new cycle is on.
function ns.RareFreeIn(item, key, t, now, weekEnd)
  if ns.FrontTaken(item.id, key, t) then return math.huge end
  local rare, c = RARES[tonumber(item.id) or 0], nil
  if rare and t then c = Character(key) end
  if c and c.faction and t <= (tonumber(Zone(rare[1]).free[c.faction]) or 0) then return 0 end
  return t and ns.Match.RareWait(t, item.every, now, weekEnd) or 0
end

--- The corpse of a warfront rare is opened: true - its loot of the cycle had been taken before, there was nothing to win this time. Asks the
--- game again a little later: the quest is done only after the loot.
function ns.FrontLoot(mount)
  mount = tonumber(mount) or 0
  if not RARES[mount] then return false end
  for _, seconds in ipairs({ 2, 10 }) do C_Timer.After(seconds, function() pcall(ns.ScanFronts) end) end
  local just = noticed[mount]
  noticed[mount], looted[mount] = nil, time()
  return ns.FrontTaken(mount, ns.GetPlayer().key) == true and not (just and time() - just < JUST)
end

--- A living rare is on the screen: what is taken has to be known before the fight.
function ns.FrontMet(unit)
  local map = C_Map and tonumber(Read(C_Map.GetBestMapForUnit, "player"))
  if map and ZONES[map] and UnitIsDead and Read(UnitIsDead, unit) == false then ns.ScanFronts() end
end

--- Can the kill still be marked by hand: the loot is taken, but the journal knows of no kill in this cycle (the addon was off).
function ns.FrontUnmarked(entry)
  return entry.front and not ns.FrontSame(entry.item.id, ns.GetPlayer().key, tonumber(entry.by and entry.by.time)) or false
end

--- Who holds the zone, for the tooltips, and is the rare there for the character played now. nil - not a warfront rare or the game is silent.
function ns.FrontNote(mount)
  local rare = RARES[tonumber(mount) or 0]
  local side = rare and ns.FrontSide(rare[1])
  if not side then return nil end
  local L, c = ns.L, Character(ns.GetPlayer().key)
  local mine, need = c and c.faction, rare[3] or rare[4]
  if rare[3] == "own" or rare[4] and rare[4] ~= mine then need = rare[3] and mine end
  local text = string.format(L.front_side, L["front_" .. side])
  if need and need ~= side then
    return text .. " " .. string.format(L.front_away, L["front_" .. need]), false
  end
  return text, true
end

local frame = CreateFrame("Frame")
frame:RegisterEvent("PLAYER_LOGIN")
frame:RegisterEvent("ZONE_CHANGED_NEW_AREA")
frame:SetScript("OnEvent", function(_, event)
  C_Timer.After(event == "PLAYER_LOGIN" and 5 or 1, function() pcall(ns.ScanFronts) end)
end)
