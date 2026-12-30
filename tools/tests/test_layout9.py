"""2.10.5: spreadsheet layout 9 — corrected drop chances of the catalog in a ready spreadsheet (C#, in-memory book).

Rarity, where the chances come from, corrected eight Midnight rare mounts from 1 in 100 to 1 in 500 (a player saw 12,2 % in
the chat against Rarity's 2,57 % after 13 attempts); the others were compared with it and with Wowhead. Only a cell with the
catalog's former number changes; the attempts stay; the formula of the chance over all attempts is written anew.

  python3 test_layout9.py      (needs tools/cs_host/CollectionHost.exe)
"""
import json, os, subprocess, sys, tempfile
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
CATALOG = json.load(open(os.path.join(paths.HOSTS, "..", "..", "program", "catalog.json"), encoding="utf-8"))
TMP = tempfile.mkdtemp(prefix="mss-l9-")
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def run(sheets, layout):
    path = os.path.join(TMP, "job.json")
    json.dump({"catalog": None, "sheets": sheets, "mode": "upgrade", "properties": {"layout": layout}},
              open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run(["mono", COLL, path], capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "replace"))
    return json.loads(p.stdout.decode("utf-8"))


def rows(out, name):
    return [s for s in out["sheets"] if s["name"] == name][0]["rows"]


def cells(out):
    """{(sheetId, row, column): value} of the updateCells requests that write one value"""
    got = {}
    for r in out["applied"][0] if out.get("applied") else []:
        u = r.get("updateCells")
        if u and u.get("fields") == "userEnteredValue" and len(u["rows"]) == 1 and "start" in u:
            v = u["rows"][0]["values"][0].get("userEnteredValue") or {}
            got[(u["start"]["sheetId"], u["start"]["rowIndex"], u["start"]["columnIndex"])] = list(v.values())[0] if v else None
    return got


RARE = ["Собрано?", "Аддон", "Локация", "Маунт", "Босс / достижение / сундук", "Сброс / частота", "Последнее убийство", "Совет по фарму",
        "Шанс выпадения", "Попыток", "Шанс за все попытки", "Источник", "ID в игре"]
DUNG = ["Собрано?", "Аддон", "Подземелье / активность", "Маунт", "Тип источника", "Босс / достижение / условие", "Сложность / режим",
        "Сброс / частота", "Скип / маршрут", "Шанс выпадения", "Попыток", "Шанс за все попытки", "Совет по фарму", "Статус",
        "Источник", "ID в игре"]


def rare(mount, chance, attempts, mid):
    return ["Нет", "Midnight", "Eversong Woods", mount, "рар", "Без отката", "", "", chance, attempts, 1 - (1 - 0.01) ** attempts, "", mid]


SHEETS = [
    {"name": "Подземелья", "rows": [DUNG, ["Нет", "BfA", "Freehold", "Живец", "Босс", "Харлан Свити", "Эпохальный", "Еженедельно",
                                                     "", "~1%", 7, 1 - 0.99 ** 7, "", "Фармится", "", 995]], "grid": 16, "formulas": [[1, 11]]},
    {"name": "Редкие монстры", "rows": [RARE, rare("Кобальтовый дракондор", 0.01, 13, 2758), rare("Лазурный крылобег", 0.05, 13, 2762),
                                                  rare("Чужая строка", 0.01, 2, 555)],
     "grid": 13, "formulas": [[1, 10], [2, 10], [3, 10]]},
]
up = run(SHEETS, "8")
got = cells(up)
check("layout 8 > the current one in one batch", up["changed"] is True and up["properties"].get("layout") == paths.LAYOUT and len(up["applied"]) == 1, up.get("properties"))
r = rows(up, "Редкие монстры")
check("a Midnight rare: 1 % becomes 0,2 %, the attempts stay", got.get((101, 1, 8)) == 0.002 and r[1][8] == 0.002 and r[1][9] == 13, (got, r[1]))
check("…its chance over all attempts is counted from the new number", got.get((101, 1, 10)) == '=IF(N(J2)>0, 1-(1-2/1000)^J2, "")', got)
check("a chance the player has changed stays", r[2][8] == 0.05 and not any(k[:2] == (101, 2) for k in got), (got, r[2]))
check("another mount with the same 1 % stays", r[3][8] == 0.01 and not any(k[:2] == (101, 3) for k in got), (got, r[3]))
check("a dungeon mount: the text «~1%» becomes «~0.5%», the formula 5/1000", got.get((100, 1, 9)) == "~0.5%"
      and got.get((100, 1, 11)) == '=IF(N(K2)>0, 1-(1-5/1000)^K2, "")', got)
again = run(up["sheets"], paths.LAYOUT)
check("the current layout: nothing more to do", again["changed"] is False)
twice = run(up["sheets"], "8")
check("the step again (a batch that failed half-way): nothing to correct, only the layout is stored",
      not cells(twice) and twice["properties"].get("layout") == paths.LAYOUT, cells(twice))

# the player's own words and formula (Codex): «<1%», a note after the number, another formula
OWN = [rare("Кобальтовый дракондор", "<1%", 13, 2758), rare("Лазурный крылобег", "1% (моя оценка)", 13, 2762), rare("Панго Сухокожих", 0.01, 13, 2775)]
OWN[2][10] = 0.5
own = run([{"name": "Редкие монстры", "rows": [RARE] + OWN, "grid": 13, "formulas": [[1, 10], [2, 10], [3, 10]]}], "8")
check("«<1%» and «1% (моя оценка)» are the player's words: they stay", [x[8] for x in rows(own, "Редкие монстры")[1:3]] == ["<1%", "1% (моя оценка)"]
      and not any(k[1] in (1, 2) for k in cells(own)), cells(own))
check("the player's own formula of the total chance stays, the chance itself is corrected",
      [(k[2], v) for k, v in cells(own).items() if k[1] == 3] == [(8, 0.002)], cells(own))

# a spreadsheet that has no «ID в игре» yet (CollectionSync adds it after the upgrade): by the name and the boss
noid = [{"name": s["name"], "rows": [x[:-1] for x in s["rows"]], "grid": s["grid"] - 1, "formulas": s["formulas"]} for s in SHEETS]
n = run(noid, "8")
check("no «ID в игре» column: the mount is found by its name", rows(n, "Подземелья")[1][9] == "~0.5%" and
      [x[8] for x in rows(n, "Редкие монстры")[1:]] == [0.002, 0.05, 0.01], cells(n))
# local data: the formula has no value there
loc = json.loads(json.dumps(SHEETS))
loc[1]["rows"][1][10] = ""
check("a formula cell without a value (data on the computer) is rewritten too",
      any(k[1:] == (1, 10) and "2/1000" in str(v) for k, v in cells(run(loc, "8")).items()))

# the step writes exactly what the catalog says now
now = {}
for s in CATALOG["sheets"]:
    c, i, m = s["columns"].index("Шанс выпадения"), s["columns"].index("ID в игре"), s["columns"].index("Маунт")
    for row in s["rows"]:
        now[row[i]] = (row[c], s["sheet"], row[m])
src = open(os.path.join(paths.HOSTS, "..", "..", "program", "SheetUpgrade.cs"), encoding="utf-8").read()
import re
fixes = re.findall(r"new ChanceFix\((\d+), ([\d.]+), (\"[^\"]+\"|[\d.]+)\), // (.+)", src)
bad = [f for f in fixes if now.get(int(f[0]), (None,))[0] != json.loads(f[2]) or now[int(f[0])][2] != f[3].strip()]
check("the list of the step matches the catalog (chance and name by mount id)", len(fixes) == 23 and not bad, (len(fixes), bad))

passed = sum(1 for _, ok in checks if ok)
print("\n%d/%d checks passed" % (passed, len(checks)))
sys.exit(0 if passed == len(checks) else 1)
