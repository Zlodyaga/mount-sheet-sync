"""3.3.0, one language of the window: gold and bold is a section, a grey row with an arrow at its end is what the section also has but does not
need now; one red button on a page at most and only when there is something to do; mounts are purple, characters have the colour of their class;
no loose lines between the rows of a table."""
import re

from addon_env import start
from window_helpers import Window, plain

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
most = {}
for tab in range(1, 8):
    L.execute("ui.SelectTab(%d) settle()" % tab)
    most[tab] = [x for x in L.eval("red()").split(", ") if x]
check("at most one red button on every tab; a plan without a route has nothing to start", all(len(v) <= 1 for v in most.values()) and most[6] == [], most)
L.execute("n.GetDB().plan.finish = nil ui.SelectTab(4) settle()")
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

# several mounts for one and the same thing: what they share is written once
L.execute("""
function reward(name, mount, diff) return { kind = "raid", boss = name, mount = mount, diff = diff, src = "reward" } end
rows = { reward("Седло", "Первый", "Рейтинг 3600"), reward("Седло", "Второй", "Рейтинг 3600"), reward("Седло", "Третий", "Рейтинг 3600"), reward("Слава", "Четвёртый", "Все") }
MountSheetSyncSheet.rewards = rows
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
""")
shared = [(plain(e["values"].boss), plain(e["values"].cond), plain(e["values"].mount)) for e in L.eval("ui.private.AchievementsView(n.GetAchievementRows()).list").values() if e["values"] and not e.fold]
check("achievements: the name and the condition of several mounts in a row are written once, every mount has its row",
      len(shared) == 4 and sorted(x[2] for x in shared) == ["Второй", "Первый", "Третий", "Четвёртый"] and sum(bool(x[0]) for x in shared) == 2 and all(bool(x[0]) == bool(x[1]) for x in shared), shared)

# --- colours and rows
L.execute("""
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
env.checks += env2.checks
error = L.eval("n.lastError and n.lastError.text") or R.eval("n.lastError and n.lastError.text")
check("no errors on the way", not error, error)
env.finish()
