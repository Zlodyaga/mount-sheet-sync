"""3.3.0, the review of the "Group" tab: a refusal that comes late, lists that begin from their top, tooltips of the rows,
places of the achievements, the order of drops and of my cards, two messages to the guild and what the player has just done.

    python3 test_addon_group_review.py
"""
from addon_env import start

env = start()
L, g, check = env.L, env.g, env.check

L.execute(r"""
ns, UI, S = MSS_NS, MSS_NS.UI, MSS_NS.UI.state
T = UI.private.L
db = ns.GetDB()
queue = {}
C_Timer.After = function(sec, fn) queue[#queue + 1] = { MOCK.gt + sec, fn } end
function Later(sec)
  Advance(sec)
  for _ = 1, 5 do
    local due = queue
    queue = {}
    for _, t in ipairs(due) do if t[1] <= MOCK.gt then t[2]() else queue[#queue + 1] = t end end
  end
end
function Seen(r) while r do if r._shown == false then return false end r = r._parent end return true end
function Button(label)
  for _, b in ipairs(ALL_REGIONS) do if b._type == "Button" and Seen(b) and b:GetText() == label then return b end end
end
function Click(label) local b = Button(label) or error("no button " .. label) b:GetScript("OnClick")(b) end
-- rows of a list by the text drawn in them
function Row(text)
  for _, b in ipairs(ALL_REGIONS) do
    if b._type == "FontString" and Seen(b) and b:GetText() == text and b._parent:GetScript("OnClick") then return b._parent end
  end
end
function Box(key) return S.group._groupWidgets[key][1].box end
function Tip(row)
  GameTooltip.lines = {}
  row:GetScript("OnEnter")(row)
  return table.concat(GameTooltip.lines, "\n")
end
searches, opened = 0, 0
C_LFGList = {
  GetAvailableCategories = function() return { 3, 2 } end,
  GetAvailableActivities = function(cat) return cat == 3 and { 1 } or { 2 } end,
  GetActivityInfoTable = function(i) return { mapID = 500 + i, difficultyID = 14, maxNumPlayers = 25, fullName = "Section " .. i } end,
  Search = function() searches = searches + 1 end,
  GetFilteredSearchResults = function() return 2, { 71, 72 } end,
  GetSearchResultInfo = function(i) return { name = "Title " .. i, censored = i == 72, leaderName = "Lead", activityIDs = { 1 }, numMembers = 5, age = 60, isDelisted = false } end,
  GetApplicationInfo = function(i) return i, "none" end,
}
CENSORED_LFG_GROUP_NAME = "Hidden by the game"
LFGListPVEStub = {}
PVEFrame = CreateFrame("Frame") PVEFrame:Hide()
PVEFrame_ShowFrame = function() opened = opened + 1 PVEFrame:Show() end
items = {}
for i = 1, 14 do items[i] = { item = { kind = "world", id = 99000 + i, boss = "Boss " .. i, mount = "Mount " .. i, place = "Land", im = i == 2 and 502 or 501, d = { 14 } } } end
me = { current = true, name = "Me", who = { key = "X", name = "Me" }, r = { items = items } }
ns.GetAchievementRows = function() return {} end
UI.Toggle() if S.welcome then S.welcome:Hide() end
UI.SelectTab(7)
ns.GetAllRemaining = function() return { me } end
ns.GetRemaining = function() return me.r end
UI.Refresh()
""")

# ---- the refusal of a search that nobody has asked for by a button comes after the call
r = L.execute(r"""
UI.GroupProbe.show(false, true, false) UI.Refresh()
Row("Boss 1"):GetScript("OnClick")(Row("Boss 1"))
local before = searches
Fire("ADDON_ACTION_BLOCKED", "MountSheetSync", "Search()")
UI.Refresh()
local quiet = opened
Click(T.gr_refresh)
return before, quiet, searches
""")
check("a late refusal of the search by a card does not open the game's window", r[0] == 1 and r[1] == 0, r)
check("...and does not hold up the search by the button", r[2] == 2, r)

# ---- the answer: a title under moderation, the tooltip of a group
r = L.execute(r"""
Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED")
UI.Refresh()
local hidden, shown
for _, b in ipairs(ALL_REGIONS) do
  if b._type == "FontString" and Seen(b) then
    if b:GetText() == "Title 72" then hidden = "seen" elseif b:GetText() == CENSORED_LFG_GROUP_NAME then hidden = "word" shown = b._parent
    elseif b:GetText() == "Title 71" then first = b._parent end
  end
end
local own = Tip(first)
LFGListUtil_SetSearchEntryTooltip = function(tip, id) tip:SetText("Game's tooltip " .. id) end
local game = Tip(first)
LFGListUtil_SetSearchEntryTooltip = function(tip, id) error("closed to addons") end
local broken = Tip(first)
return hidden, own, game, broken
""")
check("a title hidden by the game is hidden here too", r[0] == "word", r[0])
check("a group's tooltip is the game's own, or the whole title when the game refuses",
      "Title 71" in r[1] and "Section 1" in r[1] and r[2] == "Game's tooltip 71" and "Title 71" in r[3], list(r))

# ---- a number of a card's own search does not live on behind the common one
r = L.execute(r"""
local function count()
  for _, b in ipairs(ALL_REGIONS) do
    if b._type == "FontString" and Seen(b) and b._parent == Row("Boss 2") and tonumber(b:GetText()) then return tonumber(b:GetText()) end
  end
  return -1
end
local info = C_LFGList.GetSearchResultInfo
C_LFGList.GetSearchResultInfo = function(i) local v = info(i) v.activityIDs = { 2 } return v end
db.groupBlocked = nil
Later(61) Row("Boss 2"):GetScript("OnClick")(Row("Boss 2"))
Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED") UI.Refresh()
local own = count()
C_LFGList.GetSearchResultInfo = info
UI.GroupProbe.show(false, true, false) UI.Refresh()
Later(61) Click(T.gr_refresh) Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED") UI.Refresh()
local fresh = count()
Later(400) UI.Refresh()
return own, fresh, count()
""")
check("the number of groups from a card's own search is gone in five minutes", list(r) == [2, 2, -1], list(r))

# ---- cards: tooltip, highlight, the list begins from its top
r = L.execute(r"""
local tip = Tip(Row("Boss 3"))
local lit = Row("Boss 3")._glow:IsShown()
local head
for _, b in ipairs(ALL_REGIONS) do if b._type == "FontString" and Seen(b) and b:GetText() == T.kind_world then head = b._parent end end
return tip, lit, head._glow:IsShown()
""")
check("a card says where the mount is", "Boss 3" in r[0] and "Mount 3" in r[0] and "Land" in r[0], r[0])
check("rows that can be clicked light up, headings do not", r[1] and not r[2], r)

L.execute(r"""
GetNormalizedRealmName = function() return "R" end
GetGuildInfo = function() return "Test" end
IsInGuild = function() return true end
C_ChatInfo = { RegisterAddonMessagePrefix = function() end, SendAddonMessage = function(_, m) sent = sent or {} sent[#sent + 1] = { m, MOCK.gt } return 0 end }
GetNumGuildMembers = function() return 3 end
GetGuildRosterInfo = function(i) return ({ "Ann-R", "Bob-R", "Cid-R" })[i], nil, nil, nil, nil, nil, nil, nil, true, nil, "MAGE" end
G = ns.Guild
real = {}
for _, m in ipairs(ns.CATALOG.items) do if m.id and #real < 40 and (m.kind == "raid" or m.kind == "world") then real[#real + 1] = m end end
G.Sync() G.Save({ true, true, true, true, true })
function Peer(name, p)
  p.reset, p.untilTime, p.goals, p.drops = time() + 86400, time() + 3000, p.goals or {}, p.drops or {}
  G.Current().peers[name] = p
end
""")
r = L.execute(r"""
Box("goals")._vscroll = 300
UI.GroupProbe.show(true, true, false) UI.Refresh()
local top = Box("goals")._vscroll
Box("goals")._vscroll = 200
UI.Refresh()
local same = Box("goals")._vscroll
Peer("Ann-R", { search = { [99000] = 1 } })
return top, same
""")
check("another page: the list begins from its top", r[0] == 0, r)
check("...the same page keeps its place", r[1] == 200, r)

r = L.execute(r"""
-- a card far down, opened from "Who is looking for a group"
local far
for i = 1, 14 do items[i].item.id = real[i].id items[i].item.boss = "Boss " .. i end
db.guildOld = true
G.Current().peers = {}
Peer("Ann-R", { search = { [real[13].id] = 1 } })
UI.Refresh()
local row
for _, b in ipairs(ALL_REGIONS) do
  if b._type == "FontString" and Seen(b) and (b:GetText() or ""):find("^Boss 13  ") then row = b._parent end
end
row:GetScript("OnClick")(row)
return Box("goals")._shownIndex or 0
""")
check("a card opened from the right page is shown on the left", r is not None and r > 10, r)

# ---- drops: one line in sight, the newest
r = L.execute(r"""
local today = math.floor(time() / 86400)
G.Current().peers = {}
Peer("Ann-R", { drops = { [real[1].id] = { day = today - 3 } } })
Peer("Bob-R", { drops = { [real[2].id] = { day = today - 5 }, [real[3].id] = { day = today } } })
UI.Refresh()
local order = {}
for _, b in ipairs(Box("drops")._pool) do
  if b:IsShown() then for _, t in ipairs(ALL_REGIONS) do
    if t._parent == b and t._type == "FontString" and t:IsShown() and (t:GetText() == "Ann" or t:GetText() == "Bob") then order[#order + 1] = t:GetText() end
  end end
end
return table.concat(order, " ")
""")
check("what has dropped in the guild: the newest first", r == "Bob Ann Bob", r)

# ---- my goal that the list no longer has goes to its own kind
r = L.execute(r"""
local gone
for _, m in ipairs(ns.CATALOG.items) do if m.kind == "world" and m.id then
  local listed = false
  for _, e in ipairs(items) do listed = listed or e.item.id == m.id end
  if not listed then gone = m end
end end
items[13].item.kind, items[14].item.kind = "raid", "raid"
G.Current().search, G.Current().ends = { [gone.id] = 1 }, { [gone.id] = time() + 3000 }
UI.Refresh()
local n = 0
for _, b in ipairs(Box("goals")._pool) do if b:IsShown() then for _, t in ipairs(ALL_REGIONS) do
  if t._parent == b and t._type == "FontString" and t:IsShown() and t:GetText() == T.kind_world then n = n + 1 end
end end end
return n
""")
check("one heading for the world bosses, also with a search of mine that the list no longer has", r == 1, r)

# ---- the places of an achievement
r = L.execute(r"""
db.journal = { instances = { { id = 317, map = 1008, name = "Mogu" }, { id = 330, map = 1009, name = "Heart" }, { id = 320, map = 996, name = "Terr" } } }
local place = UI.private.Draw.place
return place({ ach = 1, place = "MSV / HoF / Terrace" }), place({ ach = 1, place = "WotLK Heroic Dungeons" }), place({ ach = 1, place = "Firelands" }), place({ place = "Land" })
""")
check("raids of an achievement have the game's names, a sort of dungeons is no place", list(r)[0] == "Mogu, Heart, Terr" and list(r)[1] == ""
      and list(r)[2] != "" and list(r)[3] == "Land", list(r))

# ---- messages to the guild
r = L.execute(r"""
Later(60) sent = {}
MOCK.gt = MOCK.gt + .9
G.Find(real[1].id, 1) for i = 1, 30 do Later(.1) end
G.Find(real[1].id, nil) for i = 1, 30 do Later(.1) end
local first = #sent
G.Find(real[1].id, 1) Later(1.1) G.Find(real[1].id, nil) for i = 1, 40 do Later(.1) end
local gap = 99
for i = 2, #sent do gap = math.min(gap, sent[i][2] - sent[i - 1][2]) end
return first, #sent, gap
""")
check("two messages never come within one second", r[1] >= 3 and r[2] > 1.2, list(r))

r = L.execute(r"""
Later(60) sent = {}
local random = math.random
math.random = function(a, b) return b end
GetNumGuildMembers = function() return 60 end
GetGuildRosterInfo = function(i) return "Member" .. i .. "-R", nil, nil, nil, nil, nil, nil, nil, true, nil, "MAGE" end
Fire("GUILD_ROSTER_UPDATE", false)
Fire("CHAT_MSG_ADDON", "MSSGroup1", "1:Q:0:0:0:0:0:", "GUILD", "Member5-R")
Later(1)
local waiting = #sent
G.Find(real[1].id, 1)
for i = 1, 20 do Later(.1) end
math.random = random
return waiting, #sent, sent[1] and sent[1][1] or "-"
""")
check("a search just started does not wait behind the answer to a newcomer", r[0] == 0 and r[1] == 1 and ":%d:" % 0 not in r[2][:4], list(r))

r = L.execute(r"""
Later(60) sent = {}
InCombatLockdown = function() return true end
G.Find(real[1].id, nil) Later(2)
InCombatLockdown = function() return false end
G.Find(real[1].id, 1) Later(1)
local held = #sent
for i = 1, 60 do Later(.1) end
return held, #sent
""")
check("...but a wait the game has asked for is not cut short", r[0] == 0 and r[1] == 1, list(r))

env.finish()
