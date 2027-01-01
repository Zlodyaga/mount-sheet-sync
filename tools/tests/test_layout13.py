"""2.11.0: spreadsheet layout 13 - five mounts of Shadowlands rares that were missing in the catalog come into a ready "Rare monsters" sheet, in
the language of the table. What the player has removed does not come back, and nothing else is touched.

  python3 test_layout13.py      (needs tools/cs_host/CollectionHost.exe)
"""
import json, os, re, subprocess, sys, tempfile
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
ROOT = os.path.join(paths.HOSTS, "..", "..")
CATALOG = json.load(open(os.path.join(ROOT, "program", "catalog.json"), encoding="utf-8"))
NEW = {803: "Вентиры", 1449: "Некролорды", 1487: "Ночной народец", 1493: "Кирии", 1584: None}   # the mount > its covenant
CYRILLIC = re.compile("[А-Яа-яЁё]")
TMP = tempfile.mkdtemp(prefix="mss-l13-")
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def run(job):
    path = os.path.join(TMP, "job.json")
    json.dump(dict({"catalog": None, "mode": "upgrade"}, **job), open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run(["mono", COLL, path], capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "replace"))
    return json.loads(p.stdout.decode("utf-8"))


RARE = ["Собрано?", "Аддон", "Локация", "Маунт", "Босс / достижение / сундук", "Сброс / частота", "Последнее убийство", "Совет по фарму",
        "Шанс выпадения", "Попыток", "Шанс за все попытки", "Источник", "ID в игре"]
cat = {r[8]: r for r in [s for s in CATALOG["sheets"] if s["key"] == "rare"][0]["rows"]}
check("the catalog has the five: daily, with a creature's number, a point and a chance that is called an estimate",
      all(cat[i][4] == "Ежедневно" and cat[i][13].isdigit() and re.fullmatch(r"19(61|70) [\d.]+ [\d.]+", cat[i][14]) and cat[i][6] == 0.03 and "это оценка" in cat[i][5] for i in NEW),
      [cat.get(i) for i in NEW])
check("...the covenant is named where there is one", all(("ковенанта «%s»" % c in cat[i][5]) if c else ("ковенант" not in cat[i][5]) for i, c in NEW.items()))


def row(i, attempts=0):
    r = cat[i]
    return ["Нет", r[0], r[1], r[2], r[3], r[4], "", r[5], r[6], attempts, "", r[7], i]


GONE = (2176, 1507)   # rares the player has removed: one of any time, one of layout 10
before = [row(i, 12 if i == 1514 else 0) for i in cat if i not in NEW and i not in GONE]
job = {"sheets": [{"name": "Редкие монстры", "rows": [RARE] + before}], "properties": {"layout": "12", "collectionChecked": "1797932400"}}
up = run(job)
rows = up["sheets"][0]["rows"][1:]
ids = [int(r[12]) for r in rows]
check("layout 12 > the current one: the five come below the rows that were there, once each",
      up["properties"].get("layout") == paths.LAYOUT and int(paths.LAYOUT) >= 13 and len(ids) == len(before) + 5 and set(ids[len(before):]) == set(NEW), ids[len(before):])
check("...what the player has removed stays away", not set(GONE) & set(ids))
check("...the rows that were there are as they were, the attempts too", all(a[:10] == b[:10] and a[12] == b[12] for a, b in zip(rows, before)),
      [(a, b) for a, b in zip(rows, before) if a[:10] != b[:10]][:2])
check("...the collection is compared once more: one of them may be there already", up["properties"].get("collectionChecked") == "0", up["properties"])
again = run({"sheets": up["sheets"], "properties": {"layout": paths.LAYOUT}})
check("the second run changes nothing", again["changed"] is False)
mine = run({"sheets": [{"name": "Редкие монстры", "rows": [RARE] + before + [row(1449, 30)]}], "properties": {"layout": "12"}})["sheets"][0]["rows"][1:]
check("one the player has added himself: only the other four, its attempts stay", [int(r[12]) for r in mine].count(1449) == 1 and len(mine) == len(before) + 5
      and [r for r in mine if int(r[12]) == 1449][0][9] == 30, len(mine) - len(before))
for lang in ("en", "de", "fr", "es", "pt"):
    got = run({"sheets": [{"name": "Редкие монстры", "rows": [RARE, row(1514)]}], "properties": {"layout": "12"}, "lang": lang})["sheets"][0]["rows"]
    egg = [r for r in got[2:] if int(r[12]) == 1449]
    check(lang + ": the mount, the creature and the tip are in the language of the table", len(got) == 7 and egg and not CYRILLIC.search(egg[0][3] + egg[0][4] + egg[0][7]), egg)

ok = sum(c for _, c in checks)
print("\n%d/%d checks passed" % (ok, len(checks)))
sys.exit(ok != len(checks))
