"""Проверки сопоставления записей с целями в Lua 5.1."""
import unittest
from addon_env import start


class Matching(unittest.TestCase):
    def test_realms(self):
        for realm, owners, expected in [("Гордунни", 2, 1), ("Азурегос", 2, 1), ("Гордунни", 1, 0)]:
            env = start()
            env.g.realm, env.g.owners = realm, owners
            env.L.execute("""
                local ns, s = MSS_NS, MountSheetSyncSheet
                local m = { kind="raid", boss="Страж", names={"страж"}, mount="Конь", n=4, p=.01, id=990001 }
                s.mounts, s.generated = {m}, time()-1
                s.chars = {{keys={ns.Norm("Мирна")}, items={m}}}
                if owners == 2 then
                  s.chars[2] = {keys={ns.Norm("Мирна-Гордунни")}, items={m}}
                end
                MountSheetSyncDB.kills = {{id="r", kind="raid", boss=m.boss, char="Мирна", realm=realm,
                                           weekEnd=ns.WeekEnd(), time=time(), difficultyID=16}}
            """)
            self.assertEqual(env.ns.GetAttemptsList()[1].left, expected)

    def test_character(self):
        env = start()
        env.L.execute("""
            local ns = MSS_NS
            local a = {keys={ns.Norm("Мирна")}}
            local b = {keys={ns.Norm("Мирна-Гордунни")}}
            local ch = ns.Match.FindCharacter({chars={a,b}}, {name="Мирна", realm="Гордунни"})
            assert(ch==b, "T07: выбран короткий ключ")
        """)

    def test_encounters(self):
        env = start()
        done = env.L.eval("""function(id, boss)
            local ns = MSS_NS
            local items = {}
            for i=1,2 do
              items[i]={kind="raid", names={"страж"}, boss="Страж", mount=tostring(i), e={100+i}}
            end
            local ch = {items=items}
            local player = ns.GetPlayer()
            local rec = {kind="raid", encounterID=id, boss=boss, difficultyID=16,
                         weekEnd=ns.WeekEnd(), charKey=player.key}
            local r = ns.BuildRemaining({chars={ch}}, player, rec.weekEnd, {rec}, ch)
            return r.items[1].done, r.items[2].done
        end""")
        # номер боя другой строки — не она (T05); номера нет или его нет в списке — по имени, как раньше:
        # ручная отметка и запись без encounterID не должны теряться (решение Claude, docs/mss-work-log.md)
        for eid, name, expected in [(101, "Guardian", (True, False)), (102, "Страж", (False, True)),
                                    (999, "Страж", (True, True)), (None, "Страж", (True, True))]:
            with self.subTest(eid=eid):
                self.assertEqual(done(eid, name), expected)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
