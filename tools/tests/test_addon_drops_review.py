"""«Выпавшие» 3.3.0, просмотр: the date of a drop the program has already taken off the list, false drops, two at once.

    python3 test_addon_drops_review.py
"""
from addon_env import start

env = start()
L, ns, check, ev = env.L, env.ns, env.check, env.L.eval
L.execute("""
ns, db, S = MSS_NS, MountSheetSyncDB, MSS_NS.UI.state
sheet = MountSheetSyncSheet
ns.UI.Toggle()
-- the program's list: what is collected is in "had", no longer among "mounts"
sheet.had = {
  { kind = "raid", mount = "Старый рекорд", boss = "Старый босс", n = 124, p = 0.01, id = 999101 },
  { kind = "raid", mount = "Из журнала", boss = "Второй босс", n = 9, p = 0.01, id = 999102 },
  { kind = "raid", mount = "Давно собранный", boss = "Третий босс", n = 0, p = 0.01, id = 999103 },
}
sheet.mounts = { { kind = "raid", mount = "Непобедимый", boss = "Король-лич", n = 3, p = 0.01, id = 363 } }
sheet.generated = sheet.generated + 1
db.drops = { ["999101"] = { n = 120, time = 1700000000, char = "Эйра" } }   -- written before 3.2.3: without the row it fell from
db.kills[#db.kills + 1] = { id = "C-LOG", kind = "mount", mount = "Из журнала", boss = "Из журнала", mountID = 999102, time = 1700100000, char = "Боб" }
function drop(id) for _, d in ipairs(ns.GetDrops()) do if d.id == id then return d end end end
""")
a, b, c = ev("drop(999101)"), ev("drop(999102)"), ev("drop(999103)")
check("with the program: a drop keeps its day, character and attempt after the mount has left the list", a.time == 1700000000 and a.char == "Эйра" and a.n == 120 and not a.old,
      (a.time, a.char, a.n, a.old))
check("...the one only the log knows of as well", b.time == 1700100000 and b.char == "Боб" and not b.old, (b.time, b.char, b.old))
check("...and the one collected before the addon is still without a date", c.time == 0 and c.old is True)
check("...nobody twice", ev("(function() local n={} for _,d in ipairs(ns.GetDrops()) do if n[d.id] then return false end n[d.id]=true end return true end)()"))

L.execute("""
S.showHistory = false ns.UI.SelectTab(5) for i=1,20 do RunTimers() end
said = {}
local text = ns.UI.private.Draw.text
ns.UI.private.Draw.text = function(f,x,y,w,t,...) said[#said+1] = tostring(t) return text(f,x,y,w,t,...) end
ns.UI.DropTabs(ns.GetDrops())
before, all = 0, #ns.GetDrops()
for _, d in ipairs(ns.GetDrops()) do if ns.UI.DroppedBefore(d) then before = before + 1 end end
""")
said = " / ".join(ev("said").values())
check("the list says how many have dropped and how many were there before", "Выпало маунтов: %d" % (ev("all") - ev("before")) in said and "Собраны раньше: %d" % ev("before") in said, said)
L.execute("""
said = {}
ns.UI.DropTabs()
quiet = not table.concat(said," "):find("Выпало маунтов",1,true)
local week = ns.WeekEnd() - 604800
db.history.weeks[week] = { ["x"] = { name = "Эйра", kills = 3, secs = 3600, runs = 40, drops = 0 } }
said = {}
ns.UI.Weekly(false)
""")
check("...on «История» it is not said", ev("quiet"))
check("the week: no capital letter inside the brackets", any("(по 40 заходам)" in t for t in ev("said").values()), list(ev("said").values()))

# --- the notice -------------------------------------------------------------------------------------------------------
L.execute("""
MountSheetSyncDB.alertSound = false
first = ns.ShowDrop({ name = "Первый", n = 5, p = .01, left = 9 })
second = ns.ShowDrop({ name = "Второй", n = 7, p = .01, left = 8 })
A = MountSheetSyncAlertFrame
one = A.name:GetText()
for i=1,5 do RunTimers() end
still = A.name:GetText()
A:GetScript("OnClick")(A)
if A:GetScript("OnHide") and not HIDES then A:GetScript("OnHide")(A) end
for i=1,5 do RunTimers() end
two, up = A.name:GetText(), A:IsShown()
A:Hide() for i=1,5 do RunTimers() end
gone = not A:IsShown()
ns.TestDrop() ns.TestDrop()
A:Hide() for i=1,5 do RunTimers() end
tests = not A:IsShown()
""")
check("two mounts at once: the second waits for the first", ev("first and second") and ev("one") == "Первый" and ev("still") == "Первый" and ev("two") == "Второй" and ev("up"),
      (ev("one"), ev("still"), ev("two"), ev("up")))
check("...and that is all: nothing comes a third time", ev("gone"))
check("/mss drop twice does not queue", ev("tests"))

# --- not a drop -------------------------------------------------------------------------------------------------------
L.execute("""
SHOWN = {}
ns.ShowDrop = function(info) SHOWN[#SHOWN+1] = info.name end
local real = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id) if id > 999200 then return "Маунт "..id, 1, 134400, false, true, 0, false, false, nil, false, false, id end return real(id) end
C_MountJournal.GetMountFromItem = function(item) return ({[500201]=999201,[500202]=999202})[item] end
sheet.mounts = {
  { id = 999201, mount = "Ни одной попытки", boss = "Чужой босс", p = 0.01, n = 0, kind = "raid", sheet = "Рейды", names = {"чужой босс"} },
  { id = 999202, mount = "Семь попыток", boss = "Наш босс", p = 0.01, n = 7, kind = "raid", sheet = "Рейды", names = {"наш босс"} },
}
sheet.generated = sheet.generated + 1
BAG = { [0] = {}, [1] = {}, [2] = {}, [3] = {}, [4] = {} }
C_Container = { GetContainerNumSlots = function() return 16 end, GetContainerItemID = function(b, s) return (BAG[b] or {})[s] end }
db.kills = {}
db.drops = {}
ns.scanned = true
Fire("BAG_UPDATE_DELAYED")
function kill(again, boss) db.kills[#db.kills+1] = { id = "K"..#db.kills, boss = boss or "Другой босс", char = MOCK.name, charKey = ns.GetPlayer().key, kind = "raid", difficultyID = 16,
  time = MOCK.now - 5, weekEnd = ns.WeekEnd(), again = again } end
kill(true, "Наш босс")
BAG[0][1] = 500202 Fire("BAG_UPDATE_DELAYED")
restored = #SHOWN
BAG[0][1] = nil Fire("BAG_UPDATE_DELAYED")
kill()
BAG[0][2] = 500201 Fire("BAG_UPDATE_DELAYED")
BAG[0][1] = 500202 Fire("BAG_UPDATE_DELAYED")
none = #SHOWN
BAG[0][1] = nil Fire("BAG_UPDATE_DELAYED")
kill(nil, "Наш босс")
BAG[0][1] = 500202 Fire("BAG_UPDATE_DELAYED")
real_one = SHOWN[1]
""")
check("a kill written down from the list of saved instances gives no drop", ev("restored") == 0, list(ev("SHOWN").values()))
check("after another boss a mount out of the bank or the mail is no drop, with attempts or without", ev("none") == 0)
check("...a real one still is", ev("real_one") == "Маунт 999202" and ev("#SHOWN") == 1, list(ev("SHOWN").values()))
env.finish()
