"""3.3.0, what a player meets on ordinary days: a mark "not farming" taken back where it was made (one character is enough), a mount
learned from the mail leaves the lists of all characters at once, hidden kinds are named as such, a raid whose boss is dead is not
announced at the door, the week of the history and the plan's clock go on while the window is open, the guild sees the played character."""
from addon_env import start
from window_helpers import Window, plain

env = start(with_sheet=False, guard=False)
L, g, check = env.L, env.g, env.check
L.execute("""
n, ui, P = MSS_NS, MSS_NS.UI, MSS_NS.UI.private
n.UsesListWords = function() return true end   -- no Google sheet
CHAT = {} DEFAULT_CHAT_FRAME.AddMessage = function(_, t) CHAT[#CHAT + 1] = t end
function settle() for _ = 1, 30 do RunTimers() end end
function click(elem, mouse)   -- on any button of the list: this row may be below the edge
  local b
  ui.state.listBox:ForEachFrame(function(f) b = b or f end)
  local keep = b.elem
  MENUS, b.elem = {}, elem
  b:GetScript("OnClick")(b, mouse)
  b.elem = keep
  return MENUS[1]
end
""")


def chat():
    out = " ".join(plain(t) for t in L.eval("CHAT").values())
    L.execute("CHAT = {}")
    return out


# one character, no program
L.execute("""
for key, c in pairs(n.GetDB().chars) do if c.name ~= "Эйра" then n.GetDB().chars[key] = nil end end
n.BuildStandalone() n.OnChange() settle()
""")
w = Window(env)
check("one character: no «All characters» to go to", len(w.char_rows()) == 1, w.char_rows())
L.execute("item = nil for _, e in ipairs(n.GetRemaining().items) do if e.item.kind == 'raid' and not item then item = e.item end end left = n.GetRemaining().left")
chat()
L.execute("n.AddPlan(item, 'row') settle()")
said = chat()
check("«not farming»: the chat says where to take it back, no word of a program", "«Не фармлю» > правый щелчок" in said and "программ" not in said, said)
view = L.eval("function() return P.RemainingView(n.GetRemaining(), true) end")


def section(kind):      # the rows under the heading of the section
    rows, out = list(view()["list"].values()), None
    for r in rows:
        if r.group:
            out = [] if plain(r.text) == kind else out if out is None else out + [None]
        elif out is not None and None not in out:
            out.append(r)
    return [r for r in out or [] if r is not None]


raids = section("Рейды")
check("it is the last, quiet row INSIDE the raids: an arrow in the icon column, folded", raids[-1].fold and raids[-1].text == "Не фармлю: 1" and "ArrowRight" in raids[-1].icon
      and not raids[-1].group and plain(raids[-1]["values"].boss) == "Не фармлю: 1" and not any(e.again for e in raids), raids[-1].text)
NOT = lambda e: bool(e.fold) and str(e.text).startswith("Не фармлю")
check("...the dungeons have none of their own", not any(NOT(e) for e in section("Подземелья")))
g.click(raids[-1], "LeftButton")
raids = section("Рейды")
check("a click opens it: the row is there, grey, with a pale icon", raids[-1].again and raids[-1].dim and "ArrowDown" in raids[-2].icon
      and raids[-1]["values"].mount == "|cff8c8c8c" + str(L.eval("n.Shown(item, 'mount')")) + "|r", raids[-1]["values"].mount)
menu = g.click(raids[-1], "RightButton")
items = [str(i.text) for i in menu["items"].values()]
check("its menu has one thing: farm it again", items[1:] == ["Снова фармлю на этом персонаже"], items)
menu["items"][2].cb()
L.execute("settle()")
check("...and it is back, nothing left to fold", L.eval("n.GetRemaining().left == left") and not any(NOT(e) for e in view()["list"].values()))
L.execute("for _, e in ipairs(n.GetRemaining().items) do if e.item.kind == 'raid' or e.item.kind == 'dungeon' then n.AddPlan(e.item, 'row', false, nil, true) end end hid = n.GetDB().hideKinds n.GetDB().hideKinds = { world = true, rare = true } settle()")
rows = [plain(r.text) for r in view()["list"].values() if r.text]
check("everything is off: said on top, each section keeps its own fold", "Всё выключено" in rows[1] and rows.count("Рейды") == 1 and sum(r.startswith("Не фармлю: ") for r in rows) >= 2, rows)
L.execute("n.GetDB().hideKinds = hid for _, i in ipairs(n.GetRemaining().off) do n.AddPlan(i, 'row', true, nil, true) end settle()")
chat()

# hidden kinds are not a hidden character
L.execute("n.GetDB().hideKinds = { raid = true } note = n.HiddenNote() n.GetDB().hideKinds = nil")
check("hidden raids are called hidden, not a missing character", "скрыто: Рейды" in L.eval("note"), L.eval("note"))

# the door of a raid whose boss is dead
L.execute("""
M = nil
for _, m in ipairs(n.GetAttemptsList()) do local r = m.raw or m if r.kind == "raid" and r.im and r.je and r.d and r.d[1] and not r.sep and not M then M = r end end
n.GetDB().journal = { encounters = { { id = M.e and M.e[1] or 9999, i = 758, j = M.je, name = M.boss } }, instances = { { id = 758, map = M.im, raid = true, name = M.place } } }
n.BuildStandalone() n.OnChange() settle()
for _, d in ipairs(M.d) do D = D or d ~= 8 and d or nil end   -- the first is that of a keystone
function walk(inside)
  MOCK.inst = inside and { name = M.place, type = "raid", diff = D, max = 25, id = M.im } or { name = "Мир", type = "none", diff = 0, max = 0, id = 0 }
  Fire("PLAYER_ENTERING_WORLD") settle()
end
walk(true)
""")
first = chat()
L.execute("Fire('ENCOUNTER_END', M.e and M.e[1] or 9999, M.boss, D, 25, 1) settle() walk(false) Advance(1200) walk(false)")
chat()
L.execute("walk(true)")
second = chat()
check("the mounts of the raid are named at the door while the boss is alive, not after its death", "Здесь маунт" in first and "Здесь маунт" not in second, (first, second))
L.execute("walk(false) Advance(MOCK.untilReset + 60) MOCK.untilReset = 604740 walk(true)")
check("...and again after the reset", "Здесь маунт" in chat())
L.execute("walk(false)")

# an old raid on normal: the row of the heroic mount shares the lockout - closed until the reset, but no attempt
L.execute("""
H = nil
for _, e in ipairs(n.GetRemaining().items) do local i = e.item if i.kind == "raid" and i.im == 967 and i.d and i.d[1] == 2 and not H then H = i end end
function heroic() for _, e in ipairs(n.GetRemaining().items) do if e.item == H then return e.done end end end
function tries() for _, m in ipairs(n.GetAttemptsList()) do if m.id == H.id then return m.n, m.left end end end
open, n0, left0 = heroic(), tries()
MOCK.inst = { name = H.place, type = "raid", diff = 4, max = 25, id = 967 }
Fire("ENCOUNTER_END", H.e[1], H.boss, 4, 25, 1) settle()
shut, n1, left1 = heroic(), tries()
walk(false)
""")
check("the boss killed on normal: the heroic mount is closed for the week in «Remaining» and in «Attempts», without an attempt",
      L.eval("open == false and shut == true and n1 == n0 and left0 == 1 and left1 == 0"), tuple(L.eval(x) for x in ("open", "shut", "n0", "n1", "left0", "left1")))

# not farmed on this character: not announced at the door either
L.execute("""
n.AddPlan(H, "place", false, nil, true) settle() CHAT = {}
Advance(MOCK.untilReset + 60) MOCK.untilReset = 604740
n.GetDB().journal = { encounters = { { id = H.e[1], i = 187, j = H.je, name = H.boss } }, instances = { { id = 187, map = 967, raid = true, name = H.place } } }
n.BuildStandalone() n.OnChange() settle()
quiet = n.EnterNoteText(187, 5)
for _, i in ipairs(n.GetRemaining().off) do if i.im == 967 then n.AddPlan(i, "row", true, nil, true) end end settle()
loud = n.EnterNoteText(187, 5)
""")
check("«not farming»: the door says nothing about it, farmed again - it does", L.eval("quiet == nil and loud ~= nil"), (L.eval("quiet"), L.eval("loud")))

# one mount, two bosses: the Blue Drake of Malygos and of the Oculus - it dropped from the one killed last
L.execute("""
TWO = {}
for _, m in ipairs(n.GetAttemptsList()) do local r = m.raw or m
  for _, o in ipairs(n.GetAttemptsList()) do if o.id == m.id and o ~= m and #TWO == 0 and r.kind == "raid" then TWO = { m, o } end end end
if TWO[1] then
  n.SetAttempts(TWO[2].raw, 95) n.SetAttempts(TWO[1].raw, 3) settle()
  local r = TWO[1].raw
  table.insert(n.GetDB().kills, { id = "two", time = time(), kind = "raid", boss = r.boss, encounterID = r.e and r.e[1], difficultyID = r.d and r.d[1], char = MOCK.name, charKey = MOCK.guid, weekEnd = n.WeekEnd() })
  n.OnChange() settle()
  drop = n.DropInfo(TWO[1].id)
end
""")
if L.eval("#TWO") == 2:
    check("a mount of two bosses: the count is of the boss killed last", L.eval("drop.n == 4 and drop.row == n.AttemptKey(TWO[1].raw)"), (L.eval("drop.n"), L.eval("drop.row")))

# Rarity: the mammoth of the Alliance is the same row as the Horde's; the list is made once for the whole import
L.execute("""
local list = {}
for i, m in ipairs(n.GetAttemptsList()) do if i <= 5 then list["m" .. i] = { spellId = m.id, attempts = 200 } end end
C_MountJournal.GetMountFromSpell = function(id) return id end
Rarity = { db = { profile = { groups = { mounts = { A = { spellId = 286, attempts = 123 } } } } } }
twin = nil for _, p in ipairs(n.RarityPlan()) do if p.entry.id == 287 then twin = p.to end end
Rarity.db.profile.groups.mounts = list
local old, made = n.BuildStandalone, 0
n.BuildStandalone = function(...) made = made + 1 return old(...) end
CHAT = {} n.RarityImport(true) builds = made n.BuildStandalone = old Rarity = nil
""")
said = chat()
check("Rarity: the count of the Alliance mammoth is found", L.eval("twin == 123"), L.eval("twin"))
check("...many mounts at once: one list, and no word of a program that is not there", L.eval("builds == 1") and "Перенесено из Rarity" in said and "рограмма" not in said, (L.eval("builds"), said))

# commands that cannot be taken back want to be typed exactly
L.execute("RELOADED = nil kept = #n.GetDB().kills run = SlashCmdList.MOUNTSHEETSYNC run('clear help') run('clear?') run('reload?') run('sync now')")
check("«/mss clear?» and «clear help» ask, they do not clear; no reload either", L.eval("#n.GetDB().kills == kept and not RELOADED"), (L.eval("kept"), L.eval("#n.GetDB().kills"), L.eval("RELOADED")))
L.execute("a1 = n.ToggleMinimapButton('off') a2 = n.ToggleMinimapButton('off') a3 = n.ToggleMinimapButton('on') a4 = n.ToggleMinimapButton()")
check("/mss minimap off twice is off, on is on, alone it switches", L.eval("a1 == false and a2 == false and a3 == true and a4 == false"))

# the history stays open across the weekly reset
L.execute("""
n.History.Drop(n.GetDB(), 363, time() - 60, "Player-1602-0ABCDEF1", "Эйра") n.GetDB().drops["363"] = { time = time() - 60, char = "Эйра", n = 5 }
ui.SelectTab(P.TAB_DROPS) ui.state.showHistory = true ui.Refresh() settle()
function cards()
  for _, r in ipairs(ALL_REGIONS) do
    if r._type == "FontString" and r._text == n.L.hist_week and r._shown then
      for _, q in ipairs(ALL_REGIONS) do if q._parent == r._parent and q ~= r and q._type == "FontString" and tonumber(q._text) then return q._text end end
    end
  end
end
""")
before = L.eval("n.History.Summary().current")
L.execute("Advance(MOCK.untilReset + 60) MOCK.untilReset = 604740 drawn = nil local old = ui.History ui.History = function(...) drawn = true return old(...) end ui.state.frame:GetScript('OnUpdate')(ui.state.frame, 31)")
check("the open history is drawn again by the window's clock", before == 1 and L.eval("drawn") and L.eval("n.History.Summary().current") == 0, before)
L.execute("ui.state.showHistory = nil ui.SelectTab(1) settle()")

# the evening's clock: the plan of 30 minutes is made again while the time runs out
L.execute("""
n.GetDB().plan = { min = 30 } ui.SelectTab(6) settle()
for _, c in ipairs(ui.state.planChips) do if c.label._text and tostring(c.label._text):find("^30") then c:GetScript("OnClick")(c) end end
settle() ui.PlanGo() ui.StartPlan() settle()
one = ui.state.planView
Advance(60) ui.PlanCheck() settle() same = ui.state.planView == one
Advance(900) ui.PlanCheck() kept = ui.state.planView == one settle() new = ui.state.planView ~= one
n.GetDB().plan = nil ui.SelectTab(1) settle()
""")
check("the running plan is made again as the time goes, the old one stays until then", L.eval("same and kept and new"), (L.eval("same"), L.eval("kept"), L.eval("new")))

# a mount learned from the mail: with the program's list, which knows nothing of it yet
env2 = start(guard=False)
L2 = env2.L
L2.execute("""
n = MSS_NS
function farm(id) local c = 0 for _, ch in ipairs(n.GetAllRemaining()) do for _, e in ipairs(ch.r.items) do if e.item.id == id then c = c + 1 end end end return c end
n.GetDB().collection = { ids = { 1 }, names = { "x" }, mounts = {}, updated = 1 } n.OnChange() for _ = 1, 20 do RunTimers() end
ID = nil for _, e in ipairs(n.GetRemaining().items) do if e.item.id and e.item.kind == "raid" and not ID then ID = e.item.id end end
had, left = farm(ID), n.GetRemaining().left
n.CollectionAdd(ID, "Маунт") for _ = 1, 20 do RunTimers() end
now, after = farm(ID), n.GetRemaining().left
grid = 0 for _, r in ipairs(n.GetSummary()) do if r.item.id == ID then grid = grid + 1 end end
""")
L2.execute("""
other = nil for _, e in ipairs(n.GetRemaining().items) do if e.item.id and e.item.kind == "raid" and e.item.id ~= ID and not other then other = e.item.id end end
before = farm(other)
C_MountJournal.GetMountIDs = function() return { 1, ID, other } end
C_MountJournal.GetMountInfoByID = function(id) return "Маунт " .. id, id, 1, false, true, 1, false, false, nil, false, true, id, false end
n.ScanCollection()
scanned = farm(other)
""")
check("...and so does one the full scan of the collection finds", L2.eval("before > 0 and scanned == 0"), (L2.eval("before"), L2.eval("scanned")))
check("a learned mount leaves the list of every character, the grid and the count at once", L2.eval("had > 0 and now == 0 and grid == 0 and after < left"),
      tuple(L2.eval(x) for x in ("had", "now", "grid", "left", "after")))

# a new week begins while the program is off (or the player is in the game): its marks are of the last week
L2.execute("""
stamp, was = MountSheetSyncSheet.generated, n.GetRemaining()
MountSheetSyncSheet.generated, MountSheetSyncSheet.resetAt = time() - 60, n.WeekEnd() - 604800 + 60
n.OnChange() a = n.GetRemaining()
Advance(MOCK.untilReset + 600) MOCK.untilReset = 604200
n.OnChange() b = n.GetRemaining()
note = n.RemainingNote(b)
""")
check("a list from before the reset: everything is open again without waiting for the program", L2.eval("#a.marked > 0 and #b.marked == 0 and b.afterReset and not b.notReset and b.left > a.left"),
      tuple(L2.eval(x) for x in ("#a.marked", "#b.marked", "b.afterReset", "a.left", "b.left")))
check("...and the note says so", "Неделя сброшена" in str(L2.eval("note")), L2.eval("note"))

# the guild page: the character played now is out of the list - nobody else's goals in its place
L2.execute("""
IsInGuild = function() return true end
GetGuildInfo = function() return "Guild" end
GetNormalizedRealmName = function() return "Fjord" end
GetNumGuildMembers = function() return 0 end
C_ChatInfo = { RegisterAddonMessagePrefix = function() end, SendAddonMessage = function() end }
asked = {}
local old = n.GroupGoals
n.GroupGoals = function(c, guild) asked[#asked + 1] = { c and c.name or "-", guild and true or false } return old(c, guild) end
for _, c in ipairs(n.RosterList()) do if c.name == MOCK.name then n.SetListed(c.key, false) end end
if not (n.UI.state.frame and n.UI.state.frame:IsShown()) then n.UI.Toggle() end
n.UI.SelectTab(7) for _ = 1, 20 do RunTimers() end
all = asked[#asked][1]
for _, b in ipairs(ALL_REGIONS) do
  if b._type == "Button" and b._parent == n.UI.state.group and b._points[1] and b._points[1].x == 121 then b:GetScript("OnClick")(b) break end
end
for _ = 1, 20 do RunTimers() end
""")
check("a character out of the list: «All players» shows the first of the list, «Guild» nobody else's goals",
      L2.eval("all ~= '-' and all ~= MOCK.name and asked[#asked][2] and asked[#asked][1] == '-'"), (L2.eval("all"), L2.eval("asked[#asked][1]"), L2.eval("asked[#asked][2]")))
error = L2.eval("n.lastError and n.lastError.text") or L.eval("n.lastError and n.lastError.text")
check("no errors on the way", not error, error)
env.checks += env2.checks
env.finish()
