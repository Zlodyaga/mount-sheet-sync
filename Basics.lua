--[[
Mount Sheet Sync - what every farmer knows and a newcomer does not (3.3.0, "a newcomer's first evening")

- ns.NeedsGroup(item): raids one still does not do alone; a section of their own on "Remaining";
- ns.IsSure(item), ns.DropRule(item): the mount that always drops, and what the drop depends on besides the kill;
- ns.DiffText(diff), ns.DiffNow(id): the difficulty in the language of the addon (the catalog writes it in English);
- ns.HowOften(item), ns.NextTry(item): how often a character can try and when again;
- ns.FirstTarget(): where to begin, for the window of the first start (UI.Tour.lua).
What is said at the entrance is in Runs.lua (ns.EnterNoteText, ns.EnterRules, ns.WrongDiffText).
]]
local _, ns = ...
local L = ns.L

---------------------------------------------------------------------------
-- Alone or with a group
---------------------------------------------------------------------------
-- Raids of the two latest expansions, by the map of the raid. To be looked through with every new expansion: the test
-- test_addon_basics.py wants every raid of the catalog either here or with an estimate for one player (GUESS in Runs.lua).
local GROUP_RAIDS = {
  [2657] = true, [2769] = true, [2810] = true,   -- Nerub-ar Palace, Liberation of Undermine, Manaforge Omega
  [2913] = true, [3004] = true, [3051] = true,   -- March on Quel'Danas, The Venomous Abyss, The Worldcore
}

local groupBosses   -- the same by the boss in the Adventure Guide: a row of the player's own table may have no map
function ns.NeedsGroup(item)
  if item.kind ~= "raid" then
    return false
  end
  local map = tonumber(item.im)
  if map then
    return GROUP_RAIDS[map] == true
  end
  if not groupBosses then
    groupBosses = {}
    for _, m in ipairs(ns.CATALOG and ns.CATALOG.items or {}) do
      if m.je and GROUP_RAIDS[m.im or 0] then
        groupBosses[m.je] = true
      end
    end
  end
  return groupBosses[tonumber(item.je) or 0] == true
end

---------------------------------------------------------------------------
-- What the drop depends on besides the kill
---------------------------------------------------------------------------
-- By the mount: { the text, sure = always drops then, instead = says what the farming tip says, size = drops only in a raid of that size }.
local RULES = {
  [304] = { "cond_keepers" },                                 -- Mimiron's Head, Yogg-Saron
  [250] = { "cond_drakes", sure = true, instead = true, size = 25 },   -- Twilight Drake, Sartharion 25
  [253] = { "cond_drakes", sure = true, instead = true, size = 10 },   -- Black Drake, Sartharion 10
  [883] = { "cond_timed" },                                   -- Smoldering Ember Wyrm, Nightbane
  [248] = { "cond_culling", sure = true, instead = true },    -- Bronze Drake, the Culling of Stratholme
  [419] = { "cond_amani" },                                   -- Amani Battle Bear, Zul'Aman
  [1227] = { "cond_hard", sure = true, instead = true },      -- Aerial Unit R-21/X, King Mechagon
}
local OCULUS = { "cond_oculus" }   -- the Blue Drake of the Oculus; the same mount drops from Malygos without any condition

local function RuleOf(item)
  local id = tonumber(item.id)
  if id == 247 then
    return item.kind == "dungeon" and OCULUS or nil
  end
  return RULES[id or 0]
end

function ns.IsSure(item)
  local rule = RuleOf(item)
  return rule ~= nil and rule.sure == true
end

--- 10 or 25 where each size of the raid has a mount and a save of its own (Sartharion): two visits. Not from the text of the difficulty:
--- in the player's own table it may be anything.
function ns.RaidSize(item)
  local rule = RuleOf(item)
  return rule and rule.size or nil
end

--- The condition in words; the second value - it says what the tip of the catalog says, the tip is not needed beside it.
function ns.DropRule(item)
  local rule = RuleOf(item)
  if not rule then
    return nil
  end
  local text = L[rule[1]]
  if text:find("%s", 1, true) then
    text = string.format(text, tostring(ns.Shown(item, "boss") or "?"))
  end
  return text, rule.instead
end

---------------------------------------------------------------------------
-- The words of the difficulties
---------------------------------------------------------------------------
-- The catalog's text: "/" between what will do, a space before the size of the raid. A condition in it is ns.DropRule's.
local WORDS = {
  ["Normal"] = "n", ["Heroic"] = "h", ["Mythic"] = "m", ["Normal/Heroic"] = "n/h", ["Normal/Heroic/Mythic"] = "n/h/m", ["Heroic/Mythic"] = "h/m",
  ["Mythic / Mythic+"] = "m/k", ["Mythic / Challenge cache"] = "m/k", ["Mythic, hard mode"] = "m", ["Обычный рейд"] = "n", ["Heroic 10"] = "h 10",
  ["Heroic 25"] = "h 25", ["10 игроков"] = "10", ["Normal 10, 3 drakes up"] = "10", ["Normal 25, 3 drakes up"] = "25",
  ["25-player loot table / no Keepers"] = "25", ["Heroic timed run"] = "h", ["Heroic random dungeon only"] = "h", ["Timewalking"] = "tw",
}
-- DifficultyID of the game; the others (Raid Finder, Timewalking, keystones, story mode) cannot be changed at the portrait.
local NOW = { [1] = "n", [2] = "h", [23] = "m", [3] = "n 10", [4] = "n 25", [5] = "h 10", [6] = "h 25", [14] = "n", [15] = "h", [16] = "m" }

local function Say(spec)
  local out = {}
  for part in spec:gmatch("[^/]+") do
    local word, size = part:match("^(%a*) ?(%d*)$")
    local text = word ~= "" and L["dw_" .. word] or nil
    if size ~= "" then
      size = string.format(L.dw_size, size)
      text = text and text .. ", " .. size or size
    end
    out[#out + 1] = text
  end
  return table.concat(out, " / ")
end

--- "Heroic 25" > "heroic, 25 players" in the language of the addon; a text the catalog does not have (the player's own) stays as it is.
function ns.DiffText(diff)
  diff = tostring(diff or "")
  if diff == "10/25" then
    return L.dw_sizes
  end
  local layer = diff:match("^Layers (%d+%+?)$")
  return WORDS[diff] and Say(WORDS[diff]) or layer and string.format(L.dw_layer, layer) or diff
end

--- The difficulty a row needs, in words: a size, the text of the row or, where there is none, its numbers of the game; nil - not known.
function ns.DiffOf(item)
  local size = ns.RaidSize(item)
  if size then
    return string.format(L.dw_size, size)
  end
  local text = ns.DiffText(item.diff)
  if text ~= "" then
    return text
  end
  local has, out = {}, {}
  for _, id in ipairs(type(item.d) == "table" and item.d or {}) do
    has[(NOW[tonumber(id) or 0] or ""):sub(1, 1)] = true
  end
  for _, word in ipairs({ "n", "h", "m" }) do
    if has[word] then
      out[#out + 1] = L["dw_" .. word]
    end
  end
  return #out > 0 and table.concat(out, " / ") or nil
end

--- The difficulty the player is in; nil - one that is not chosen at the portrait.
function ns.DiffNow(id)
  local spec = NOW[tonumber(id) or 0]
  return spec and Say(spec) or nil
end

---------------------------------------------------------------------------
-- How often
---------------------------------------------------------------------------
-- "week", "day" or nil: as often as you like, or it depends (keystones, Timewalking, rares without a known pause).
local function Cycle(item)
  if item.src == "reward" then
    return nil
  elseif item.kind == "raid" or item.kind == "world" then
    return "week"
  elseif item.kind == "rare" then
    return item.every == "daily" and "day" or item.every == "weekly" and "week" or nil
  end
  local diff = tostring(item.diff or "")
  if ns.DungeonCycle(item) == "daily" then
    return "day"
  end
  return diff:find("^Mythic") and not diff:find("+", 1, true) and not diff:find("Challenge", 1, true) and "week" or nil
end

function ns.HowOften(item)
  local cycle = Cycle(item)
  return cycle and (item.sep and L.freq_sep or L["freq_" .. cycle]) or nil
end

--- Seconds until this character can try the row again; nil - not known or at once.
function ns.NextTry(item)
  local cycle = Cycle(item)
  if cycle == "week" then
    local reset = ns.WeekEnd()
    return reset and math.max(0, reset - time()) or nil
  end
  return cycle == "day" and ns.UntilDaily() or nil
end

--- The same right after a kill, for a row of the counter; nil also where each difficulty has a save of its own (row.sep is only in the lists of
--- the characters): another one is open at once.
function ns.NextTryAfter(row)
  local key, r = ns.AttemptKey(row), ns.GetRemaining()
  for _, list in ipairs({ r.items or {}, r.skipped or {}, r.marked or {}, r.off or {} }) do   -- also what is hidden or not farmed
    for _, e in ipairs(list) do
      local item = e.item or e
      if item.sep and ns.AttemptKey(item) == key then
        return nil
      end
    end
  end
  return ns.NextTry(row)
end

--- "Chance: 1% per try. Once a week per character." for the tooltip of a row; nil - the chance is not known. p - from ns.ItemAttempts.
function ns.OddsText(item, p)
  if ns.IsSure(item) then
    return L.tip_sure
  end
  local chance = ns.FormatDropChance(p)
  if not chance then
    return nil
  end
  local often = ns.HowOften(item)
  return string.format(L.tip_try, chance) .. (often and " " .. often or "")
end

---------------------------------------------------------------------------
-- Where to begin
---------------------------------------------------------------------------
-- Short old raids any difficulty of which will do, by the boss in the Adventure Guide. Sartharion first: his mount always drops.
local FIRST = { 1616, 1651, 1617, 1553, 155, 194, 819, 1987 }   -- Onyxia, Malygos, Attumen, Al'Akir, Alysrazor, Horridon, the Hounds of Sargeras
local NEAR_TOP = 10   -- levels below the highest one: old raids are still easy

local function Number(v)
  if issecretvalue and issecretvalue(v) then
    return nil
  end
  return tonumber(v)
end

--- The level of a character too low to go to old raids alone; nil - fine.
function ns.TooLow()
  local level = UnitLevel and Number(UnitLevel("player"))
  local top = GetMaxLevelForPlayerExpansion and Number(GetMaxLevelForPlayerExpansion())
  return level and top and level > 0 and level < top - NEAR_TOP and level or nil
end

--- The rows of the first boss of the list this character can still do this week and whose mount is missing: one or two (Sartharion, Malygos).
function ns.FirstTarget()
  local r = ns.GetRemaining()
  if r.state ~= "ok" then
    return nil
  end
  local open = {}
  for _, e in ipairs(r.items) do
    local je = tonumber(e.item.je)
    if je and not e.done and e.item.kind == "raid" and e.item.src ~= "reward" then
      open[je] = open[je] or {}
      table.insert(open[je], e.item)
    end
  end
  for _, je in ipairs(FIRST) do
    local rows = open[je]
    local gate = rows and ns.AccessCheck(ns.ItemInstance(rows[1]))
    if rows and not (gate and gate.open == false) then
      return rows
    end
  end
end
