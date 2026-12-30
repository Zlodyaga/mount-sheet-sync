"""2.10.5: spreadsheet layout 8 — the chance format without false 0 % and 100 % (MSS-01 in the sheet; C#, in-memory book
and the sheet builder).

The format «0.0%» showed «0,0%» for one attempt at a rare's 0,03 % and «100,0%» from 99,95 %. Now the chance over all
attempts has ChancePattern (over 99,99 % — «>99,99%», from 99 % — hundredths, a tiny chance — hundredths too) and the chance
per attempt DropPattern («0,03%»); the label's decimal mark follows the sheet's locale. An older table gets the formats on
upgrade (cell by cell: rows hidden by the filter too); the row on «Выпавшие маунты» keeps the exact chance (was rounded to
4 places).

  python3 test_layout8.py      (needs tools/cs_host/CollectionHost.exe and BuilderHost.exe)
"""
import json, os, subprocess, sys, tempfile, time
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
BUILD = os.path.join(paths.HOSTS, "BuilderHost.exe")
TMP = tempfile.mkdtemp(prefix="mss-l8-")
checks = []
CHANCE = '[>0.9999]">99.99%";[>=0.99]0.00%;0.0#%'
CHANCE_RU = CHANCE.replace('">99.99%"', '">99,99%"')
DROP = "0.0#%"


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def run(job):
    path = os.path.join(TMP, "job.json")
    json.dump(job, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run(["mono", COLL, path], capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "replace"))
    return json.loads(p.stdout.decode("utf-8"))


def sheet(out, name):
    found = [s for s in out["sheets"] if s["name"] == name]
    return found[0] if found else None


def patterns(reqs):
    """every number format pattern in the requests: [(sheetId, column, pattern)]"""
    out = []
    for r in reqs:
        for kind in ("repeatCell", "updateCells"):
            body = r.get(kind)
            if not body:
                continue
            rng = body.get("range") or {}
            start = body.get("start") or {}
            sid = rng.get("sheetId", start.get("sheetId"))
            col = rng.get("startColumnIndex", start.get("columnIndex"))
            cells = [body.get("cell")] if kind == "repeatCell" else [v for row in body.get("rows", []) for v in row.get("values", [])]
            for c in cells:
                nf = ((c or {}).get("userEnteredFormat") or {}).get("numberFormat")
                if nf:
                    out.append((sid, col, nf.get("pattern")))
    return out


def build(lang=None):
    job = {"title": "T", "chars": [{"name": "Эйра", "raids": True, "dungeons": True}]}
    if lang:
        job["lang"] = lang
    p = subprocess.run(["mono", BUILD], input=json.dumps(job).encode(), capture_output=True)
    return json.loads(p.stdout.decode("utf-8"))["requests"]


# ---------------------------------------------------------------- a new spreadsheet
ru = {pt for _, _, pt in patterns(build())}
check("a new Russian spreadsheet: the chance over all attempts has the new format, «>99,99%» with a comma", CHANCE_RU in ru, sorted(ru))
check("…the chance per attempt shows hundredths («0,03%»), no «0%» / «0.0%» chance format is left",
      DROP in ru and "0.0%" not in ru and "0%" not in ru, sorted(ru))
en = {pt for _, _, pt in patterns(build("en"))}
check("an English spreadsheet: «>99.99%» with a point", CHANCE in en and CHANCE_RU not in en, sorted(en))

# ---------------------------------------------------------------- an older spreadsheet (layout 7) is upgraded
RH = ["Собрано?", "Аддон", "Рейд", "Маунт", "Тип источника", "Босс / достижение / сундук", "Сложность / режим", "Сброс / частота",
      "Осталось попыток выбить", "Скип есть?", "Как работает скип", "Совет по фарму", "Статус", "Источник", "Шанс выпадения", "Попыток",
      "Шанс за все попытки", "ID в игре"]
DH = ["Дата", "Маунт", "Босс / достижение / сундук", "Попыток", "Шанс за все попытки"]
SHEETS = [
    {"name": "Рейды", "id": 100, "rows": [RH,
        ["Нет", "SL", "Sanctum of Domination", "Отмщение", "Босс-дроп", "Сильвана Ветрокрылая", "Mythic", "Еженедельно", "", "Да", "", "",
         "Фармится", "", "1%", 36, "", 1471]], "grid": 18},
    {"name": "Сводка", "rows": [["Лист", "Всего"]]},
    {"name": "Выпавшие маунты", "rows": [DH, ["2026-11-16", "Отмщение", "Сильвана Ветрокрылая", 36, 0.3036]], "grid": 5},
]
up = run({"catalog": None, "sheets": SHEETS, "mode": "upgrade", "properties": {"layout": "7"}})
check("layout 7 > the current one in one batch", up["changed"] is True and up["properties"].get("layout") == paths.LAYOUT and len(up["applied"]) == 1,
      (up.get("changed"), up.get("properties"), len(up.get("applied", []))))
got = patterns(up["applied"][0] if up.get("applied") else [])
raids = sheet(up, "Рейды")
drops = sheet(up, "Выпавшие маунты")
check("…«Шанс за все попытки» on «Рейды» gets the new format (column after «Попыток»)", any(c == 16 and pt == CHANCE for _, c, pt in got), got)
check("…and on «Выпавшие маунты»", any(c == 4 and pt == CHANCE for _, c, pt in got), got)
check("…only formats: the numbers stay", drops["rows"][1][4] == 0.3036, drops["rows"])
again = run({"catalog": None, "sheets": up["sheets"], "mode": "upgrade", "properties": {"layout": paths.LAYOUT}})
check("the current layout: nothing more to do", again["changed"] is False)

# ---------------------------------------------------------------- a dropped mount: the exact chance, not 4 places
STAMP = int(time.mktime((2026, 11, 16, 12, 0, 0, 0, 0, -1)))
KILL = {"id": "M-1", "char": "Эйра", "realm": "Ревущий фьорд", "time": STAMP, "kind": "mount", "source": "mount",
        "boss": "Отмщение", "mount": "Отмщение", "mountID": 1471}
fresh = [s for s in up["sheets"] if s["name"] != "Выпавшие маунты"] + [{"name": "Выпавшие маунты", "rows": [DH], "grid": 5}]
h = run({"catalog": None, "sheets": fresh, "mode": "handle", "properties": {"layout": paths.LAYOUT},
         "request": {"action": "kills", "client": "exe-test", "kills": [KILL]}})
rows = sheet(h, "Выпавшие маунты")["rows"]
exact = 1 - (1 - 0.01) ** 36
check("a dropped mount: the chance on «Выпавшие маунты» is exact (36 at 1%%: %.10f), not rounded to 0.3036" % exact,
      len(rows) == 2 and abs(rows[1][4] - exact) < 1e-12, rows)

failed = [n for n, ok in checks if not ok]
print("\n%d/%d checks passed" % (len(checks) - len(failed), len(checks)))
sys.exit(1 if failed else 0)
