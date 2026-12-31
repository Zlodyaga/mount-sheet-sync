"""Journal replay, statistics and history in isolated Lua clients."""
from addon_env import start

setup = """
s=MSS_NS d=MountSheetSyncDB h=s.History a=d.standalone p=s.GetPlayer()
c=d.chars[p.name..'-'..p.realm]
for _,v in ipairs(MountSheetSyncSheet.mounts) do
  if v.id==473 then m=v elseif v.id==183 then raid=v end
end
function scan() Fire('UPDATE_INSTANCE_INFO') RunTimers() end
function fill(n)
  for i=1,n do s.Journal.Add({id='x'..i,boss='X',char='Y',kind='plan',time=time()}) end
end
function world()
  GetNumSavedWorldBosses=function() return 1 end
  GetSavedWorldBossInfo=function() return m.boss,123,10000 end
  scan()
end
function instance()
  GetNumSavedInstances=function() return 1 end
  GetSavedInstanceInfo=function() return 'Крепость Бурь',1,10000,4,true,false,nil,true,nil,'25',1 end
  GetSavedInstanceEncounterInfo=function() return raid.boss,nil,true end
  scan()
end
function stats()
  c.stats={[1088]=17}
  s.BuildStandalone()
end
function program(row)
  row.n=0
  t={chars={},mounts={row},generated=time(),seen={}}
  MountSheetSyncSheet=t s.StartMode()
end
function kill(id)
  s.Journal.Add({id=id,kind='world',boss=m.boss,char=p.name,charKey=p.key,time=time(),difficultyID=0})
end
function event()
  MOCK.inst={name='Крепость Бурь',type='raid',diff=4,id=1}
  Fire('ENCOUNTER_END',raid.e[1],raid.boss,4,25,1)
  old=d.kills[1].id
  assert(old:match('^K%-'))
end
"""
failed = []


def case(label, code, expected):
    value = start(with_sheet=False).L.execute(setup + code)
    print(label, value)
    if value != expected:
        failed.append(label)


case("A1 retention", "world() fill(401) local n=s.CountThisWeek() world() return n,a.attempts[473],h.Summary().kills", (1, 1, 1))
case("A1 clear", "event() s.ClearLog() s.BuildStandalone() instance() return d.kills[1].id==old,s.CountThisWeek(),a.attempts[183],h.Summary().kills", (True, 1, 1, 1))
case("A1 program", """program(raid) event() t.seen[old]=true raid.n=1 s.ClearLog() instance()
return d.kills[1].id==old,s.CountThisWeek(),s.CountNow(raid,t,d.kills,s.Match.KnownIds(t)),h.Summary().kills""", (True, 1, 1, 1))
case("A2 before", "stats() instance() return a.attempts[183]", 17)
case("A2 after", "instance() stats() return a.attempts[183]", 17)
case("A2 missing", "instance() return a.attempts[183]", 1)
case("A2 stats wait for the scan", "stats() return a.attempts[183] or 0", 0)
case("A2 no stats row", "stats() world() return a.attempts[473]", 1)
case("A2 hidden", "scan() stats() Fire('BOSS_KILL',123,nil) instance() return a.attempts[183]", 18)
case("A2 alt", "scan() stats() d.chars.Alt={stats={[1088]=9}} s.BuildStandalone() return a.attempts[183]", 26)
case("A2 edited", "scan() s.SetAttempts(raid,3) stats() return a.attempts[183]", 3)
case("A3 manual", "fill(400) s.AddManual('One') s.AddManual('Two') return d.kills[#d.kills].boss,h.Summary().kills", ("Two", 2))
case("A3 plan", "fill(400) s.AddPlan(raid,'row',false) return s.AddPlan(raid,'row',true)", True)
case("A4 order", "program(m) kill('before') s.SetAttempts(m,10) kill('after') return s.CountNow(m,t,d.kills,s.Match.KnownIds(t))", 11)
case("A1 plan order", """program(m) world() s.SetAttempts(m,10) s.ClearLog() world()
return s.CountNow(m,t,d.kills,s.Match.KnownIds(t)),h.Summary().kills""", (10, 1))
case("A1 next week", """world() MOCK.now=MOCK.now+7*86400 world() return a.attempts[473],h.Summary().kills,s.CountThisWeek()""", (2, 2, 1))
case("A2 alt killed before login", """scan() stats() d.standalone.attempts[183]=17
d.chars.Alt={stats={[1088]=9}} s.BuildStandalone() s.BuildStandalone() return a.attempts[183]""", 26)
case("A2 collected keeps its number", """scan() d.collection={ids={183}} a.attempts[183]=5 stats() return a.attempts[183]""", 5)
case("A5 run", """local w=s.WeekEnd()
s.WeekEnd=function() end d.history=nil d.runs={['1']={{start=time(),secs=600,char=p.name,kills=1}}}
h.Init(d) s.WeekEnd=function() return w end
s.AddManual('X') s.AddManual('Y') s.DeleteRun(1,1)
return h.Summary(w).runs,h.Summary(w).secs""", (0, 0))
case("A6 migration", """d.kills={}
for _,id in ipairs({473,473,99999999}) do
  table.insert(d.kills,{id='C'..#d.kills,kind='mount',char=p.name,charKey=p.key,time=time(),mountID=id,boss=m.boss})
end
d.history=nil s.Journal.Attach(d) s.ClearLog()
return h.Summary().drops,d.drops and d.drops['473']~=nil""", (1, True))
# Lua 5.1 cannot trap equality with nil. Check guard order in the source.
from pathlib import Path
root = Path(__file__).resolve().parents[2]
tooltip = (root / "Tooltip.lua").read_text(encoding="utf8")
core = (root / "MountSheetSync.lua").read_text(encoding="utf8")
for label, unsafe in [
    ("class", "class == nil" in tooltip),
    ("guid", "v == nil or Secret(v)" in tooltip),
    ("name", "value == nil or issecretvalue(value)" in core),
]:
    if unsafe:
        failed.append(label)
assert not failed, failed
