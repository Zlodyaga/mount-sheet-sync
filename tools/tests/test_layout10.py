"""2.10.6: spreadsheet layout 10 — mounts that are lassoed, fed or photographed (the Ivory Cloud Serpent was missing: a player
was farming it) come into a ready "Rare monsters" sheet, and the tips of the N'Zoth rares name the assault they need. A rare the
player has removed does not come back, attempts stay, the second run adds nothing.

  python3 test_layout10.py      (needs tools/cs_host/CollectionHost.exe)
"""
import json, os, subprocess, sys, tempfile
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
ROOT = os.path.join(paths.HOSTS, "..", "..")
CATALOG = json.load(open(os.path.join(ROOT, "program", "catalog.json"), encoding="utf-8"))
RENAMED = json.load(open(os.path.join(ROOT, "tools", "i18n", "sheet_renamed.json"), encoding="utf-8"))
FRIENDLY = {682, 802, 1201, 1258, 1307, 1311, 1324, 1329, 1414, 1507, 1511, 2749}
SHADOWLANDS = {803, 1449, 1487, 1493, 1584}   # layout 13: five more that were missing
NEW = FRIENDLY | SHADOWLANDS
TMP = tempfile.mkdtemp(prefix="mss-l10-")
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def run(job):
    path = os.path.join(TMP, "job.json")
    json.dump(dict({"catalog": None}, **job), open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run(["mono", COLL, path], capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "replace"))
    return json.loads(p.stdout.decode("utf-8"))


RARE = ["Собрано?", "Аддон", "Локация", "Маунт", "Босс / достижение / сундук", "Сброс / частота", "Последнее убийство", "Совет по фарму",
        "Шанс выпадения", "Попыток", "Шанс за все попытки", "Источник", "ID в игре"]
cat = [s for s in CATALOG["sheets"] if s["key"] == "rare"][0]
new_tip = {r[8]: r[5] for r in cat["rows"]}
old_tip = {v: k for k, v in RENAMED.items()}


def row(r, tip=None, attempts=0):
    return ["Нет", r[0], r[1], r[2], r[3], r[4], "", tip or r[5], r[6], attempts, "", r[7], r[8]]


# a sheet of the program before: no friendly ones, the old tips; the player has removed one rare (Alunira) himself
before = [r for r in cat["rows"] if r[8] not in NEW and r[8] != 2176]
sheet = [RARE] + [row(r, old_tip.get(r[5]), 7 if r[8] == 1297 else 0) for r in before]
up = run({"sheets": [{"name": "Редкие монстры", "rows": sheet}], "mode": "upgrade", "properties": {"layout": "9"}})
rows = [s for s in up["sheets"] if s["name"] == "Редкие монстры"][0]["rows"][1:]
ids = [int(r[12]) for r in rows]
check("the upgrade ran to the current layout", up["changed"] is True and up["properties"].get("layout") == paths.LAYOUT, up["properties"])
check("the twelve and the five of layout 13 are in the catalog and come below the old rows, once each",
      set(ids[len(before):]) == NEW and len(ids) == len(before) + 17, ids[len(before):])
check("...a rare the player has removed does not come back", 2176 not in ids)
serpent = rows[ids.index(1311)]
check("the serpent: a sure mount, no attempts to count, the assault named", serpent[8] == "Гарантированно" and "враждебные кланы" in serpent[7], serpent)
hali = rows[ids.index(1297)]
check("the tip of a rare names its assault, its 7 attempts stay", hali[7] == new_tip[1297] and "враждебные кланы" in hali[7] and hali[9] == 7, hali)
again = run({"sheets": up["sheets"], "mode": "upgrade", "properties": {"layout": paths.LAYOUT}})
check("the second run changes nothing", again["changed"] is False, again.get("changed"))

# the collection was compared with the table before these rows: it has to be compared once more, or a collected one stays "No"
seen = run({"sheets": [{"name": "Редкие монстры", "rows": sheet}], "mode": "upgrade", "properties": {"layout": "9", "collectionChecked": "1797932400"}})
check("new rows: the collection is compared again", seen["properties"].get("collectionChecked") == "0", seen["properties"])
named = run({"sheets": [{"name": "Мировые боссы", "rows": [["Собрано?", "Маунт"], ["Нет", "М"]]}, {"name": "Мои рары", "rows": sheet}], "mode": "upgrade", "properties": {"layout": "9"}})
check("the player has renamed the sheet of rares: no second one is made", [s["name"] for s in named["sheets"]] == ["Мировые боссы", "Мои рары"], [s["name"] for s in named["sheets"]])

ok = sum(c for _, c in checks)
print("\n%d/%d checks passed" % (ok, len(checks)))
sys.exit(ok != len(checks))
