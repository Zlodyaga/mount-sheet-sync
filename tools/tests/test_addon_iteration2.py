"""Игровые события второй итерации на имитации WoW."""
import unittest
from addon_env import start


class Events(unittest.TestCase):
    def test_drop(self):
        env = start()
        env.L.execute("""
            local ns, s = MSS_NS, MountSheetSyncSheet
            local id = 999031
            MOCK.mounts[id] = {"Конь", id, "Источник: Страж"}
            local info = C_MountJournal.GetMountInfoByID
            local learned = false
            C_MountJournal.GetMountInfoByID = function(i)
              local t = {info(i)}
              if i == id then t[11] = learned end
              return unpack(t, 1, 13)
            end
            C_MountJournal.GetMountFromItem = function(i) return i == 42 and id or nil end
            local bag = 42
            NUM_BAG_SLOTS = 0
            C_Container = {GetContainerNumSlots=function() return 1 end,
                           GetContainerItemID=function() return bag end}
            s.mounts = {{id=id, kind="raid", boss="Страж", names={"страж"}, mount="Конь", n=4, p=.01, sheet="Рейды"}}
            s.generated = time()-1
            local shown = 0
            ns.ShowDrop = function() shown = shown+1 end
            Fire("BAG_UPDATE_DELAYED")
            bag = nil
            Fire("BAG_UPDATE_DELAYED")
            MOCK.inst = {name="Замок", type="raid", diff=16, max=20, id=900}
            Fire("ENCOUNTER_END", 901, "Страж", 16, 20, 1)
            Fire("ENCOUNTER_LOOT_RECEIVED", 901, 42, "Конь", 1, "Другой")
            Fire("BAG_UPDATE_DELAYED")
            assert(shown == 0, "T02: чужая добыча или старый предмет")
            bag = 42
            Fire("BAG_UPDATE_DELAYED")
            Fire("BAG_UPDATE_DELAYED")
            assert(shown == 1, "T01: уведомлений "..shown)
            Advance(3600)
            learned, bag = true, nil
            Fire("BAG_UPDATE_DELAYED")
            Fire("NEW_MOUNT_ADDED", id)
            local d = MountSheetSyncDB.drops[tostring(id)]
            assert(shown == 1 and d.n == 5, "T01: "..shown.." / "..tostring(d.n))
        """)

    def test_lockouts(self):
        env = start()
        env.L.execute("""
            local ns = MSS_NS
            local kills = {}
            MountSheetSyncDB.kills = kills
            local data = {known={14,15,16}, generated=time()-1}
            local ch = {items={{kind="raid", names={"страж"}, mount="А", sep=true},
                               {kind="raid", names={"страж"}, mount="Б"},
                               {kind="raid", names={"страж"}, mount="В", d={16}}}}
            local diff
            function GetNumSavedInstances() return 1 end
            function GetSavedInstanceInfo()
              return "Замок", 900, MOCK.untilReset, diff, true, false, 0, true, 20, "Рейд", 1, 1, false, 900
            end
            function GetSavedInstanceEncounterInfo() return "Страж", nil, true end
            for i=1,3 do
              diff = 13+i
              MOCK.inst = {name="Замок", type="raid", diff=diff, max=20, id=900}
              Fire("ENCOUNTER_END", 901, "Страж", diff, 20, 1)
              for j=1,2 do Fire("UPDATE_INSTANCE_INFO") RunTimers() end
              assert(#kills == i and kills[i].difficultyID == diff, "T03: "..#kills.." / "..diff)
              local r = ns.BuildRemaining(data, ns.GetPlayer(), ns.WeekEnd(), kills, ch)
              assert(r.left == (4-i)-(i==3 and 1 or 0), "T04: "..r.left.." / "..diff)
              Advance(120)
            end
        """)

    def test_reset(self):
        start().L.execute("""
            local ns, w = MSS_NS, MSS_NS.WeekEnd()
            local data = {generated=time()-60}
            local ch = {items={{kind="raid", names={"страж"}, mount="Конь", y=true}}}
            local history = {{kind="raid", charKey=ns.GetPlayer().key, boss="Страж", weekEnd=w-604800}}
            local function left() return ns.BuildRemaining(data, ns.GetPlayer(), w, history, ch).left end
            assert(left()==0)
            history[2] = {kind="reset", charKey="Другой", weekEnd=w, time=time()}
            assert(left()==1 and left()==1 and #history==2, "T06")
        """)

    def test_rarity(self):
        for count in (9, 10, 11):
            env = start()
            env.g.count = count
            env.L.execute("""
                local ns, s = MSS_NS, MountSheetSyncSheet
                s.mounts={{kind="world", mount="Конь", boss="Страж", n=10, p=.01, id=999031}}
                s.generated=time()
                C_MountJournal.GetMountFromSpell=function() return 999031 end
                Rarity={db={profile={groups={mounts={A={spellId=1, attempts=count}, B={spellId=2, attempts=8}}}}}}
                local n = #MountSheetSyncDB.kills
                local plan = ns.RarityPlan()
                assert(#plan==(count>10 and 1 or 0) and (#plan==0 or plan[1].to==count))
                ns.RarityImport(false)
                assert(#MountSheetSyncDB.kills==n)
                ns.RarityImport(true)
                ns.RarityImport(true)
                assert(#MountSheetSyncDB.kills==n+#plan and ns.GetAttemptsList()[1].n==math.max(10,count), "T08")
            """)

    def test_coin(self):
        start().L.execute("""
            local k = MountSheetSyncDB.kills
            local n = #k
            k[n+1]={id="w", kind="world", boss="Ша Злости", char=MOCK.name, charKey=MOCK.guid,
                    realm=MOCK.realm, time=time(), weekEnd=MSS_NS.WeekEnd()}
            for i=1,2 do Fire("CURRENCY_DISPLAY_UPDATE", 697, 10-i, -1) end
            assert(#k==n+2 and k[n+2].coin, "T09")
            local s = MountSheetSyncSheet
            s.mounts={{kind="rare", mount="Конь", boss="Страж", npcs={98765}, id=999031, p=.01, n=1}}
            s.generated=time()
            function GetNumLootItems() return 1 end
            function GetLootSourceInfo() return "Creature-0-1-2-3-98765-ABC", 1 end
            Fire("LOOT_READY")
            Advance(30)
            Fire("LOOT_READY")
            assert(#k==n+3 and k[n+3].boss=="Страж", "T09: повторный лут")
            local wait=MSS_NS.Match.RareWait
            assert(wait(100,3600,3699)==1 and wait(100,3600,3700)==0)
        """)

    def test_runs(self):
        start().L.execute("""
            local ns, db = MSS_NS, MountSheetSyncDB
            db.journal={instances={{id=758, name="Замок", raid=true, map=631}},
                        encounters={{id=1106, j=1636, name="Страж", i=758}}}
            MountSheetSyncSheet.mounts={{kind="raid", mount="Конь", boss="Страж", id=999031, je=1636, n=1, p=.01, names={"страж"}}}
            MountSheetSyncSheet.generated=time()
            local function enter()
              MOCK.inst={name="Замок", type="raid", diff=6, max=25, id=631}
              Fire("PLAYER_ENTERING_WORLD")
            end
            enter()
            Advance(120)
            MOCK.inst={name="Город", type="none", id=1, diff=0, max=0}
            Fire("ZONE_CHANGED_NEW_AREA")
            Advance(700)
            Fire("ZONE_CHANGED_NEW_AREA")
            assert(not ns.RunAverage(758))
            enter()
            Advance(300)
            enter()
            Advance(300)
            Fire("ENCOUNTER_END", 1106, "Страж", 6, 25, 1)
            assert(ns.RunAverage(758)==600)
            ns.SetRunCounted(758,1,false)
            assert(not ns.RunAverage(758), "T10")
        """)

    def test_program(self):
        for state, mark in [("offline", "nil"), ("oldprogram", '{seen=time(),version="2.7.0",sheet=true}'),
                            ("nosheet", "{seen=time(),sheet=false}"), ("online", "{seen=time(),sheet=true}")]:
            env = start(with_sheet=state != "offline", before="MountSheetSyncProgram="+mark)
            self.assertEqual(env.ns.ProgramState(), state)
            env.L.execute("""
                local n = #MountSheetSyncDB.kills
                MOCK.inst={name="Замок", type="raid", diff=16, max=20, id=900}
                Fire("ENCOUNTER_END", 901, "Страж", 16, 20, 1)
                assert(#MountSheetSyncDB.kills==n+1, "T13")
                assert(#MSS_NS.SelfCheck()>0)
            """)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
