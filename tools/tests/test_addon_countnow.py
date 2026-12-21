"""MSS-03: the attempt count on top of the sheet's list (CountNow). Program 2.10.4+ writes into SheetData.lua the ids of
the journal records it has already sent (seen): a record not in seen is added to the sheet's number, one in seen is
already in it, whatever the clocks say. Without seen (an older program) the old rule stays: records newer than the
list (generated). The scenarios are the table of MSS-03 in the task; each builds a fresh list, as a /reload would.

    python3 test_addon_countnow.py
"""
from addon_env import start

env = start()
L, check = env.L, env.check

L.execute("""
local ns = MSS_NS
MOCK.mounts[999061] = { "Маунт снимка", 999061, "Источник" }
local realInfo = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id)
  local r = { realInfo(id) }
  if id == 999061 then r[11] = false end
  return unpack(r, 1, 13)
end
G = MOCK.now - 3600   -- when the program built the list
-- a fresh list, as the game loads it after /reload: 10 attempts in the sheet; seen = nil for an older program
function List(seen, n)
  MountSheetSyncSheet = {
    generated = G, seen = seen, characters = {},
    mounts = { { id = 999061, mount = "Маунт снимка", boss = "Босс снимка", p = 0.01, n = n or 10, kind = "world",
                 sheet = "Мировые боссы", names = { "босс снимка" } } },
  }
end
function Journal(recs)
  local k = MountSheetSyncDB.kills
  for i = #k, 1, -1 do k[i] = nil end
  for _, r in ipairs(recs) do
    k[#k + 1] = { id = r[1], boss = r[3] or "Босс снимка", char = MOCK.name, charKey = ns.GetPlayer().key, kind = "world",
                  difficultyID = 0, time = r[2], weekEnd = ns.WeekEnd() }
  end
  MountSheetSyncDB.attemptEdits = nil
end
function N()
  local h = ns.BossHint("Босс снимка")
  return h[1] and h[1].n or -1
end
""")

def run(lua):
    L.execute(lua)
    return L.eval("N()")

# 1. the event of the list's own second is already in the sheet (in seen): 10 after reload, not 11
n1 = run('Journal({ { "A", G } }); List({ A = true })')
check("a record of the list's own second that the program sent stays in the sheet's number (10)", n1 == 10, n1)
# 2. another event with the same second the program has not sent yet: 11
n2 = run('Journal({ { "A", G }, { "B", G } }); List({ A = true })')
check("…one of the same second it has not sent yet is added (11; by time it was lost until the next list)", n2 == 11, n2)
# 3. two events in one second (two ids; a second write of the same id is refused by AddRecord): exactly two
L.execute('Journal({ { "C1", G + 5 }, { "C2", G + 5 } })')
n3 = run('List({})')
check("two different events of one second count as two (12)", n3 == 12, n3)
n3b = run('List({ C1 = true, C2 = true }, 12)')
check("…and once the program sent them and the sheet has 12, still 12 (no double count)", n3b == 12, n3b)
# 4. hand edit to 20, then a new kill, then the old list comes again: the edit stays, 21
L.execute("""
Journal({ { "D0", G - 100 } })
List({ D0 = true })
MOCK.now = MOCK.now + 60
MSS_NS.SetAttempts(MountSheetSyncSheet.mounts[1], 20)
MOCK.now = MOCK.now + 60
local k = MountSheetSyncDB.kills
k[#k + 1] = { id = "D1", boss = "Босс снимка", char = MOCK.name, charKey = MSS_NS.GetPlayer().key, kind = "world",
              difficultyID = 0, time = MOCK.now, weekEnd = MSS_NS.WeekEnd() }
""")
n4 = L.eval("(function() local e = MountSheetSyncDB.attemptEdits; List({ D0 = true }); MountSheetSyncDB.attemptEdits = e; return N() end)()")
check("a hand edit to 20, a new kill, then the old list again: 21 (the edit wins, the kill after it counts)", n4 == 21, n4)
# 5. the clock went back: a record older than the list that the program has not sent — counted by seen
n5 = run('Journal({ { "E", G - 500 } }); List({})')
check("a record older than the list (clock set back) that the program has not sent is counted (11)", n5 == 11, n5)
# 6. an older program (no seen): the old rule by time
n6 = run('Journal({ { "F1", G - 500 }, { "F2", G + 1 } }); List(nil)')
check("without seen (program before 2.10.4) only records newer than the list count (11)", n6 == 11, n6)
# 7. records of other bosses are not attempts of this mount
n7 = run('Journal({ { "H", G + 9, "Чужой босс" } }); List({})')
check("a record of another boss adds nothing (10)", n7 == 10, n7)
# 8. the edit's record is not in seen yet, the list is newer than the edit (clock / the program built it before sending):
#    the edit stays (by time it was dropped and the old number came back until the next list)
L.execute('''
Journal({})
List({})
MSS_NS.SetAttempts(MountSheetSyncSheet.mounts[1], 30)
''')
n8 = L.eval('''(function()
  local e = MountSheetSyncDB.attemptEdits
  local id
  for _, v in pairs(e) do id = v.id end
  G = MOCK.now + 100            -- a list built after the edit
  List({})                      -- …which has not got the edit's record
  MountSheetSyncDB.attemptEdits = e
  local before = N()
  List({ [id] = true }, 30)     -- the next list has it: the sheet's own number
  MountSheetSyncDB.attemptEdits = e
  local after = N()
  G = MOCK.now - 3600
  return before * 1000 + after
end)()''')
check("an edit whose record is not in seen stays, even under a newer list (30); once in seen — the sheet's number (30)",
      n8 == 30030, n8)
# 8b. an edit older than 45 days whose record never reached the program (the journal pruned it): by time again, not forever
n8b = L.eval('''(function()
  Journal({})
  List({})
  MOCK.now = MOCK.now + 1         -- the edit's record id has the second in it: not the one of the edit above
  MSS_NS.SetAttempts(MountSheetSyncSheet.mounts[1], 40)
  local e = MountSheetSyncDB.attemptEdits
  for _, v in pairs(e) do v.time = MOCK.now - 46 * 86400 end
  List({})                      -- the list is newer than the edit, its record is not in seen
  MountSheetSyncDB.attemptEdits = e
  return N()
end)()''')
check("an edit older than 45 days not in seen gives way to the sheet's number (10), not 40 forever", n8b == 10, n8b)
# 9. program 2.10.5 marks a name with several encounters (amb): a record of the other encounter is not this row, even when
#    the other row is not in the list (Attumen of Karazhan 652 / Return to Karazhan 1960)
n9 = run('''Journal({ { "J1", G + 5 } }); MountSheetSyncDB.kills[1].encounterID = 1960
List({}); MountSheetSyncSheet.mounts[1].e = { 652 }; MountSheetSyncSheet.mounts[1].amb = true''')
check("amb: a record with another encounter of the same name is not counted (10)", n9 == 10, n9)
n9b = run('''Journal({ { "J2", G + 5 } })
List({}); MountSheetSyncSheet.mounts[1].e = { 652 }; MountSheetSyncSheet.mounts[1].amb = true''')
check("…without an encounter (a manual mark) — by name, as before (11)", n9b == 11, n9b)

env.finish()
