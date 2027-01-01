"""3.3.0, one language of the window: gold and bold is a section, a grey row with an arrow at its end is what the section also has but does not
need now; one red button on a page at most and only when there is something to do; mounts are purple, characters have the colour of their class;
no loose lines between the rows of a table."""
import re

from addon_env import start
from window_helpers import Window, plain

HOLES = """
function holes(list)     -- empty cells of the rows: they look as if something had not been loaded
  local out = {}
  for _, e in ipairs(list) do
    if e.cols and e.values and not (e.fold or e.head or e.band) then
      for _, c in ipairs(e.cols) do
        local v = tostring(e.values[c.key] or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
        if v == "" and not ({ icon = 1, grid = 1, bar = 1, num = 1, track = 1 })[c.key] then out[#out + 1] = c.key .. " of " .. tostring(e.values.boss or e.values.mount or e.values.what) end
      end
    end
  end
  return table.concat(out, " / ")
end
"""

env = start(guard=False)          # the program's list
L, g, check = env.L, env.g, env.check
L.execute("""
n, ui, S = MSS_NS, MSS_NS.UI, MSS_NS.UI.state
function visible(r) while r do if not r._shown then return false end r = r._parent end return true end
function red()      -- the red buttons on the screen
  local out = {}
  for _, b in ipairs(ALL_REGIONS) do if b._type == "Button" and rawget(b, "quiet") == false and visible(b) then out[#out + 1] = tostring(b:GetText()) end end
  return table.concat(out, ", ")
end
function settle() for _ = 1, 60 do RunTimers() end end
n.GetDB().plan = { min = 120, all = true }
""")
w = Window(env)
L.execute("settle()")

# --- red: something to do here and now
check("nothing new since the login: the button at the bottom is quiet", L.eval("S.syncButton.quiet == true and red() == ''"), L.eval("red()"))
L.execute("Fire('BOSS_KILL', 1, 'Новый босс') n.AddManual('Ша Злости') settle() ui.Refresh()")
check("a new record the program has not read: it is red", L.eval("S.syncButton.quiet == false"), L.eval("#n.GetDB().kills"))
L.execute("n.Journal.Attach(n.GetDB()) ui.Refresh()")     # /reload: the game has written the file
check("after /reload - quiet again", L.eval("S.syncButton.quiet == true"))
L.execute("sure = n.IsSure n.IsSure = function() return false end")      # nothing in the plan
most = {}
for tab in range(1, 8):
    L.execute("ui.SelectTab(%d) settle()" % tab)
    most[tab] = [x for x in L.eval("red()").split(", ") if x]
check("at most one red button on every tab; a plan without a route has nothing to start", all(len(v) <= 1 for v in most.values()) and most[6] == [], most)
L.execute("n.IsSure = sure n.GetDB().plan.finish = nil ui.SelectTab(4) settle()")
quiet = L.eval("S.addButton.quiet and S.scanButton.quiet")
L.execute("S.editBox:SetText('Ша') S.editBox:GetScript('OnTextChanged')(S.editBox, true)")
check("«Отметить» is red only when a name is typed in, «Найти в сохранениях» never", quiet and L.eval("S.addButton.quiet == false and S.scanButton.quiet"))
L.execute("S.editBox:SetText('') S.editBox:GetScript('OnTextChanged')(S.editBox, true)")
g.SlashCmdList["MOUNTSHEETSYNC"]("settings")
pages = {}
for page in (1, 2, 3, 4, 5):
    g.MountSheetSyncSettingsFrame.ShowPage(page)
    pages[page] = L.eval("red()")
check("the settings have no main thing to do: nothing red there", not any(pages.values()), pages)
L.execute("MountSheetSyncSettingsFrame:Hide()")

# an achievement earned while the tab is open: its row goes to the earned ones at once
L.execute("""
MountSheetSyncSheet.rewards = { { kind = "raid", boss = "Слава рейдеру", mount = "Наградной", diff = "Все", src = "reward", ach = 4321 } }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
earned = false
GetAchievementInfo = function(id) return id, "Слава", 10, earned end
ui.SelectTab(2) settle()
function open_rows() local c = 0 S.listBox:ForEachFrame(function(f) if f.elem.achievement then c = c + 1 end end) return c end
one = open_rows() earned = true Fire("ACHIEVEMENT_EARNED", 4321) settle() two = open_rows() GetAchievementInfo = nil
""")
check("an achievement earned with the tab open leaves the list at once", L.eval("one == 1 and two == 0"), (L.eval("one"), L.eval("two")))

# the Timelost Saddle: one achievement, one mount of your choice - one row, the mounts inside it
L.execute("""
P = ui.private
function saddle(name, mount, id) return { kind = "dungeon", group = "mplus", boss = name, mount = mount, diff = "M+", src = "reward", via = "saddle", ach = 63690, id = id } end
MountSheetSyncSheet.rewards = { saddle("Мастер ключей 1-го сезона Shadowlands / Затерянное во времени седло", "Первый"), saddle("Мифик ключей > Затерянное во времени седло", "Второй"),
  saddle("Мастер ключей 2-го сезона Shadowlands / Затерянное во времени седло", "Третий"), { kind = "raid", group = "raid", boss = "Слава", mount = "Четвёртый", diff = "Все", src = "reward", ach = 1 } }
MountSheetSyncSheet.rewards[5] = saddle("Мастер ключей 3-го сезона Shadowlands / Затерянное во времени седло", "Пятый") MountSheetSyncSheet.rewards[5].got = true
S.folds = { ach_mplus = true } MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
""")
def ach_rows():
    return [{k: plain(v) for k, v in e["values"].items()} | {"fold": bool(e.fold), "inner": e.inner} for e in L.eval("P.AchievementsView(n.GetAchievementRows()).list").values() if e["values"]]
rows = ach_rows()
pick = next(i for i, r in enumerate(rows) if r.get("mount") == "Один из 3 на выбор")
inside = [r for r in rows if r["inner"]]
check("the Timelost Saddle is one row, its mounts are inside: indented, with what each was the reward for", rows[pick]["fold"] and rows[pick]["boss"] == "Затерянное во времени седло"
      and [r["mount"] for r in inside] == ["Второй", "Первый", "Третий"] and rows[pick + 1:pick + 4] == inside
      and [r["was"] for r in inside] == ["Новая расцветка — только за седло", "Раньше — награда за: Мастер ключей 1-го сезона Shadowlands", "Раньше — награда за: Мастер ключей 2-го сезона Shadowlands"], rows)
check("...one collected in its season is under that season's achievement, not under the saddle", rows[-1]["boss"] == "Мастер ключей 3-го сезона Shadowlands" and rows[-1]["cond"] == "Прошлый сезон", rows[-1])
L.execute("""
ui.SelectTab(2) settle()
function row(mount) local r S.listBox:ForEachFrame(function(f) if f.elem.values and tostring(f.elem.values.mount):find(mount, 1, true) then r = f end end) return r end
head = row("на выбор")
col = {} for _, c in ipairs(head.elem.cols) do col[c.key] = c end
""")
L.execute("""
left = head:GetLeft() or 0
cursor = GetCursorPosition
GetCursorPosition = function() return (left + col.mount.x + 5) * head:GetEffectiveScale(), 0 end
head:MockClick() settle() closed = row("Первый") == nil and row("на выбор") ~= nil
row("на выбор"):MockClick() settle() again = row("Первый") ~= nil
GetCursorPosition = function() return (left + col.boss.x + 5) * head:GetEffectiveScale(), 0 end
row("на выбор"):MockClick() settle() still = row("Первый") ~= nil      -- the name: the achievement, as in the rows beside it
GetCursorPosition = cursor
S.folds = nil
""")
check("...a click folds and opens it, a click on the name does not", L.eval("closed and again and still"), (L.eval("closed"), L.eval("again"), L.eval("still")))
L.execute("MountSheetSyncSheet.rewards = { MountSheetSyncSheet.rewards[1] } MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1")
one = ach_rows()
check("...one mount left: nothing to choose, an ordinary row", len(one) == 1 and one[0]["boss"] == "Затерянное во времени седло" and one[0]["mount"] == "Первый" and not one[0]["fold"], one)

# --- colours and rows
L.execute(HOLES + """
function look(list)     -- what is not a heading, not a row of the table, not a fold; mounts and characters without their colour
  local loose, pale = {}, {}
  for _, e in ipairs(list) do
    if not (e.cols or e.group or e.band) then loose[#loose + 1] = tostring(e.text) end
    local m = e.values and e.values.mount
    if m and m ~= "" and not e.fold and not e.gridItem and not m:find("^|cffc9a0ff") and not m:find("^|cff8c8c8c") then pale[#pale + 1] = m end
    local who = e.values and e.values.who or e.head and not e.fold and e.text
    if who and not who:find("^|c%x%x%x%x%x%x%x%x") then pale[#pale + 1] = who end
  end
  return table.concat(loose, " / "), table.concat(pale, " / ")
end
MountSheetSyncSheet.mounts = { { id = 363, mount = "Непобедимый", boss = "Король-лич", p = 0.01, n = 40, kind = "raid", sheet = "Рейды" },
  { id = 999013, mount = "Мировой", boss = "Мировой босс", p = 0.01, n = 3, kind = "world", sheet = "Мировые боссы" } }
MountSheetSyncSheet.rewards = { { kind = "raid", boss = "Слава рейдеру", mount = "Наградной", diff = "Все", src = "reward", ach = 4321 },
  { kind = "raid", boss = "Слава рейдеру 2", mount = "Полученный", diff = "Все", src = "reward", ach = 4322, got = true } }
n.GetDB().drops = { ["363"] = { n = 42, time = time() - 100, char = "Эйра" } }
MountSheetSyncSheet.had = { { kind = "raid", mount = "Старый", boss = "Старый босс", n = 0, p = 0.01, id = 999014 }, { kind = "raid", mount = "Старый 2", boss = "Старый босс 2", n = 17, p = 0.01, id = 999015 } }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
P = ui.private
""")
views = {"dropped": "ui.DropsView(n.GetDrops()).list", "achievements": "P.AchievementsView(n.GetAchievementRows()).list", "attempts": "P.AttemptsView(n.GetAttemptsList(), 3).list",
         "log": "P.JournalView(n.GetDB()).list", "grid": "P.GridView(n.GetSummary(), n.GetAllRemaining()).list"}
for name, code in views.items():
    loose, pale = L.eval("look(%s)" % code)
    check(name + ": rows are there, only headings and rows, mounts purple, characters in their colours", L.eval("#%s > 0" % code) and not loose and not pale, (loose, pale))
    check(name + ": no empty cells", not L.eval("holes(%s)" % code), L.eval("holes(%s)" % code))
L.execute("ui.SelectTab(6) settle()")
loose, pale = L.eval("look(S.planView.list)")
check("plan: the same; only the notes at the end are lines of text", not pale and all(x.startswith("|cff8c8c8c") for x in loose.split(" / ") if x), (loose, pale))
order = [("band" if e.band else "head" if e.head else "row") for e in L.eval("S.planView.list").values()]
check("plan: the result stands above the column names, not in the table", order[0] == "band" and L.eval("S.planBand:IsShown() and S.planBand.text:GetText() == S.planView.list[1].text")
      and L.eval("(function() local bad S.listBox:ForEachFrame(function(f) bad = bad or f.elem.band end) return not bad end)()"), order[:4])
ach = list(L.eval("P.AchievementsView(n.GetAchievementRows()).list").values())
check("achievements: the earned ones are folded at the end of their section", [plain(e["values"].mount or "") for e in ach if e["values"] and not e.fold] == ["Наградной"]
      and ach[-1].fold and ach[-1].text == "Получено: 1", [plain(e.text or e["values"].mount) for e in ach])
drops = list(L.eval("ui.DropsView(n.GetDrops()).list").values())
folds = [e for e in drops if e.fold]
check("«Выпавшие»: what was collected before the addon and has no numbers is folded inside its section, with numbers it stays", len(folds) == 1 and folds[0].text == "Собраны раньше: 1"
      and any("Старый 2" in plain(e["values"].mount or "") for e in drops if e["values"]) and not any(plain(e["values"].mount or "") == "Старый" for e in drops if e["values"]),
      [plain(e.text or e["values"].mount) for e in drops])
L.execute("""
function seen(name) local found = false S.listBox:ForEachFrame(function(f) local v = f.elem.values if v and (v.mount or ""):find(name, 1, true) then found = true end end) return found end
ui.SelectTab(5) settle() was = seen("Старый|r")
MountSheetSyncSheet.had[1].n = 12 MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1      -- a new list with the tab open
ui.Refresh() settle() now = seen("Старый|r") MountSheetSyncSheet.had[1].n = 0
""")
check("...once its attempts are known, the row leaves the fold at once", L.eval("not was and now"), (L.eval("was"), L.eval("now")))
L.execute("n.GetDB().drops = nil MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1")
only = list(L.eval("ui.DropsView((function() local t = {} for _, d in ipairs(n.GetDrops()) do if d.old and (d.n or 0) == 0 then t[#t + 1] = d end end return t end)()).list").values())
check("...a new player has nothing else: open at once", any(e.fold for e in only) and any(plain(e["values"].mount or "") == "Старый" for e in only if e["values"]), [plain(e.text or "") for e in only])
# --- a plan with a route: its own red button comes before the one at the bottom
env2 = start(guard=False, with_sheet=False)
R = env2.L
R.execute("""
n, ui, S = MSS_NS, MSS_NS.UI, MSS_NS.UI.state
function visible(r) while r do if not r._shown then return false end r = r._parent end return true end
function red() local out = {} for _, b in ipairs(ALL_REGIONS) do if b._type == "Button" and rawget(b, "quiet") == false and visible(b) then out[#out + 1] = tostring(b:GetText()) end end return table.concat(out, ", ") end
function settle() for _ = 1, 60 do RunTimers() end end
n.Journal.Unsent = function() return true end        -- something for the companion app
n.GetDB().plan = { min = 120, all = true }
ui.Toggle() settle() left = red()
ui.SelectTab(6) settle() plan = red()
ui.PlanGo() ui.StartPlan() settle() running = red()
n.GetDB().plan.finish = nil
ui.SelectTab(4) settle() log = red()
S.editBox:SetText("Ша") S.editBox:GetScript("OnTextChanged")(S.editBox, true) typed = red()
""")
save = str(R.eval("S.syncButton:GetText()"))
check("something to send: the bottom button is red where the page has nothing of its own", R.eval("left") == save and R.eval("log") == save, (R.eval("left"), R.eval("log")))
check("...in the plan it is «Начать», with the clock running the bottom one again", R.eval("plan") == "Начать" and R.eval("running") == save, (R.eval("plan"), R.eval("running")))
check("...in the log - «Отметить» while a name is typed in: never two", R.eval("typed") == "Отметить", R.eval("typed"))
# a killed row: "killed" stands instead of the chance, a longer status takes the columns before it and nothing is left empty
R.execute(HOLES + """
ui.SelectTab(1) settle()
local item for _, e in ipairs(n.GetRemaining().items) do if e.item.kind == "raid" and not e.done and e.item.place then item = item or e.item end end
n.AddManual(item.boss) settle()
function killed() for _, e in ipairs(ui.private.RemainingView(n.GetRemaining(), true).list) do if e.done then return e end end end
function keys(e) local out = {} for _, c in ipairs(e.cols) do out[#out + 1] = c.key end return table.concat(out, " ") end
local own, wait = n.DoneText, " — убит, ждёт обновления"
short = keys(killed()) hole = holes(ui.private.RemainingView(n.GetRemaining(), true).list)
n.DoneText = function() return wait end middle = keys(killed()) middle_hole = holes({ killed() })
n.DoneText = function() return " — " .. ("очень длинно "):rep(9) end long = keys(killed())
n.DoneText = own
""")
check("a killed row: the place, the attempts and «убит»; a longer status takes the attempts, then the place", R.eval("short") == "icon boss diff mount place n status" and not R.eval("hole")
      and R.eval("middle") == "icon boss diff mount place status" and R.eval("long") == "icon boss diff mount status" and not R.eval("middle_hole"), [R.eval(x) for x in ("short", "middle", "long", "hole", "middle_hole")])

# «Журнал»: a world boss and a mark by hand have no place in the record - the list knows it, in any language
R.execute("""
local db = n.GetDB()
n.AddManual("Ша Злости") settle()
local base = db.kills[#db.kills]
function where(lang, boss, kind)
  n.SetLanguage(lang) settle()
  local rec = { id = "W-look", char = "Эйра", charKey = "x", kind = kind, boss = boss, time = time() }
  db.kills[#db.kills + 1] = rec
  local text = ui.private.JournalView(db).list[1].values.where
  db.kills[#db.kills] = nil
  return (text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""))
end
manual = where("ruRU", base.boss, base.kind)
""")
got = [R.eval("where('%s', '%s', '%s')" % x) for x in (("ruRU", "Ша Злости", "world"), ("deDE", "Sha of Anger", "world"), ("deDE", "Ша Злости", "manual"), ("enUS", "Никому не известный", "world"))]
check("the log knows where a world boss lives, whatever the language, and does not guess", R.eval("manual") == got[0] == "Вершина Кунь-Лай" and got[1] == got[2] == "Kun-Lai-Gipfel" and got[3] == "-", (R.eval("manual"), got))
R.execute("n.SetLanguage('ruRU') settle()")

# the built-in list in six languages: what a mount of the saddle was the reward for is told by the list, not by the translation
bad = {}
for lang in ("ruRU", "enUS", "deDE", "frFR", "esES", "ptBR"):
    R.execute("n.SetLanguage('%s') settle() S.folds = nil" % lang)
    new, past = str(R.eval("n.L.ach_saddle_new")), str(R.eval("n.L.ach_saddle_was")).split("%s")[0]
    got = [plain(e["values"].was) for e in R.eval("ui.private.AchievementsView(n.GetAchievementRows()).list").values() if e["values"] and e.inner]
    if [sum(x == new for x in got), sum(x.startswith(past) and "/" not in x for x in got), len(got)] != [6, 16, 22]:
        bad[lang] = got
check("the saddle in six languages: 16 mounts of past seasons, 6 new colours", not bad, bad)
env.checks += env2.checks
error = L.eval("n.lastError and n.lastError.text") or R.eval("n.lastError and n.lastError.text")
check("no errors on the way", not error, error)
env.finish()
