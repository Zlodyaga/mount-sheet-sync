"""Exercise the same Lua files and window as a live login."""
from addon_env import start
from window_helpers import Window

env = start(with_sheet=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
function find(rows, id)
  for _, row in ipairs(rows) do if (row.item or row).id == id then return row end end
end
data = MountSheetSyncSheet
me = s.GetPlayer()
""")
check("auto without companion", ns.standalone and ns.GetRemaining().state == "ok")
check("all character sheets", len(ns.GetAllRemaining()) == 2 and len(g.data.mounts) > 100)
check("rewards", len(ns.GetAchievementRows()) > 60)
w = Window(env)
check("window", w.win._shown and len(w.shown_rows()) > 0)
L.execute("""
item = find(data.mounts, 473)
s.Journal.Add({id="kill", kind="world", char=me.name, charKey=me.key, time=time(),
  weekEnd=s.WeekEnd(), boss=item.boss, difficultyID=0})
""")
check("weekly kill", L.eval("find(s.GetRemaining().items, 473).done"))
check("attempt folded once", L.eval("data.seen.kill and db.standalone.attempts[473] == 1"))
check("program still needs record", ns.JournalState()[1] == 1)
L.execute("s.BuildStandalone(); db.kills[1].time=time()-50*86400; db.kills[1].weekEnd=0; db.week=nil; s.Journal.Attach(db); assert(#db.kills==0); s.BuildStandalone()")
check("after pruning", L.eval("not MountSheetSyncSheet.seen.kill and db.standalone.attempts[473] == 1"))
L.execute("""
for _, m in ipairs(s.CATALOG.mounts) do if m.stats then stat=m break end end
c = db.chars[me.name .. "-" .. me.realm]
c.stats = {[stat.stats[1]]=17}
Fire("UPDATE_INSTANCE_INFO") RunTimers()
s.BuildStandalone()
c.stats[stat.stats[1]]=23
s.BuildStandalone()
""")
check("statistics raise the count, as the program does", L.eval("db.standalone.attempts[stat.id] == 23"))
L.execute("""
r = find(s.GetRemaining().items,168).item
s.AddPlan(r, "row", false)
db.notFarmed = {}
s.BuildStandalone()
""")
check("persistent off", L.eval("find(s.GetRemaining().off,168) ~= nil"))
L.execute("""
db.collection = {ids={286,473}}
c.faction="Alliance"
table.insert(s.CATALOG.items,{id=99999,kind="raid",faction="Horde",mount="Test",boss="Test"})
s.BuildStandalone()
""")
check("faction and twin", L.eval("not find(s.GetRemaining().items,99999) and not find(s.GetRemaining().items,287)"))
check("collection and drops", L.eval("not find(MountSheetSyncSheet.mounts,473) and find(MountSheetSyncSheet.had,473) ~= nil"))
L.execute("""
db.drops = {["473"]={time=123, char=me.name, n=5}}
s.SetAttempts(item, 21)
assert(find(s.GetDrops(),473).time==123)
for _, m in ipairs(MountSheetSyncSheet.mounts) do
  if m.id==247 and m.kind=="raid" then s.SetAttempts(m,11) end
end
s.BuildStandalone()
assert(db.standalone.attempts[247]==11 and db.standalone.attempts["247/dungeon"]==0)
item.n=7
MountSheetSyncSheet={generated=time(), chars={}, mounts={item}, seen={}, known=data.known}
s.StartMode()
""")
check("comparison", L.eval("not s.standalone and s.differences[1].ours==21 and s.differences[1].theirs==7"))
L.execute("s.DeferCounts()")
check("defer keeps comparison active", L.eval("db.standalone.active and not db.attemptEdits"))
L.execute("s.StartMode(); s.ResolveAll(true)")
check("absolute edit sent", L.eval("db.kills[#db.kills].n==21 and next(db.attemptEdits)~=nil"))
L.execute('db.mode="local"; s.StartMode()')
check("pending edit retained", L.eval("db.standalone.attempts[473]==21"))
L.execute("""
db.mode="auto"
MountSheetSyncSheet={generated=time(), chars={}, mounts={item}, seen={}}
db.attemptEdits=nil
s.StartMode()
s.ResolveCount(false)
db.mode="local"
s.StartMode()
""")
check("choose companion value", L.eval("db.standalone.attempts[473]==7"))
check("alt after the reset keeps a plain name", L.eval("s.GetAllRemaining()[2].name:find('(?)',1,true) == nil"))
L.execute("""
s.AddPlan(r,"row",false)
Advance(61*86400)
s.Journal.Attach(db)
db.mode="program"
MountSheetSyncSheet={generated=time(), chars={{name=me.name,keys={s.Norm(me.name)},items={r}}},
  mounts={},seen={}}
s.StartMode()
""")
check("expired plan reissued", L.eval("db.kills[1] and db.kills[1].kind=='plan' and db.kills[1].time==time()"))
# two namesakes, one short name in the sheet: "not farming" goes to one of them - the character that is played
L.execute("""
db.mode="auto" db.kills={} s.Journal.Attach(db)
db.chars.twin={name=me.name, realm="Another", guid="TWIN"}
db.standalone.active=nil db.standalone.off={}
MountSheetSyncSheet={generated=time(), chars={{name=me.name,keys={s.Norm(me.name)},items={},off={r}}}, mounts={}, seen={}}
s.StartMode()
""")
check("a namesake on another realm does not take over the list of the other", L.eval("next(db.standalone.off[me.key] or {})~=nil and not next(db.standalone.off.TWIN or {})"))
stress = start(with_sheet=False)
L = stress.L
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
for _, m in ipairs(MountSheetSyncSheet.mounts) do
  if m.id == 473 then boss = m end
  if m.stats then stat = m end
end
function kill(i)
  return {id="k"..i, kind="world", char=s.GetPlayer().name, time=time(), boss=boss.boss, difficultyID=0}
end
for day=1,30 do
  Advance(86400)
  for i=1,100 do assert(s.Journal.Add(kill(day*100+i))) end
end
s.BuildStandalone()
""")
check("3000 kills retained in counters", L.eval("#db.kills==400 and not db.journalLost and db.standalone.attempts[473]==3000"))
check("auto diagnostics", L.eval("s.ModeDetails():find('400') and s.ModeDetails():find(s.L.mode_reason,1,true)"))
L.execute("""
db.kills={}
s.Journal.Attach(db)
boss.n, stat.n = 3000, 0
sheet={generated=time(), chars={}, mounts={boss,stat}, seen={}, known=s.CATALOG.known}
MountSheetSyncSheet=sheet
s.StartMode()
assert(not s.standalone)
for _, c in pairs(db.chars) do c.stats={[stat.stats[1]]=19} end
Advance(604800)
MOCK.untilReset=300000
s.StartMode()
assert(s.standalone)
s.Journal.Add(kill(1))
s.Journal.Add(kill(2))
sheet.generated, sheet.seen.k1, boss.n = time(), true, 3001
MountSheetSyncSheet=sheet
s.StartMode()
""")
check("one week offline, one kill synced and one pending", L.eval("not s.standalone and #s.differences==0 and not db.standalone.active"))
L.execute("""
db.mode="local"
s.StartMode()
s.SetAttempts(boss, 3010)
db.mode="auto"
MountSheetSyncSheet=sheet
s.StartMode()
s.DeferCounts()
s.Journal.Add(kill(3))
s.StartMode()
""")
check("deferred counts advance together", L.eval("#s.differences==1 and s.differences[1].ours==3011 and s.differences[1].theirs==3003"))
L.execute("""
s.ResolveAll(false)
db.mode="local"
s.StartMode()
for i=4,2001 do table.insert(db.kills, kill(i)) end
s.FoldLocal()
Advance(50*86400)
s.Journal.Attach(db)
""")
check("returning program backlog bounded", L.eval("#db.kills==2000 and not db.journalLost"))
L.execute("table.insert(db.kills, kill(2002)); s.FoldLocal(); s.Journal.Attach(db)")
check("overflow counted", L.eval("#db.kills==2000 and db.journalLost.n==1"))
L.execute("""
sheet.generated=time()
db.mode="auto"
MountSheetSyncSheet=sheet
db.standalone.attempts[473]=42
local previous=s.History.Summary().kills
db.standalone.attempts[stat.id]=18
s.StartMode()
assert(#s.differences==2)
s.ResolveAll(true)
assert(s.History.Summary().kills==previous)
""")
check("bulk sends both edits", L.eval("not db.standalone.active and db.kills[#db.kills].n==42 and db.kills[#db.kills-1].n==18"))
roster = start(with_sheet=False)
Window(roster)
L = roster.L
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
s.UI.ShowRoster()
key = s.RememberCharacter()
frame = MountSheetSyncRoster
function click(box, value)
  box:SetChecked(value)
  box._scripts.OnClick(box)
end
for _, row in ipairs(frame.rows) do
  if row:IsShown() and row.key == key then mine = row end
end
click(mine, false)
s.RememberCharacter()
s.StartMode()
""")
check("hidden after login", L.eval("db.chars[key] and db.standalone.skipped[key] and #s.GetAllRemaining()==1"))
L.execute("""
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == 473 then boss = m end end
s.Journal.Add({id="hidden", kind="world", char=MOCK.name, charKey=s.GetPlayer().key,
  time=time(), boss=boss.boss, difficultyID=0})
""")
check("hidden character counts", L.eval("db.standalone.attempts[473]==1"))
L.execute("click(mine,true); s.StartMode()")
check("restore character", L.eval("#s.GetAllRemaining()==2 and not db.standalone.skipped[key]"))
L.execute("""
click(frame.auto,false)
MOCK.name, MOCK.guid = "Newcomer", "Player-1602-0ABCDEF9"
new=s.RememberCharacter()
s.StartMode()
click(frame.auto,true)
s.StartMode()
""")
check("new stays excluded", L.eval("db.standalone.skipped[new]=='auto' and #s.GetAllRemaining()==2"))
L.execute("""
db.mode="program"
local function row() return {kind="raid", boss="X", mount="Y", id=1} end
sheet={chars={{name="Newcomer",keys={"newcomer"},items={row()}},{name="Чужой",keys={"чужой"},items={row()}},
  {name=db.chars[key].name,keys={s.Norm(db.chars[key].name)},items={row()}}}, mounts={}, generated=time()}
MountSheetSyncSheet=sheet
s.StartMode()
function names() local t={} for _,c in ipairs(s.GetAllRemaining()) do t[c.name]=c end return t end
""")
check("program: left out without it by itself, not by the player - shown", L.eval("names().Newcomer~=nil and #s.GetAllRemaining()==3"))
L.execute("db.standalone.skipped[new]=true s.rev=s.rev+1")
check("program: what the player unticked without it stays out", L.eval("names().Newcomer==nil and names()['Чужой']~=nil and #s.GetAllRemaining()==2"))
L.execute("""
s.SetListed(new,true)
back=#s.GetAllRemaining()==3
s.UI.ShowRoster()
for _, r in ipairs(frame.rows) do if r:IsShown() and r.key==key then click(r,false) end end
""")
check("program: a tick in the window hides and brings back", L.eval("back and MountSheetSyncSheet==sheet and #sheet.chars==3 and names()[db.chars[key].name]==nil and frame.note:IsShown() and not frame.auto:IsShown()"))
L.execute("SlashCmdList.MOUNTSHEETSYNC('forget Чужой')")
check("program: /mss forget hides a character of another account, the memory of the others stays",
      L.eval("names()['Чужой']==nil and #s.RosterList()==4 and db.chars[key]~=nil") and "Чужой" in roster.chat().split("\n")[-1], roster.chat()[-200:])
L.execute("""
db.chars["Чужой-Мир"]={name="Чужой",realm="Мир",guid="Player-9"}
s.rev=(s.rev or 0)+1
""")
check("...and stays hidden once the player logs in with it", L.eval("names()['Чужой']==nil and db.standalone.skipped['Чужой-Мир']==true"))
L.execute("frame:Hide() SlashCmdList.MOUNTSHEETSYNC('forget')")
check("/mss forget without a name opens the list", L.eval("frame:IsShown()"))
# without the program: the open window follows, a forgotten one comes back at login, a namesake is not the player
solo = start(with_sheet=False)
Window(solo)
L = solo.L
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
mine=s.RememberCharacter()
db.chars[MOCK.name.."-Другой мир"]={name=MOCK.name,realm="Другой мир",guid="Player-77-1",faction="Horde"}
twin=MOCK.name.."-Другой мир"
s.StartMode()
s.UI.ShowRoster()
function shown(key) for i, c in ipairs(s.RosterList()) do if c.key==key then return MountSheetSyncRoster.rows[i]:GetChecked() end end end
before=shown(twin)
s.SetListed(twin,false)
after=shown(twin)
s.SetListed(twin,true)
s.UI.state.planStamp="made"
s.SetListed(mine,false)
replanned=s.UI.state.planStamp~="made"
SlashCmdList.MOUNTSHEETSYNC("forget "..mine)
""")
check("solo: ticks of the open window follow", L.eval("s.standalone and before==true and after==false"))
check("solo: the namesake of a forgotten character is not taken for the player", L.eval("(function() for _,c in ipairs(s.GetAllRemaining()) do if c.current then return false end end return #s.GetAllRemaining()>0 end)()"))
check("solo: the plan is made again without the hidden one", L.eval("replanned"))
L.execute("s.RememberCharacter() s.StartMode()")
check("solo: a forgotten character comes back at login", L.eval("(function() for _,c in ipairs(s.GetAllRemaining()) do if c.current then return c.listKey==mine end end end)()"))
check("solo: no errors", not solo.L.guard.errors() and "ошибка:" not in solo.chat(), solo.L.guard.errors())
env.finish()
