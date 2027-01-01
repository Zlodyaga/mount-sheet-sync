"""The evening's clock of «Plan» (3.3.0): a pause that keeps the time left, and the minutes on the button at the minimap."""
from addon_env import start
from window_helpers import Window, plain

env = start(with_sheet=False, before="""
MountSheetSyncDB.chars = {}
for i, name in ipairs({ "Эйра", "Элтара" }) do
  MountSheetSyncDB.chars[name .. "-Ревущий фьорд"] = { name = name, realm = "Ревущий фьорд", classFile = "MAGE", level = 80,
    guid = i == 1 and MOCK.guid or "Player-1602-0000000" .. i, faction = "Horde", seen = MOCK.now }
end
MountSheetSyncDB.plan = { min = 60, finish = MOCK.now + 1500 }   -- started on another character, 25 minutes ago
""")
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
ns,ui,db=MSS_NS,MSS_NS.UI,MountSheetSyncDB
l,S,P=ui.private.L,ui.state,ui.private
DELAYS={}
do local after=C_Timer.After C_Timer.After=function(t,fn) DELAYS[#DELAYS+1]=t return after(t,fn) end end
function wait(n) for i=1,n or 40 do RunTimers() end end
function press(b) b:GetScript("OnClick")(b,"LeftButton") wait() end
function badge() return S.planBadge and S.planBadge:IsShown() and S.planBadge.text:GetText() or "" end
function color() local c=S.planBadge.text._color return string.format("%.2f %.2f %.2f",c[1],c[2],c[3]) end
function tip() TIPLINES={} local t={AddLine=function(_,x) TIPLINES[#TIPLINES+1]=x end} P.FillBrokerTooltip(t) return table.concat(TIPLINES,"\\n") end
function look() return (S.planGo:IsShown() and S.planGo:GetText() or "-").."/"..(S.planHold:IsShown() and S.planHold:GetText() or "-").."/"..(S.planUntil:IsShown() and S.planUntil:GetText() or "") end
function budget() local n for _,e in ipairs(S.planView.list) do if e.plan and not e.out then n=(n or 0)+1 end end return n end
function clock(at) return date("%H:%M",at) end
""")
check("logged in on another character: the minutes are on the button before the window was ever opened", L.eval("badge()") == "25" and L.eval("MountSheetSyncFrame") is None, L.eval("badge()"))
check("the tooltip of the button says when it ends", L.eval("tip():find(string.format(l.tip_plan_left,25,clock(db.plan.finish)),1,true)~=nil"), L.eval("tip()"))
w = Window(env)
L.execute("ui.SelectTab(6) wait()")
check("the window: «Stop», «Pause», until when", L.eval("look()") == "Остановить/Пауза/До " + L.eval("clock(db.plan.finish)"), L.eval("look()"))

# ---------------------------------------------------------------- the number follows the clock by itself
L.execute("DELAYS={} ui.PlanBadge() d1=DELAYS[1] Advance(1500-1439) DELAYS={} ui.PlanBadge() d2,n2=DELAYS[1],badge() Advance(1439-601) ui.PlanBadge() n3=badge() c3=color()")
check("it wakes when the number changes: a minute apart, sooner when less is left of this one", L.eval("d1") == 60 and L.eval("d2") == 59 and L.eval("n2") == "24" and L.eval("n3") == "11", (L.eval("d1"), L.eval("d2"), L.eval("n2"), L.eval("n3")))
L.execute("DELAYS={} ui.PlanBadge() ui.PlanBadge() first=#DELAYS DELAYS={} RunTimers() RunTimers() second=0 for _,t in ipairs(DELAYS) do if t>0 then second=second+1 end end")
check("one timer at a time, whoever asks", L.eval("first") == 2 and L.eval("second") <= 2, (L.eval("first"), L.eval("second")))
L.execute("Advance(601-300) ui.PlanBadge() n5,c5=badge(),color() Advance(300) ui.PlanBadge() n0,c0,t0=badge(),color(),tip() ui.PlanCheck() wait() over=look() back=db.plan.finish")
check("the last five minutes in orange, then a red nought with its words in the tooltip", L.eval("n5") == "5" and L.eval("n0") == "0" and len({L.eval("c3"), L.eval("c5"), L.eval("c0")}) == 3
      and "время вышло" in L.eval("t0"), (L.eval("n5"), L.eval("n0"), L.eval("c3"), L.eval("c5"), L.eval("c0")))
check("…nothing to pause any more", L.eval("over").startswith("Остановить/-/"), L.eval("over"))
L.execute("DELAYS={} ui.PlanBadge() d=DELAYS[1] Advance(d) ui.PlanBadge()")
check("…forgotten half an hour after the end, and the number with it", 1790 <= L.eval("d") <= 1800 and L.eval("badge()") == "" and L.eval("db.plan.finish") is None, (L.eval("d"), L.eval("badge()")))
L.execute("DELAYS={} ui.PlanBadge() idle=#DELAYS")
check("without a clock nothing wakes", L.eval("idle") == 0)

# ---------------------------------------------------------------- the pause
L.execute("ui.StartPlan() wait() press(S.planChips[3]) press(S.planGo) whole=budget() Advance(1200) press(S.planHold)")
check("«Pause»: 40 of 60 minutes are kept, the end is not", L.eval("db.plan.finish") is None and L.eval("db.plan.rest") == 2400 and L.eval("look()") == "Остановить/Продолжить/Осталось 40 мин", (L.eval("db.plan.rest"), L.eval("look()")))
check("…«Continue» is the red button now", L.eval("S.planGo.quiet") is True and L.eval("S.planHold.quiet") is False and L.eval("S.syncButton.quiet") is True)
L.execute("n,c,t=badge(),color(),tip() DELAYS={} ui.PlanBadge() still=#DELAYS==1 and DELAYS[1] Advance(5000) ui.PlanCheck() wait() later=badge() left=db.plan.rest made=S.planView~=nil and budget()")
check("…the number turns grey and stands, the tooltip says so; it wakes only when the pause is forgotten", L.eval("n") == "40" and L.eval("later") == "40" and 12*3600 - 10 <= (L.eval("still") or 0) <= 12*3600 and L.eval("left") == 2400 and "на паузе: осталось 40 мин" in L.eval("t")
      and L.eval("c") not in (L.eval("c3"), L.eval("c5"), L.eval("c0")), (L.eval("n"), L.eval("later"), L.eval("c"), L.eval("t")))
check("…the plan fits into what is left", L.eval("made") and L.eval("made") <= L.eval("whole"), (L.eval("made"), L.eval("whole")))
L.execute("press(S.planHold)")
check("«Continue»: the same 40 minutes from now", L.eval("db.plan.finish-time()") == 2400 and L.eval("db.plan.rest") is None and L.eval("db.plan.paused") is None and L.eval("badge()") == "40" and L.eval("S.planHold.quiet") is True)
L.execute("press(S.planHold) press(S.planChips[2])")
check("another time on pause: still on pause, all of it is left", L.eval("db.plan.rest") == 1800 and L.eval("db.plan.min") == 30 and L.eval("db.plan.finish") is None, L.eval("db.plan.rest"))
L.execute("press(S.planChips[7])")
check("…«All characters» keeps the pause", L.eval("db.plan.all") is True and L.eval("db.plan.rest") == 1800)
L.execute("ui.PlanMore(10) wait()")
check("…«Add 10 min» adds to what is left", L.eval("db.plan.rest") == 2400 and L.eval("db.plan.min") == 40 and L.eval("badge()") == "40")
L.execute("ui.PlanGo() wait()")
check("a click for directions goes on too, with what was left", L.eval("db.plan.finish-time()") == 2400 and L.eval("db.plan.rest") is None)
L.execute("press(S.planHold) press(S.planGo)")
check("«Stop» on pause forgets it", L.eval("db.plan.rest") is None and L.eval("db.plan.finish") is None and L.eval("badge()") == "" and L.eval("look()").startswith("Начать/-/"), L.eval("look()"))
L.execute("press(S.planGo) press(S.planHold) press(S.planChips[5])")
check("«No limit»: no clock, no pause", L.eval("db.plan.rest") is None and L.eval("db.plan.finish") is None and L.eval("look()") == "-/-/" and L.eval("badge()") == "", L.eval("look()"))
L.execute("press(S.planChips[3]) press(S.planGo) Advance(3570) ui.PlanCheck() ui.StartPlan(true) wait() thin=badge() text=S.planView.list[1].text ui.PlanPause() wait() kept=db.plan.rest grey=badge()")
check("the last minute: «1» on the button, and the plan does not say that the time is over", L.eval("thin") == "1" and "За 1 мин не успеть" in L.eval("text"), (L.eval("thin"), L.eval("text")))
check("…a pause keeps its half a minute too", L.eval("kept") == 30 and L.eval("grey") == "1", (L.eval("kept"), L.eval("grey")))
L.execute("press(S.planHold) Advance(31) ui.PlanCheck() wait() ui.PlanBadge()")
check("…and then both say that it is over", L.eval("badge()") == "0" and "Время вышло" in L.eval("S.planView.list[1].text") and L.eval("S.planHold:IsShown()") is False, (L.eval("badge()"), L.eval("S.planView.list[1].text")))

# the button does what is written on it, even if the clock has been forgotten since it was drawn
L.execute("Advance(1780) ui.StartPlan(true) wait() said=S.planGo:GetText() Advance(30) WAY=nil press(S.planGo)")
check("«Stop» a second after the evening was forgotten: no new hour begins", L.eval("said") == "Остановить" and L.eval("db.plan.finish") is None and L.eval("WAY") is None and L.eval("S.planGo:GetText()") == "Начать", (L.eval("said"), L.eval("db.plan.finish")))
L.execute("press(S.planGo) press(S.planHold) Advance(12*3600-5) ui.StartPlan(true) wait() said=S.planGo:GetText() Advance(6) press(S.planGo)")
check("…the same with a pause", L.eval("said") == "Остановить" and L.eval("db.plan.finish") is None and L.eval("db.plan.rest") is None, (L.eval("said"), L.eval("db.plan.finish")))
L.execute("press(S.planGo) press(S.planHold) was=badge() DELAYS={} ui.PlanBadge() d=DELAYS[1] Advance(d) ui.PlanBadge() gone=badge()")
check("a pause that is forgotten takes its number along", L.eval("was") == "60" and L.eval("gone") == "" and L.eval("db.plan.rest") is None, (L.eval("was"), L.eval("gone")))
L.execute("ui.PlanCheck() wait() said=S.planGo:GetText() press(S.planGo)")
check("…and the open window's button says «Start» again", L.eval("said") == "Начать" and L.eval("db.plan.finish") is not None, L.eval("said"))
L.execute("press(S.planGo) press(S.planGo) press(S.planHold) Advance(11*3600) ui.StartPlan() wait() night=look() Advance(2*3600) ui.StartPlan() wait()")
check("a pause is kept for hours, the next day it is forgotten", L.eval("night").startswith("Остановить/Продолжить/") and L.eval("look()").startswith("Начать/-/") and L.eval("db.plan.rest") is None, (L.eval("night"), L.eval("look()")))

# ---------------------------------------------------------------- pinned stops that do not fit: the missing minutes are right at any moment
L.execute("""
if db.plan.finish or db.plan.rest then press(S.planGo) end
press(S.planChips[3]) press(S.planGo)
for _,e in ipairs(S.planView.list) do if e.stop and not e.out then ui.PlanMark("pin",e.stop.key,true) PIN=e.stop.key break end end wait()
Advance(3600-299) ui.PlanCheck() wait() ui.PlanCheck() wait() early=S.planView.list[2].more
Advance(269) ui.PlanCheck() wait() late=S.planView.list[2].more text=S.planView.list[1].text
ui.StartPlan(true) wait() anew=S.planView.list[2].more
ui.PlanMark("pin",PIN,false) wait() press(S.planGo)
""")
check("five minutes before the end and half a minute before it: the offer to add time follows the clock", L.eval("late") == L.eval("anew") and (L.eval("late") or 0) > (L.eval("early") or 99), (L.eval("early"), L.eval("late"), L.eval("anew"), L.eval("text")))

# ---------------------------------------------------------------- the example of the «?» and a hidden button
L.execute("press(S.planGo) was=db.plan.finish S.help:GetScript('OnClick')(S.help) wait() S.planHold:GetScript('OnClick')(S.planHold) same=db.plan.finish==was ui.TourStop() wait()")
check("the example does not stop the clock", L.eval("same"))
L.execute("ns.ToggleMinimapButton('off') DELAYS={} ui.PlanBadge() hidden=#DELAYS off=MountSheetSyncMinimapButton:IsShown() ns.ToggleMinimapButton('on') on=badge()")
check("a hidden button does not wake", L.eval("hidden") == 0, L.eval("hidden"))
check("the button hidden and back: the number is there", L.eval("off") is False and L.eval("on") == "60", L.eval("on"))
for lang in ("ruRU", "enUS", "deDE", "frFR", "esES", "ptBR"):
    L.execute("ns.SetLanguage('%s') wait() go,hold=S.planGo:GetText(),S.planHold:GetText()" % lang)
    check(lang + ": both buttons and the tooltip are translated", L.eval("go==l.plan_stop and hold==l.plan_pause and tip():find(string.format(l.tip_plan_left,60,clock(db.plan.finish)),1,true)~=nil"), (L.eval("go"), L.eval("hold")))
env.finish()
