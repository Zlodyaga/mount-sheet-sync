"""The search by name above «Left», «All characters» and «Attempts» (UI.Search.lua, 3.3.0): one box for the three, every word, any case, the
names of the addon's language and the English ones; what is folded or hidden from the list is found as well, and nothing of it is remembered."""
from addon_env import start
from window_helpers import Window, plain

env = start(with_sheet=False, before="""
MountSheetSyncDB.chars = {}
for i, name in ipairs({ "Эйра", "Элтара", "Торвин" }) do
  MountSheetSyncDB.chars[name .. "-Ревущий фьорд"] = { name = name, realm = "Ревущий фьорд", classFile = "MAGE", level = i == 3 and 40 or 80,
    guid = i == 1 and MOCK.guid or "Player-1602-0000000" .. i, faction = "Horde", seen = MOCK.now }
end
""")
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
ns,ui,db=MSS_NS,MSS_NS.UI,MountSheetSyncDB
l,S,P=ui.private.L,ui.state,ui.private
function wait(n) for i=1,n or 10 do RunTimers() end end
function typed(text) S.search:SetFocus() S.search:SetText(text) S.search:GetScript("OnTextChanged")(S.search,true) wait() end
function list() return S.listBox._data end
function found() local n=0 for _,e in ipairs(list()) do if e.values and not e.fold then n=n+1 end end return n end
function line(text) for _,e in ipairs(list()) do if e.text and e.text:find(text,1,true) then return e end end end
function clean(text) return (tostring(text):gsub("|c%x%x%x%x%x%x%x%x",""):gsub("|r","")) end
function has(id) local name=ns.Shown(item(id),"mount") for _,e in ipairs(list()) do if e.values and not e.fold and clean(e.values.mount)==name then return true end end return false end
function head() return clean(S.summaryText:GetText() or "") end
function item(id) for _,m in ipairs(ns.CATALOG.items) do if m.id==id then return m end end end
function flat(t) local out={} for k,v in pairs(t) do out[#out+1]=tostring(k).."="..(type(v)=="table" and "{"..flat(v).."}" or tostring(v)) end table.sort(out) return table.concat(out,",") end
""")
w = Window(env)
w.tab(0)
L.execute("S.selectedChar=nil S.shownList=nil ui.Refresh() wait() full=found()")
check("the box: on «Left», to the right of the tabs, with a hint while it is empty",
      L.eval("S.search:IsShown() and S.search.hint:IsShown() and S.search.hint:GetText()==l.gr_search and not S.search.clear:IsShown()") and L.eval("full") > 40, L.eval("full"))
right = L.eval("(function() local out={} for i=1,7 do ui.SelectTab(i) out[i]=S.search:IsShown() and '1' or '0' end ui.SelectTab(1) return table.concat(out) end)()")
check("…and on «Attempts», nowhere else", right == "1010000", right)

# ---------------------------------------------------------------- «Left» of a character
L.execute("saved=flat(db) typed('НЕПОБЕД')")
check("part of a name, any case: one row under its heading, «Found: 1»", L.eval("found()") == 1 and L.eval("has(363)") and L.eval("head()") == "Найдено: 1"
      and len([x for x in w.shown_rows() if "Рейды" in plain(x)]) == 1, w.shown_rows())
check("…the x instead of the hint, the keyboard stays in the box", L.eval("S.search.clear:IsShown() and not S.search.hint:IsShown() and S.search._focus"))
for text, mount, why in (("король лич", 363, "the boss, two words with another sign between them"), ("invincible", 363, "the English name"), ("КОРОНЫ ледян", 363, "the place, words in any order"),
                         ("ониксии логово", 349, "another place"), ("нзот", None, "an apostrophe is not needed"), ("tlpd", 265, "the name all the world uses")):
    L.execute("typed(%r)" % text)
    check("found by: " + why, L.eval("found()") >= 1 and (mount is None or L.eval("has(%d)" % mount)), (text, w.shown_rows()))
L.execute("typed('ё')  a=found() typed('е') b=found() typed('  ') blank=found()")
check("«ё» is «е»; spaces alone are no search", L.eval("a") == L.eval("b") > 0 and L.eval("blank") == L.eval("full") and L.eval("head()") != "Найдено: %d" % L.eval("full"), (L.eval("a"), L.eval("b"), L.eval("blank")))
L.execute("typed('непобедимый ониксия') zero=found()")
rows = [plain(x) for x in w.shown_rows()]
check("every word is needed; nothing found: said so, and where else a mount may be", L.eval("zero") == 0 and rows[0] == "Найдено: 0" and len(rows) == 2
      and rows[1].startswith("Ничего не нашлось.") and "«Выпавшие»" in rows[1] and "«Достижения»" in rows[1], rows)
check("the saved variables are the same: no tick is changed, nothing is kept", L.eval("flat(db)") == L.eval("saved"))

# killed this week, not farmed, too early, hidden: that is what one looks for
L.execute("""
typed("")
Fire("ENCOUNTER_START",1106,"Король-лич",6,25) Fire("ENCOUNTER_END",1106,"Король-лич",6,25,1) wait()
ns.AddPlan(item(69),"row",false,ns.GetRemaining().who) ns.Changed() wait()
S.folds,S.foldRev={},(S.foldRev or 0)+1 ui.Refresh() wait()
plainKilled=line("Убит")~=nil
typed("непобед")
""")
rows = [plain(x) for x in w.shown_rows()]
check("a boss killed this week is found under «Killed this week», open, though there is no such line without the search",
      L.eval("found()") == 1 and L.eval("has(363)") and any(x.startswith(" | ") is False and "1" in x and "бит" in x for x in rows[1:]) and L.eval("plainKilled") is False, rows)
L.execute("typed('ривендер')")
rows = [plain(x) for x in w.shown_rows()]
check("…and one the character does not farm", L.eval("has(69)") and L.eval("found()") == 1, rows)
L.execute("""
for _,e in ipairs(list()) do if e.fold then e.fold() break end end wait()
shut=found() typed("риве") again=found() typed("ривендер") same=found() typed("") wait()
opened=0 for k,v in pairs(S.folds) do if v and not k:find("|",1,true) then opened=opened+1 end end
""")
check("a fold is folded while searching too; another word opens it; the list without the search is as it was", L.eval("shut") == 0 and L.eval("again") == 1 and L.eval("same") == 0 and L.eval("opened") == 0,
      (L.eval("shut"), L.eval("again"), L.eval("same"), L.eval("opened")))
L.execute("ns.ToggleHidden('raid') typed('непобед') hid=found() lost=line(string.format(l.hidden_line,''):sub(1,20))~=nil ns.ToggleHidden('raid') typed('')")
check("the kind is hidden: not found, and the line above says what is hidden", L.eval("hid") == 0 and L.eval("lost"))

# ---------------------------------------------------------------- the grid
L.execute("S.selectedChar=P.ALL_CHARS S.shownList=nil ui.Refresh() wait() gridFull=found() typed('непобед')")
rows = [plain(x) for x in w.shown_rows()]
check("all characters: his row with everybody in it, the legend stays in the head", L.eval("S.gridShown") and L.eval("found()") == 1 and L.eval("has(363)")
      and rows[0].startswith("Найдено: 1") and len(rows[0]) > 20, rows)
L.execute("""
for _,c in ipairs(ns.GetAllRemaining()) do ns.AddPlan(item(349),"row",false,c.who) end ns.Changed() wait()
typed("") nobody=has(349) typed("ониксии") now=has(349) quiet=0 for _,e in ipairs(list()) do if e.quiet then quiet=quiet+1 end end
""")
check("…a mount nobody farms is not in the grid, and is found", L.eval("nobody") is False and L.eval("now") and L.eval("quiet") >= 1)
L.execute("typed('ъъъ')")
rows = [plain(x) for x in w.shown_rows()]
check("…nothing found: said so", len(rows) == 2 and rows[1].startswith("Ничего не нашлось."), rows)
L.execute("typed('')")
check("…without the search the grid is as before, but for that one", L.eval("found()") == L.eval("gridFull") - 1, (L.eval("found()"), L.eval("gridFull")))

# ---------------------------------------------------------------- «Attempts»
w.tab(2)
L.execute("wait() tries=found() typed('ониксии')")
check("«Attempts»: one row and «Mounts: 1»", L.eval("found()") == 1 and L.eval("has(349)") and plain(L.eval("S.attemptsCount:GetText()")) == "Маунтов: 1" and L.eval("tries") > 30,
      (L.eval("found()"), L.eval("S.attemptsCount:GetText()"), L.eval("tries")))
L.execute("ui.FilterAttempts('dungeon') wait() behind=S.emptyText:IsShown() and S.emptyText:GetText() typed('ъъъ') none=S.emptyText:IsShown() and S.emptyText:GetText() ui.FilterAttempts('all') wait()")
check("…behind a button: the button is named; nowhere: the other tabs", "«Все»" in str(L.eval("behind")) and str(L.eval("none")).startswith("Ничего не нашлось."), (L.eval("behind"), L.eval("none")))

# ---------------------------------------------------------------- kept and dropped
L.execute("typed('ониксии') ui.SelectChar(nil) wait()")
check("the same words on the other tab", L.eval("S.search:GetText()") == "ониксии" and L.eval("found()") == 1 and L.eval("has(349)"))
L.execute("ui.SelectTab(5) wait() other=S.search:IsShown() dropped=found() ui.SelectTab(1) wait()")
check("…the tabs without the box are not searched", L.eval("other") is False and L.eval("found()") == 1)
L.execute("S.help:GetScript('OnClick')(S.help) wait() example=found() ui.TourStop() wait()")
check("the example of the «?» is whole, afterwards the search is back", L.eval("example") > 5 and L.eval("found()") == 1, L.eval("example"))
L.execute("S.search:GetScript('OnEnterPressed')(S.search) enter=S.search._focus and true or false rest=found() S.search:GetScript('OnEscapePressed')(S.search) wait()")
check("Enter gives the keyboard back, Esc the whole list", L.eval("enter") is False and L.eval("rest") == 1 and L.eval("S.search:GetText()") == "" and L.eval("found()") > 40 and not L.eval("S.search._focus"))
L.execute("typed('ониксии') S.search.clear:GetScript('OnClick')(S.search.clear) wait() x=found() typed('ониксии') ui.Toggle() ui.Toggle() wait()")
check("so does the x, and closing the window", L.eval("x") > 40 and L.eval("S.search:GetText()") == "" and L.eval("found()") == L.eval("x") and L.eval("S.search.hint:IsShown()"))
L.execute("typed('invincible') ns.SetLanguage('enUS') wait() english=found() hint=S.search.hint:GetText() h=head() ns.SetLanguage('ruRU') wait() typed('')")
check("another language: the words stay, the hint and the head are translated", L.eval("english") == 1 and L.eval("hint") == "Mount, boss or raid" and L.eval("h") == "Found: 1", (L.eval("english"), L.eval("hint"), L.eval("h")))
# only flying mounts are collected: the line counts the found ones
L.execute("""
local real=ns.Wanted ns.Wanted=function(it) return it.id~=349 end ns.MovesText=function() return "Наземные" end ns.rev=ns.rev+1
typed("ониксии") moves=line("Не собираю: 1")~=nil typed("непобед") others=line("Не собираю")
ui.SelectTab(3) wait() typed("ониксии") triesMoves=line("Не собираю: 1")~=nil ui.SelectChar(P.ALL_CHARS) wait() typed("ониксии") gridMoves=line("Не собираю: 1")~=nil typed("непобед") gridOthers=line("Не собираю")
ns.Wanted=real
""")
check("a mount of a kind that is not collected: the line says one is left out, for other words there is none", L.eval("moves") and L.eval("others") is None
      and L.eval("triesMoves") and L.eval("gridMoves") and L.eval("gridOthers") is None, (L.eval("moves"), L.eval("triesMoves"), L.eval("gridMoves")))

# ---------------------------------------------------------------- the same mount by other words (the program's list keeps the words of its table)
L.execute("""
function finds(row, words) return ns.FoundIn(ns.SearchNames(row), ns.Norm(words)) end
old={ id=1471, mount="Месть", boss="Сильвана Ветрокрылая", kind="raid" }
two={} for _,i in ipairs(ns.CATALOG.items) do if i.id==247 then two[#two+1]=i end end
""")
check("a mount the table calls by another name is found by the game's name too, Russian and English", L.eval("finds(old,'месть') and finds(old,'Отмщение') and finds(old,'vengeance')")
      and not L.eval("finds(old,'непобедимый')"), L.eval("ns.SearchNames(old)"))
check("…one that drops from two bosses does not answer for the other boss", L.eval("#two") == 2 and L.eval("finds({ id=247, mount='Синий дракон', boss='Малигос' }, 'Малигос')")
      and not L.eval("finds({ id=247, mount='Синий дракон', boss='Малигос' }, 'силовых линий')"), [L.eval("two[%d].boss" % i) for i in (1, 2)])
check("the French ligature in either case", L.eval("ns.Norm('ŒIL')") == L.eval("ns.Norm('œil')"), (L.eval("ns.Norm('ŒIL')"), L.eval("ns.Norm('œil')")))

# ---------------------------------------------------------------- not in the list because it is not for these characters
L.execute("""
for _,c in pairs(db.chars) do c.faction="Horde" c.covenant=3 end
ns.rev=ns.rev+1 ns.ListTouched() ui.SelectTab(1) ui.SelectChar(nil) wait()
typed("мясокрыл") mine=line("Некролорды") plainNone=line("Ничего не нашлось")
for _,i in ipairs(ns.CATALOG.items) do if i.src~="reward" and not ns.COVENANT_MOUNTS[i.id] and ns.OtherSide(i,ns.GetPlayer().key) then side=i break end end
typed(ns.Shown(side,"boss")) faction=line("здесь его получить некому")
ui.SelectChar(P.ALL_CHARS) wait() typed("мясокрыл") grid=line("Некролорды")
for _,c in pairs(db.chars) do if c.name=="Элтара" then c.covenant=4 end end ns.rev=ns.rev+1 ns.ListTouched() ui.Refresh() wait() one=found()
typed("вжжжух") nothing=line("Ничего не нашлось")
db.collection=type(db.collection)=="table" and db.collection or {} local ids=db.collection.ids db.collection.ids={1449}
for _,c in pairs(db.chars) do c.covenant=3 end ns.rev=ns.rev+1 ns.ListTouched() ui.Refresh() wait() typed("мясокрыл") have=line("Ничего не нашлось")
db.collection.ids=ids ns.rev=ns.rev+1 ns.ListTouched()
ui.SelectChar(nil) typed("") wait()
""")
check("the rare of another covenant: the list names the covenant it takes, and does not send the player to other tabs", L.eval("mine~=nil and mine.text:find('Повелитель трупных мух',1,true)~=nil and plainNone==nil"),
      (L.eval("mine and mine.text"), L.eval("plainNone and plainNone.text")))
check("…of the other faction: nobody here can get it", L.eval("faction~=nil"), L.eval("side and side.mount"))
check("…the same above all characters; with one of that covenant the row is there", L.eval("grid~=nil and one==1 and nothing~=nil"), (L.eval("grid and grid.text"), L.eval("one")))
check("…one that is collected already is on «Dropped», as before", L.eval("have~=nil"))
env.finish()
