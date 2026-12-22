"""What a player does by mistake can be taken back, and the addon says what really happened (3.2.0, the UX pass)."""
import re

from addon_env import start
from window_helpers import Window, plain

env = start(with_sheet=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("function MSS_NS.UsesListWords() return true end")
left = lambda: ns.GetRemaining().left
said = 0


def chat():
    global said
    text = env.chat()
    new, said = text[said:], len(text)
    return plain(new)


chat()
start_left = left()
ns.AddManual("Король-лич")
check("a mark that fits: one word about it, one boss fewer", left() == start_left - 1 and "нет:" not in chat(), left())
ns.SetLanguage("deDE")
ns.AddManual("Sha des Zorns")
check("…the name the German window shows fits too", left() == start_left - 2 and "keinen solchen" not in chat(), left())
ns.SetLanguage("ruRU")
n = L.eval("(function() for _,m in ipairs(MSS_NS.GetAttemptsList()) do if m.id==473 then return m.n end end end)()")
ns.AddManual("Кароль-лич")
check("a typo: said at once, and how to remove it", left() == start_left - 2 and "такого босса нет" in chat())

w = Window(env)
ns.UI.SelectTab(4)
g.RunTimers()
rows = [f for f in w.pool(22) if f.elem.forget is not None]
check("«Log»: every manual mark can be taken back", len(rows) == 3 and "убрать" in str(rows[0].elem.tip[2]), len(rows))
L.execute("""
MENU = {}
MenuUtil = { CreateContextMenu = function(_, fn) fn(nil, { CreateTitle = function() end,
  CreateButton = function(_, text, click) MENU[#MENU+1] = { text = text, click = click } end }) end }
""")


def take_back(boss):
    row = [f for f in w.pool(22) if f.elem.forget is not None and str(f.elem.forget.boss) == boss][0]
    g.MENU = L.table()
    row._scripts.OnClick(row, "RightButton")
    g.MENU[1].click()
    g.RunTimers()


take_back("Ша Злости")
now = L.eval("(function() for _,m in ipairs(MSS_NS.GetAttemptsList()) do if m.id==473 then return m.n end end end)()")
check("right click takes the mark back: the boss is to kill again, its attempt is gone", left() == start_left - 1 and now == n - 1, (left(), n, now))
take_back("Кароль-лич")
check("…the others stay", len(g.MountSheetSyncDB.kills) == 1 and left() == start_left - 1)

L.execute("""table.insert(MountSheetSyncDB.kills, 1, {id="old",time=time()-15*86400,weekEnd=1,kind="raid",boss="x",char="Эйра",
  charKey=MSS_NS.GetPlayer().key})
MSS_NS.Journal.Rebuild()""") if ns.Journal.Rebuild else L.execute("""MSS_NS.Journal.Add({id="old",time=time()-15*86400,weekEnd=1,
  kind="raid",boss="x",char="Эйра",charKey=MSS_NS.GetPlayer().key})""")
before = left()
ns.ClearLog()
check("«Clear log»: the old goes, this week stays, and so does the list", left() == before and [str(k["boss"]) for k in g.MountSheetSyncDB.kills.values()] == ["Король-лич"])
check("…and it says so", "старых записей: 1" in chat())

ns.UI.SelectTab(1)
g.RunTimers()
rows = [plain(r) for r in w.shown_rows()]
check("without the program: no date of a list nobody sends", re.match(r"Осталось \d+ из \d+ - до сброса", rows[0]), rows[0])
check("…and a killed boss waits for nothing", not any("ждёт" in r for r in rows) and any(r.endswith("| убит") for r in rows))
g.Advance(8 * 86400)
g.MOCK.untilReset = 86400
ns.OnChange()
g.RunTimers()
check("…nor for a reset", not any("не было сброса" in plain(r) for r in w.shown_rows()))

# a heroic dungeon killed yesterday and again today: today's save is a new kill
L.execute("""
C_DateAndTime.GetSecondsUntilDailyReset = function() return 3600 end
MSS_NS.Journal.Add({id="mon",time=time()-86400,weekEnd=MSS_NS.WeekEnd(),kind="party",difficultyID=2,boss="Анзу",char="Эйра",charKey=MSS_NS.GetPlayer().key})
GetNumSavedInstances = function() return 1 end
GetSavedInstanceInfo = function() return "Сетеккские залы",1,3600,2,true,false,0,false,5,"Героический",1,1,false,556 end
GetSavedInstanceEncounterInfo = function() return "Анзу",0,true end
function anzu() local n=0 for _,k in ipairs(MountSheetSyncDB.kills) do if k.boss=="Анзу" then n=n+1 end end return n end
Fire("UPDATE_INSTANCE_INFO") RunTimers()
""")
check("a heroic boss saved today, killed yesterday too: two kills", g.anzu() == 2, g.anzu())
L.execute('Fire("UPDATE_INSTANCE_INFO") RunTimers()')
check("…the same save read again adds nothing", g.anzu() == 2, g.anzu())

# every row the window shows can be marked by the very name it shows
bad = []
for code in ("enUS", "deDE", "esES", "frFR", "ptBR", "ruRU"):
    ns.SetLanguage(code)
    for item in {str(i.boss): i for i in ns.CATALOG["items"].values() if i.names is not None and len(list(i.names.values())) and i.src != "reward"}.values():
        shown = str(ns.Shown(item, "boss"))
        g.MountSheetSyncDB.kills = L.table()
        if not ns.AddManual(shown) or not L.eval("function(it) local M=MSS_NS.Match local r=MountSheetSyncDB.kills[1] return M.Fits(it,r,M.RecordName(r),{}) end")(item):
            bad.append((code, shown))
check("every boss of the catalog, by the name shown in each of six languages", not bad, (len(bad), bad[:12]))
env.finish()
