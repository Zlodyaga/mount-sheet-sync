"""3.2.4: with the companion's list the addon showed only the characters in it: one that logged in for the first time while the
companion was off, or was removed there and played since, was nowhere to be seen. Now the last change wins, made here or there.

    python3 test_addon_roster.py
"""
from addon_env import start

env = start(with_sheet=False)
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
me = s.GetPlayer()
KEY = me.name.."-"..me.realm
rows = {}
for _, m in ipairs(s.CATALOG.items) do if m.kind=="raid" and m.id and not m.ach and not m.faction and #rows<4 then rows[#rows+1]=m end end
own = setmetatable({boss="Its own word for the boss", y=true}, {__index=rows[4]})   -- the sheet in other words, killed by the other one
for k, v in pairs(rows[4]) do if rawget(own,k)==nil then own[k]=v end end
T = time()
function list(over)
  local l = {generated=T-60, seen={}, mounts={}, chars={{name="Другой", keys={s.Norm("Другой")}, items={rows[1],rows[2],own}, off={rows[3]}}}}
  for k, v in pairs(over or {}) do l[k]=v end
  return l
end
function fresh() db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week, db.mode = {}, nil, nil, nil, nil, "program" end
function login(l) MountSheetSyncSheet=l s.programSheet=nil s.StartMode() s.rev=(s.rev or 0)+1 return shown() end
function shown() local t={} for _,c in ipairs(s.GetAllRemaining()) do t[#t+1]=c.name end table.sort(t) return table.concat(t,",") end
function ticks() local t={} for _,c in ipairs(s.RosterList()) do t[#t+1]=c.name..(s.IsListed(c.key) and "+" or "-") end return table.concat(t,",") end
function get(name) for _,c in ipairs(s.GetAllRemaining()) do if c.name==name then return c end end end
function n(name) local c=get(name) return c and (#c.r.items..'/'..#c.r.off) or '-' end
db.chars = {[KEY]={name=me.name, realm=me.realm, guid=me.key, seen=T, faction="Horde"}}
fresh()
OLD = login(list()) .. "|" .. ticks() .. "|" .. s.GetRemaining().state
""")
me = L.eval("me.name")
check("known for long, not in the companion's list: not shown by itself, but in the window of characters", L.eval("OLD") == "Другой|Другой+,%s-|nochar" % me, L.eval("OLD"))
L.execute("""
TOLD = s.L.left_hidden ~= nil
db.chars[KEY].since = T
NEW = login(list()) .. "|" .. ticks() .. "|" .. s.GetRemaining().state .. "|" .. n(me.name)
GRID = 0
for _, row in ipairs(s.GetSummary()) do if row.item.id==rows[4].id then GRID = GRID+1 end end
""")
check("first login: in the lists at once, with every row farmed", L.eval("NEW") == "Другой,%s|Другой+,%s+|ok|4/0" % (me, me), L.eval("NEW"))
check("…its rows are the companion's own: one row for a boss in the grid, the other one's kill is not taken over", L.eval("GRID") == 1 and L.eval("n(me.name)") == "4/0", L.eval("GRID"))
L.execute("""
s.AddPlan(own, "row", false) s.rev=s.rev+1
MARK = n(me.name) .. "|"
login(list({generated=T+3600})) MARK = MARK .. n(me.name)
IN = list({generated=T+7200}) for _, r in ipairs(db.kills) do IN.seen[r.id]=true end
IN.chars[2] = {name=me.name, keys={s.Norm(me.name)}, items={rows[1],rows[2],rows[3],own}, off={}}
K = #db.kills
TAKEN = login(IN) .. "|" .. n(me.name) .. "|" .. #db.kills-K
s.StartMode() TWICE = #db.kills-K
""")
check("a row switched off stays off after the next login, also when the companion's list is newer than the mark", L.eval("MARK") == "3/1|3/1", L.eval("MARK"))
check("the companion has added the character with every row farmed: the marks go to it, once", L.eval("TAKEN") == "Другой,%s|3/1|1" % me and L.eval("TWICE") == 1, (L.eval("TAKEN"), L.eval("TWICE")))
L.execute("""
fresh()
db.chars[KEY].since = T
AUTO = login(list({autoAdd=false}))
GONE = login(list({roster={{name=me.name, at=T+100, listed=false}}})) .. "|" .. ticks()
SOLO = login(nil) .. "|"
s.SetListed(KEY, true) db.chars[KEY].listedAt = T+200
BACK = login(list({roster={{name=me.name, at=T+100, listed=false}}}))
s.SetListed(KEY, false) db.chars[KEY].listedAt = T+300
HID = login(list({roster={{name=me.name, at=T+100, listed=false}}}))
THERE = list({roster={{name=me.name, at=T+400, listed=true}}})
THERE.chars[2] = {name=me.name, keys={s.Norm(me.name)}, items={rows[1]}, off={}}
ADD = login(THERE)
""")
check("new characters are not to be added by themselves (the companion's setting): neither here", L.eval("AUTO") == "Другой", L.eval("AUTO"))
check("removed in the companion later than the first login: gone, unticked in the window, also without the companion", L.eval("GONE") == "Другой|Другой+,%s-" % me and L.eval("SOLO") == "|", (L.eval("GONE"), L.eval("SOLO")))
check("ticked in the game after that: back", L.eval("BACK") == "Другой," + me, L.eval("BACK"))
check("unticked in the game: gone; added in the companion later: back", L.eval("HID") == "Другой" and L.eval("ADD") == "Другой," + me, (L.eval("HID"), L.eval("ADD")))
L.execute("""
fresh()
local c = db.chars[KEY] c.since, c.listed, c.listedAt = nil, nil, nil
UNDATED = login(list({roster={{name=me.name, at=0, listed=false}}})) .. "|" .. tostring(c.listed)
fresh() c.listed, c.listedAt = nil, nil
db.kills[1] = {id="P-1", kind="plan", farm=false, scope="row", list="raid", boss=rows[1].boss, mount=rows[1].mount, diff=rows[1].diff, char=me.name, realm=me.realm, charKey=me.key, time=T-86400}
PLAYED = login(list({roster={{name=me.name, at=0, listed=false}}})) .. "|" .. tostring(c.listed) .. "|" .. n(me.name)
fresh() c.listed, c.listedAt, c.since = nil, nil, T
db.standalone = {attempts={}, off={}, seen={}, skipped={[KEY]=true}}
UNTICKED = login(list()) .. "|" .. tostring(c.listed)
c.listed, c.listedAt, c.since, c.askFarm = nil, nil, nil, true
fresh()
ASKED = login(list())
c.askFarm = nil
ASKED = ASKED .. "|" .. login(list())
MODE = {} for _, m in ipairs({"local","program","local","program"}) do db.mode=m if m=="program" then MountSheetSyncSheet=s.programSheet or MountSheetSyncSheet end s.StartMode() s.rev=s.rev+1 MODE[#MODE+1]=#s.GetAllRemaining() end
MODE = table.concat(MODE, ",") .. "|" .. #s.programSheet.chars
""")
check("removed by a program that kept no dates: stays removed", L.eval("UNDATED") == "Другой|false", L.eval("UNDATED"))
check("…but whoever got \"not farming\" marks since is played: back, with the marks", L.eval("PLAYED") == "Другой,%s|true|3/1" % me, L.eval("PLAYED"))
check("unticked before 3.2.4 stays so", L.eval("UNTICKED") == "Другой|false", L.eval("UNTICKED"))
check("first seen by 3.2.3: shown, also after the card is answered", L.eval("ASKED") == "Другой,%s|Другой,%s" % (me, me), L.eval("ASKED"))
check("switching the mode back and forth does not double anyone", L.eval("MODE") == "1,2,1,2|2", L.eval("MODE"))
L.execute("""
fresh()
local c = db.chars[KEY] c.askFarm, c.listed, c.listedAt, c.since = nil, nil, nil, T
login(list()) s.AddPlan(own, "row", false)
RENAMED = list() for _, r in ipairs(db.kills) do RENAMED.seen[r.id]=true end
RENAMED.generated = T+3600
RENAMED.chars[1].items = {rows[1],rows[2],rows[4]}
RENAMED = login(RENAMED) .. "|" .. n(me.name)
fresh()
s.SetListed("sheet:Другой", false) login(list())
db.standalone.skipped["sheet:Другой"] = true db.standalone.sheetAt = {["sheet:Другой"]=T}
OTHER = login(list({roster={{name="Другой", at=T-50, listed=true}}})) .. "|" .. login(list({roster={{name="Другой", at=T+50, listed=true}}}))
fresh()
TWIN = list({roster={{name=me.name, at=T+500, listed=false}}})
TWIN.chars[2] = {name=KEY, keys={s.Norm(KEY)}, items={rows[1]}, off={}}
TWIN = login(TWIN)
""")
check("the sheet names the boss anew: the mark stays", L.eval("RENAMED") == "Другой,%s|3/1" % me, L.eval("RENAMED"))
check("a character of another account unticked here: back when added in the companion later", L.eval("OTHER") == "%s|Другой,%s" % (me, me), L.eval("OTHER"))
check("a namesake removed in the companion does not take along the one named with the realm", L.eval("TWIN") == "Другой," + L.eval("KEY"), L.eval("TWIN"))
L.execute("""
fresh()
local c = db.chars[KEY] c.askFarm, c.listed, c.listedAt, c.since = nil, nil, nil, T
login(list()) s.AddPlan(own, "row", false)
WORDS = list()
WORDS.chars[1].items[3] = {} for k, v in pairs(own) do WORDS.chars[1].items[3][k]=v end WORDS.chars[1].items[3].boss = "Yet another name"
db.notFarmed = nil                             -- as a list newer than the mark leaves it
WORDS.generated = T+3600
WORDS = login(WORDS) .. "|" .. n(me.name)
fresh() c.since = nil
db.standalone = {attempts={}, off={}, seen={}, skipped={["sheet:"..me.name]=true}, sheetAt={["sheet:"..me.name]=T+50}}
local both = list() both.chars[2] = {name=me.name, keys={s.Norm(me.name)}, items={rows[1]}, off={}}
login(both)
MOVED = tostring(c.listed) .. "|" .. (c.listedAt - T)
""")
check("a boss renamed in the sheet by hand: the mark of a character the companion does not have stays", L.eval("WORDS") == "Другой,%s|3/1" % me, L.eval("WORDS"))
check("a tick taken off before the addon knew the character moves to it with its date", L.eval("MOVED") == "false|50", L.eval("MOVED"))
L.execute("""
fresh()
local c = db.chars[KEY]
c.since, c.listed, c.listedAt = T, nil, nil
local removal = {name=me.name, at=T, listed=false}
LOGIN_TIE = login(list({roster={removal}}))
fresh()
c.listed, c.listedAt = true, T
TICK_TIE = login(list({roster={removal}}))
""")
check("removal in the same second as first login wins", L.eval("LOGIN_TIE") == "Другой", L.eval("LOGIN_TIE"))
check("restoring a removed character needs a later tick", L.eval("TICK_TIE") == "Другой", L.eval("TICK_TIE"))
L.execute("""
fresh()
local key = me.name.."-Two Words"
local compact = me.name.."-TwoWords"
db.chars = {[key]={name=me.name, realm="Two Words", since=T}}
local sheet = list({roster={{name=me.name, at=T+500, listed=false}}})
sheet.chars[2] = {name=compact, keys={s.Norm(compact)}, items={rows[1]}, off={}}
login(sheet)
COMPACT = db.chars[key].listed ~= false
""")
check("a compact realm name also protects a namesake from removal", L.eval("COMPACT"))
env.finish()
