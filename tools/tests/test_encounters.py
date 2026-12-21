"""T05. Два Аттумена из встроенного каталога."""
from test_realms import run, rows, short

boss = "Ловчий Аттумен"
rows[1][2:6] = ["Karazhan", "Огненный боевой конь", boss, "Обычный рейд"]
item = run([short], action="status")["reply"]["chars"][0]["items"][0]
assert item["e"] == [652], item
assert item.get("amb") is True, item   # у имени два боя: аддон 3.0.15 не засчитает строке чужой номер
for eid, name, hit in [(652, "Attumen the Huntsman", True), (1960, boss, False),
                       (999999, boss, False), (None, boss, True)]:
    kill = dict(char="Мирна", kind="raid", boss=name, encounterID=eid, difficultyID=3, id="T05", time=1)
    result = run([short], action="kills", client="exe-test", kills=[kill])
    assert bool(result["writes"]) == hit, (eid, result)
print("T05 OK")
