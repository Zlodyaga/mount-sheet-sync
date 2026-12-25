"""3.2.3: "Farm the same as..." - the marks of raids and dungeons taken over from another character (FarmCopy.lua, UI.Farm.lua):
a new character is asked by a card, any other by a right click; undo until /reload; both without the companion and with its list.

    python3 test_addon_farmlike.py
"""
from addon_env import start
from window_helpers import Window, plain

env = start(with_sheet=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute(r"""
s, db = MSS_NS, MountSheetSyncDB
UI, S = s.UI, s.UI.state
me = s.GetPlayer()
db.kills, db.notFarmed, db.farmAgain, db.week, db.standalone = {}, nil, nil, nil, nil
db.chars = {}
function hero(name, extra)
  local c = { name = name, realm = "Ревущий фьорд", classFile = "MAGE", guid = "Player-1602-" .. name, faction = "Horde", seen = time() }
  for k, v in pairs(extra or {}) do c[k] = v end
  db.chars[name .. "-Ревущий фьорд"] = c
end
raids = {}
for _, m in ipairs(s.CATALOG.items) do
  if m.kind == "raid" and not m.faction and not tostring(m.mount):find("%[") then raids[#raids + 1] = m end
end
function entry(name) for _, c in ipairs(s.GetAllRemaining()) do if c.name == name then return c end end end
function who(name) local c = entry(name) return c.who end
function offs(name) local _, no = s.FarmRows(entry(name)) local n = 0 for _ in pairs(no) do n = n + 1 end return n end
function again() s.rev = s.rev + 1 end
function login(sheet) MountSheetSyncSheet = sheet s.programSheet = nil s.StartMode() again() end
function plans(farm) local n = 0 for _, r in ipairs(db.kills) do if r.kind == "plan" and (farm == nil or r.farm == farm) then n = n + 1 end end return n end
hero("Альфа") hero("Бета") hero("Гамма", { faction = "Alliance" }) hero("Дельта")
db.mode = "local"
login(nil)
s.RememberCharacter() again() s.BuildStandalone() again()
for _, n in ipairs({ "Альфа", "Бета", "Гамма" }) do
  for i = 1, 5 do s.AddPlan(raids[i], "row", false, who(n), true) end
end
s.AddPlan(raids[6], "row", false, who("Гамма"), true)
s.AddPlan(raids[7], "row", false, who("Дельта"), true)
again()
""")
check("a first login beside other characters: the addon will ask", L.eval("db.chars['Эйра-Ревущий фьорд'].askFarm") is True)
check("…those known before are not asked", L.eval("db.chars['Альфа-Ревущий фьорд'].askFarm") is None)
check("the example offered: whose marks most others share, of the same side", str(L.eval("s.FarmSources(entry('Эйра'), s.GetAllRemaining(), true)[1].name")) == "Альфа")

w = Window(env)
L.execute("UI.SelectTab(1) RunTimers()")
text = lambda: " | ".join(plain(L.eval("S.farmCard.%s._text" % x)) for x in ("title", "counts.text", "main", "other"))
check("the card stands above the list of the new character", L.eval("S.farmCard and S.farmCard._shown") and "новый персонаж" in text() and "выключится строк: 5" in text()
      and "Оставить всё" in text(), text())
L.execute("S.farmCard.counts._scripts.OnEnter(S.farmCard.counts) S.farmCard.counts._scripts.OnLeave(S.farmCard.counts)")
L.execute("UI.SelectChar('Альфа') RunTimers()")
check("over the count: which bosses", L.eval("#GameTooltip.lines") == 7 and str(L.eval("GameTooltip.lines[2]")).endswith("- не фармить"), str(L.eval("table.concat(GameTooltip.lines, " + repr("; ") + ")")))
check("no card over another character", not L.eval("S.farmCard._shown"))
L.execute("UI.SelectChar(UI.private.ALL_CHARS) RunTimers()")
check("no card over the table of all", not L.eval("S.farmCard._shown"))
L.execute("UI.SelectTab(4) RunTimers()")
check("no card on other tabs", not L.eval("S.farmCard._shown"))
L.execute("UI.SelectTab(1) UI.SelectChar(nil) RunTimers() S.farmCard.pick._scripts.OnClick(S.farmCard.pick) menu = MENUS[#MENUS].items")
check("the list of examples: only those that change something", L.eval("#menu") == 4 and L.eval("menu[1].on()") and not L.eval("menu[2].on()"),
      [str(L.eval("menu[%d].text" % i)) for i in range(1, L.eval("#menu") + 1)])
L.execute("for _, m in ipairs(menu) do if m.text:find('Гамма') then m.cb() end end RunTimers()")
check("another example: the count follows", "выключится строк: 6" in text(), text())
L.execute("before = #db.kills S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers()")
check("Apply: the rows are off, six marks in the log, the question is gone", L.eval("offs('Эйра')") == 6 and L.eval("#db.kills - before") == 6
      and L.eval("db.chars['Эйра-Ревущий фьорд'].askFarm") is None, (L.eval("offs('Эйра')"), L.eval("#db.kills - before")))
check("…the card says so and offers to undo", "Готово" in text() and "Отменить" in text() and L.eval("S.farmCard._shown"), text())
check("the marks are kept by the addon itself", L.eval("(function() local n = 0 for _ in pairs(db.standalone.off[me.key]) do n = n + 1 end return n end)()") == 6)
L.execute("UI.SelectTab(4) RunTimers()")
log = [plain(t) for t in w.shown_rows()]
check("«Log»: one line, not six", sum("так же, как Гамма (строк: 6)" in t for t in log) == 1 and sum("Эйра" in t for t in log) == 1, log[:4])
L.execute("""
UI.SelectTab(1) RunTimers()
s.AddPlan(raids[2], "row", true, nil, true) RunTimers()     -- changed by hand after that
s.AddPlan(raids[3], "row", true, nil, true) s.AddPlan(raids[3], "row", false, nil, true) RunTimers()   -- there and back: the player's own now
S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers()
""")
check("Undo: everything as it was, the rows changed by hand are left alone", L.eval("offs('Эйра')") == 1 and L.eval("plans(true)") == 6, (L.eval("offs('Эйра')"), L.eval("plans(true)")))
check("…and the question is back", L.eval("S.farmCard._shown") and "новый персонаж" in text(), text())
L.execute("S.farmCard.other._scripts.OnClick(S.farmCard.other) RunTimers()")
check("«Keep all»: no more questions, nothing changed", not L.eval("S.farmCard._shown") and L.eval("offs('Эйра')") == 1 and L.eval("db.chars['Эйра-Ревущий фьорд'].askFarm") is None)

# a right click on a character on the left


def side():   # the rows on the left are sorted anew after every change
    g.side = [f for f in w.pool(24) if f.elem.listKey == "Дельта-Ревущий фьорд"][0]


side()
L.execute(r"""
side._scripts.OnClick(side, "RightButton")
root = MENUS[#MENUS].items
for _, m in ipairs(root) do if m.text == s.L.farm_menu then sub = m.items end end
""")
check("a right click on the left: «Farm the same as» with the others", L.eval("sub and #sub") == 4 and str(L.eval("root[1].text")) == "Дельта", L.eval("sub and #sub"))
L.execute("for _, m in ipairs(sub) do if m.text:find('Бета') then m.cb() end end RunTimers()")
check("…opens the card of that character with both directions", "выключится строк: 5, включится строк: 1" in text() and "Отмена" in text() and L.eval("S.selectedChar") == "Дельта", text())
L.execute("S.farmCard.other._scripts.OnClick(S.farmCard.other) RunTimers()")
check("Cancel: nothing changed", not L.eval("S.farmCard._shown") and L.eval("offs('Дельта')") == 1)
L.execute("""
side._scripts.OnClick(side, "RightButton")
for _, m in ipairs(MENUS[#MENUS].items) do if m.text == s.L.farm_menu then for _, v in ipairs(m.items) do if v.text:find('Бета') then v.cb() end end end end
RunTimers() S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers()
""")
check("Apply works on another character too", L.eval("offs('Дельта')") == 5 and L.eval("offs('Бета')") == 5)
check("…once: nothing left to change", L.eval("#s.FarmDiff(entry('Дельта'), entry('Бета'))") == 0)
L.execute("S.farmCard.other._scripts.OnClick(S.farmCard.other) RunTimers()")
check("Close: the card goes, the marks stay", not L.eval("S.farmCard._shown") and L.eval("offs('Дельта')") == 5)
side()
L.execute("""
side._scripts.OnClick(side, "RightButton")
for _, m in ipairs(MENUS[#MENUS].items) do if m.text:find("до «как Бета»") then m.cb() end end RunTimers()
""")
check("…and can still be undone from the menu of the character", L.eval("offs('Дельта')") == 1 and L.eval("s.FarmChanged(entry('Дельта'))") is None, L.eval("offs('Дельта')"))
side()
L.execute("""
function like(name) side._scripts.OnClick(side, "RightButton")
  for _, m in ipairs(MENUS[#MENUS].items) do if m.text == s.L.farm_menu then for _, v in ipairs(m.items) do if v.text:find(name) then v.cb() end end end end RunTimers() end
like('Бета') n = #db.kills
s.AddPlan(raids[8], "row", false, who("Бета"), true)          -- the window is not redrawn yet
S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers()
""")
check("the example changed a moment ago: the new count is shown first, nothing is applied", L.eval("#db.kills - n") == 1 and "выключится строк: 6" in text(), text())
L.execute("""
n = #db.kills
s.AddPlan(raids[8], "row", true, who("Бета"), true) s.AddPlan(raids[9], "row", false, who("Бета"), true)
S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers()
""")
check("…also when the count is the same and the rows are others", L.eval("#db.kills - n") == 2 and "выключится строк: 6" in text(), text())
L.execute("s.SetListed('Бета-Ревущий фьорд', false) RunTimers()")
check("the example removed from the list: the card closes instead of taking another one", not L.eval("S.farmCard._shown"))
L.execute("s.SetListed('Бета-Ревущий фьорд', true) RunTimers()")

# with the companion's list
L.execute(r"""
function list(names, off)
  local out = { generated = time() - 60, resetAt = time(), seen = {}, mounts = {}, chars = {} }
  for i, n in ipairs(names) do
    local ch = { name = n, keys = { s.Norm(n) }, items = {}, off = {} }
    for j = 1, 10 do table.insert(off[i][j] and ch.off or ch.items, setmetatable({ y = j == 3 or nil }, { __index = raids[j] })) end
    out.chars[i] = ch
  end
  out.chars[#out.chars + 1] = { name = "Чужой", keys = { "чужой" }, items = { raids[1] }, off = { raids[2] } }
  return out
end
db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week, db.mode = {}, nil, nil, nil, nil, "program"
db.chars[me.name .. "-" .. me.realm].askFarm = true
login(list({ "Эйра", "Альфа" }, { { [4] = true }, { [1] = true, [2] = true, [3] = true } }))
UI.SelectChar(nil) UI.Refresh() RunTimers()
""")
check("with the companion: both directions, a boss killed already too", "выключится строк: 3, включится строк: 1" in text(), text())
L.execute("s.ToggleHidden('raid') RunTimers()")
check("raids hidden by «Show»: the preview counts them all the same", "выключится строк: 3, включится строк: 1" in text(), text())
L.execute("s.ToggleHidden('raid') RunTimers()")
check("a character of another account cannot be changed, but can be the example", not L.eval("s.CanFarmLike(entry('Чужой'))") and L.eval("#s.FarmSources(entry('Эйра'), s.GetAllRemaining(), true)") == 2)
L.execute("S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers() again()")
check("Apply: seen at once, before the companion's next list", L.eval("offs('Эйра')") == 3 and L.eval("plans(false)") == 3 and L.eval("plans(true)") == 1, L.eval("offs('Эйра')"))
L.execute("S.farmCard.main._scripts.OnClick(S.farmCard.main) RunTimers() again()")
check("Undo as well", L.eval("offs('Эйра')") == 1 and L.eval("#s.FarmDiff(entry('Эйра'), entry('Альфа'))") == 4, L.eval("offs('Эйра')"))
# one row of a place switched off as a whole
L.execute("""
db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week = {}, nil, nil, nil, nil
login(list({ "Эйра" }, { {} }))
s.AddPlan(raids[1], "place", false, nil, true) again() PLACE = offs("Эйра")
s.AddPlan(raids[1], "row", true, nil, true) again() ROW = offs("Эйра")
s.AddPlan(raids[1], "row", false, nil, true) again() OFF = offs("Эйра")
s.AddPlan(raids[1], "row", true, nil, true) s.AddPlan(raids[1], "place", false, nil, true) again() TWICE = offs("Эйра")
""")
check("a whole raid off, then one row on again: it is back at once", L.eval("ROW == PLACE - 1 and OFF == PLACE and TWICE == PLACE"),
      [L.eval(x) for x in ("PLACE", "ROW", "OFF", "TWICE")])
# alone in the list, or everyone the same
L.execute("""
db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week = {}, nil, nil, nil, nil
db.chars[me.name .. "-" .. me.realm].askFarm = true
db.chars["Альфа-Ревущий фьорд"].askFarm = true
login(list({ "Эйра", "Альфа" }, { {}, {} }))
MountSheetSyncSheet.chars[3] = nil again() UI.SelectChar(nil)
""")
check("nobody farms otherwise: no question, it waits", not L.eval("S.farmCard._shown") and L.eval("db.chars['Эйра-Ревущий фьорд'].askFarm") is True)
L.execute("""
s.AddPlan(raids[1], "row", false, who("Альфа"), true) RunTimers()
""")
check("the second character set up by hand, though never asked: the new one can be like it", L.eval("S.farmCard._shown") and "выключится строк: 1" in text(), text())
L.execute("""UI.SelectChar("Альфа") RunTimers()""")
check("…and it is not asked itself any more", not L.eval("S.farmCard._shown") and L.eval("db.chars['Альфа-Ревущий фьорд'].askFarm") is None)
L.execute("""
db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week = {}, nil, nil, nil, nil
two = list({ "Эйра" }, { {} })
two.chars[1].items[1] = setmetatable({ place = "Raid", kind = "raid" }, { __index = raids[1] })
two.chars[1].items[2] = setmetatable({ place = "RAID", kind = "raid" }, { __index = raids[2] })
login(two)
s.AddPlan(two.chars[1].items[1], "place", false, nil, true) again() BOTH = offs("Эйра")
s.AddPlan(two.chars[1].items[2], "row", true, nil, true) again()
""")
check("the raid written in other letters is the same raid", L.eval("BOTH") == 2 and L.eval("offs('Эйра')") == 1, (L.eval("BOTH"), L.eval("offs('Эйра')")))
env.finish()
