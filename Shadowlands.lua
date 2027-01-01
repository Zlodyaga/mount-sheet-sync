--[[
Mount Sheet Sync - what is special about some rares of the Shadowlands.

Four mounts of Korthia drop only to characters of one covenant (the game's own Mount table says so). The covenant of a character is kept in
db.chars[...].covenant (Collection.lua). A mount of another covenant is left out of its lists, like one of the other faction (ns.OtherSide), and its
loot is no attempt. While the covenant is not known the row stays, with the condition beside it (Basics.lua).

Two rares have no corpse to open: the Escaped Wilderling is ridden, not killed, and Rhuv's corpse opens only when there is something in it. The game
notes the loot of the day in a hidden quest for both (the numbers are from HandyNotes: Shadowlands). While the character is in that zone, the quest is
asked every few seconds: it has just become done - that was an attempt.
]]
local _, ns = ...
local Read = ns.Read

-- Mount > the covenant, by the numbers of C_Covenants: Kyrian, Venthyr, Night Fae, Necrolord.
ns.COVENANT_MOUNTS = { [1493] = 1, [803] = 2, [1487] = 3, [1449] = 4 }

-- Map > the creature and its hidden quest.
local WATCH = { [1961] = { npc = 180014, quest = 64320 }, [1970] = { npc = 182120, quest = 65706 } }
local EVERY = 5   -- seconds between two looks

--- The covenant of the character played now, 1-4; nil - none, or the game does not say.
function ns.Covenant()
  local id = tonumber(Read(C_Covenants and C_Covenants.GetActiveCovenantID))
  return id and id >= 1 and id <= 4 and id or nil
end

--- The mount cannot drop to this character: it is in another covenant. Not known which - false.
function ns.OtherCovenant(mount, key)
  local need = ns.COVENANT_MOUNTS[tonumber(mount) or 0]
  local c = need and key and ns.CharInfo(key)
  return c and c.covenant ~= nil and c.covenant ~= need or false
end

--- The character is known to be in the covenant of this mount: nothing to warn it about.
function ns.OwnCovenant(mount, key)
  local need = ns.COVENANT_MOUNTS[tonumber(mount) or 0]
  local c = need and key and ns.CharInfo(key)
  return c and c.covenant == need or false
end

local function Done(w)   -- true or false; nil - the game is silent
  return Read(C_QuestLog and C_QuestLog.IsQuestFlaggedCompleted, w.quest)
end

local watched, before, waiting
local After

local function Look()
  waiting = false
  local id = ns.Covenant()
  local c = id and ns.CharInfo(ns.GetPlayer().key)
  if c and c.covenant ~= id then
    ns.RememberCharacter()
  end
  local w = WATCH[tonumber(Read(C_Map and C_Map.GetBestMapForUnit, "player")) or 0]
  if w ~= watched then
    watched, before = w, nil   -- the first look in the zone only learns how things stand
  end
  if w then
    local done = Done(w)
    if done ~= nil then
      if done and before == false then
        ns.RareTaken(w.npc)
      end
      before = done
    end
    After(EVERY)
  end
end

After = function(seconds)
  if not waiting then
    waiting = true
    C_Timer.After(seconds, function()
      if not pcall(Look) then
        waiting = false
      end
    end)
  end
end

local frame = CreateFrame("Frame")
ns.Listen(frame, "PLAYER_ENTERING_WORLD", "ZONE_CHANGED_NEW_AREA", "COVENANT_CHOSEN")
frame:SetScript("OnEvent", function()
  After(EVERY)
end)

--- For /mss check: the covenant and the two hidden quests.
function ns.ShadowlandsInfo()
  local id, parts = ns.Covenant(), {}
  parts[1] = "covenant " .. (id and ns.L["covenant_" .. id] or "none")
  for _, map in ipairs({ 1961, 1970 }) do
    local done = Done(WATCH[map])
    parts[#parts + 1] = string.format("quest %d %s", WATCH[map].quest, done and "done today" or done == false and "not done today" or "no answer")
  end
  return table.concat(parts, "; ") .. (watched and "; watching" or "")
end
