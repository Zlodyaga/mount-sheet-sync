"""«Показать» (db.hideKinds): what is hidden is said where the player looks for it - in the list, the grid and the Plan - and one
click brings it back. The rows are only hidden: a mark by hand, the lockouts for Group and the counters still know them."""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
ns,ui=MSS_NS,MSS_NS.UI
ui.Toggle() RunTimers()
S,l=ui.state,ui.private.L
function open(view)
  S.selectedChar=view=="grid" and ui.private.ALL_CHARS or nil
  ui.SelectTab(view=="plan" and 6 or 1)
  for i=1,60 do RunTimers() end
end
function rows() local out={} S.listBox:ForEachFrame(function(b) if b.elem then out[#out+1]=b.elem end end) return out end
function first() return rows()[1] end
function kinds(kind)   -- rows of this kind in the open list
  local n=0
  for _,e in ipairs(rows()) do
    local it=e.gridItem or e.entry and e.entry.item
    if it and it.kind==kind then n=n+1 end
  end
  return n
end
function row(e)   -- the frame that shows it
  local f
  S.listBox:ForEachFrame(function(b) if b.elem==e then f=b end end)
  return f
end
""")
for view in ("left", "grid"):
    L.execute("open('%s') was=kinds('raid')" % view)
    check(view + ": nothing hidden - no line, every button is gold", L.eval("was>0 and not first().showHidden and S.hideBar:IsShown()"), L.eval("was"))
    L.execute("raid=nil for _,b in ipairs(S.hideButtons) do if b.kind=='raid' then raid=b end end raid:GetScript('OnClick')(raid)")
    check(view + ": raids hidden - the first line says so", L.eval("kinds('raid')") == 0 and L.eval("first().showHidden==true and first().text:find('Рейды',1,true)~=nil"), L.eval("first().text"))
    check(view + ": the button is still there", L.eval("S.hideBar:IsShown() and S.hideLabel:GetText()") == "Показать:")
    L.execute("f=row(first()) f:GetScript('OnClick')(f,'LeftButton') RunTimers()")
    check(view + ": a click on the line brings everything back", L.eval("kinds('raid')==was and not first().showHidden and ns.HiddenText()==nil"))

L.execute("ns.ToggleHidden('raid') open('plan')")
check("the Plan says it too", L.eval("S.planView.list[1].showHidden") is True)
L.execute("f=row(S.planView.list[1]) f:GetScript('OnClick')(f,'LeftButton') for i=1,60 do RunTimers() end")
check("...and is made again at once", L.eval("ns.HiddenText()==nil and S.planView~=nil and not S.planView.list[1].showHidden"))

L.execute("ns.ToggleHidden('raid') ns.GetDB().showOff=true open('left')")
L.execute("local r=ns.GetRemaining() for _,e in ipairs(r.skipped) do if e.item.kind=='raid' and not e.done then item=item or e.item end end")
L.execute("ns.PlanNotFarmed=nil open('grid')")
check("«nobody farms it» does not bring hidden raids into the grid", L.eval("kinds('raid')") == 0)
before = len(env.chat())
L.execute("ns.AddManual(ns.Shown(item,'boss'))")
said = env.chat()[before:]
check("a mark by hand of a hidden boss is not called unknown", len(said) > 0 and not any(str(L.eval("l.manual_nomatch")) in t for t in said), said)
check("...and it is counted once it is shown", L.eval("""(function() ns.ShowHidden()
  for _,e in ipairs(ns.GetRemaining().items) do if e.item==item then return e.done or e.killed~=nil end end end)()"""))

# Group is for searching: what is hidden from Left stays there, together with its lockouts
L.execute("""
db=ns.GetDB()
db.journal={instances={{id=9001,map=777,name="Raid",currentRaid=true}},encounters={}}
ns.AccessCheck=function() end
local id
for _,m in ipairs(ns.CATALOG.items) do if m.kind=="raid" and m.id then id=m.id break end end
boss={kind="raid",boss="B",mount="M",id=id,im=777,sep=true,d={14,15,16},place="Raid"}
C_MountJournal=nil
db.collection={ids={},mounts={}}
c={who={key="x"},current=true,name="X",r={state="ok",items={},skipped={{item=boss}},off={}}}
function mythic() local n=0 for _,v in ipairs(ns.GroupGoals(c)) do if v.m==boss then n=n+1 end end return n end
offered=mythic()
c.r.skipped[1].killed={M=true}
""")
check("Group: a hidden raid is still offered", L.eval("offered") == 1, L.eval("offered"))
check("...but not once it is done on mythic", L.eval("mythic()") == 0)
L.execute("ns.ToggleHidden('raid') ns.ToggleHidden('dungeon') ns.ToggleHidden('world') ns.ToggleHidden('rare') open('left')")
check("everything hidden: the line alone, no «all done»", L.eval("first().showHidden and (#rows()==1 or #rows()==2 and ns.RemainingNote(ns.GetRemaining())~=nil)") is True, [L.eval("rows()[%d].text" % i) for i in range(1, L.eval("#rows()") + 1)])
check("messages with the count say what is missing from it", "Рейды" in str(L.eval("ns.HiddenNote()")))
env.finish()
