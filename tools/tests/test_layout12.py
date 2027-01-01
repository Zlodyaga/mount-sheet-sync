"""2.11.0: spreadsheet layout 12 - cells of the catalog that said something false: how often a dungeon of the season's keystones opens (every day),
the difficulty of Ulduar, the chance of the mount of Mechagon (20 % per player, not «guaranteed»). They change in a ready table, in any
language, together with the farming tips; what the player has written himself, formulas and attempts stay.

  python3 test_layout12.py      (needs tools/cs_host/CollectionHost.exe)
"""
import json, os, re, subprocess, sys, tempfile
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
CATALOG = json.load(open(os.path.join(paths.PROGRAM, "catalog.json"), encoding="utf-8"))
RENAMED = json.load(open(os.path.join(paths.ROOT, "tools", "i18n", "sheet_renamed.json"), encoding="utf-8"))
WORDS = json.load(open(os.path.join(paths.PROGRAM, "sheet-i18n.json"), encoding="utf-8"))
SOURCE = open(os.path.join(paths.PROGRAM, "SheetUpgrade.cs"), encoding="utf-8").read()
TMP = tempfile.mkdtemp(prefix="mss-l12-")
CYRILLIC = re.compile("[а-яё]", re.I)
checks = []

RAID = ["Собрано?", "Аддон", "Рейд", "Маунт", "Тип источника", "Босс / достижение / сундук", "Сложность / режим", "Сброс / частота",
        "Осталось попыток на этой неделе", "Скип есть?", "Как работает скип", "Совет по фарму", "Статус", "Источник", "Шанс выпадения",
        "Попыток", "Шанс за все попытки", "ID в игре"]
DUNG = ["Собрано?", "Аддон", "Подземелье / активность", "Маунт", "Тип источника", "Босс / достижение / условие", "Сложность / режим",
        "Сброс / частота", "Скип / маршрут", "Шанс выпадения", "Попыток", "Шанс за все попытки", "Совет по фарму", "Статус",
        "Источник", "ID в игре"]
RARE = ["Собрано?", "Аддон", "Локация", "Маунт", "Босс / достижение / сундук", "Сброс / частота", "Последнее убийство", "Совет по фарму",
        "Шанс выпадения", "Попыток", "Шанс за все попытки", "Источник", "ID в игре"]
SHEETS = {"raids": ("Рейды", RAID), "dungeons": ("Подземелья", DUNG), "rare": ("Редкие монстры", RARE)}
RESET, DIFF, CHANCE, TIP, TRIES, ID = "Сброс / частота", "Сложность / режим", "Шанс выпадения", "Совет по фарму", "Попыток", "ID в игре"


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def run(sheets, layout, **job):
    path = os.path.join(TMP, "job.json")
    json.dump(dict({"catalog": None, "mode": "upgrade", "sheets": sheets, "properties": {"layout": layout}}, **job), open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run(["mono", COLL, path], capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "replace"))
    return json.loads(p.stdout.decode("utf-8"))


# what the program corrects: { mount: { column: (old, new) } }, from its source
named = dict(re.findall(r'(Keys\w+) = "([^"]*)"', SOURCE))
column = {"Every": RESET, '"сложност|режим"': DIFF, "SheetLogic.DropPattern": CHANCE}
fixes = {}
for i, col, old, new in re.findall(r'new CellFix\((\d+), ([^,]+), ("[^"]*"|Keys\w+), ("[^"]*"|Keys\w+)\)', SOURCE):
    say = lambda x: x[1:-1] if x[0] == '"' else named[x]
    fixes.setdefault(int(i), {})[column[col]] = (say(old), say(new))
check("the program's list of corrections is read whole", sum(len(f) for f in fixes.values()) == SOURCE.count("new CellFix(") - 1 and len(fixes) == 12, fixes)

check("a text reworded twice goes to the newest one at once: no chains in sheet_renamed.json", not [k for k, v in RENAMED.items() if v in RENAMED],
      [(k[:60], v[:60]) for k, v in RENAMED.items() if v in RENAMED])
former = {}      # { the text of today: [the texts it has had before] }
for old, new in RENAMED.items():
    former.setdefault(new, []).append(old)
now = {}      # { mount: (sheet key, { column: cell }) } of the catalog
for s in CATALOG["sheets"]:
    if s["key"] in SHEETS:
        for r in s["rows"]:
            row = dict(zip(s["columns"], r))
            if row[ID] in fixes:
                now[row[ID]] = (s["key"], row)
check("every corrected cell is what the catalog says now", all(now[i][1][c] == new for i, f in fixes.items() for c, (old, new) in f.items()),
      [(i, c, now[i][1][c], new) for i, f in fixes.items() for c, (old, new) in f.items() if now[i][1][c] != new])


def sheets(text=None, pick=0, **own):
    """Ready sheets as the program made them before; text - the translation, pick - which of the former tips stands there;
    own: {mount: {column: cell}} - what the player has written over."""
    out = []
    for key, (name, head) in SHEETS.items():
        rows = [head]
        for i, (k, row) in now.items():
            if k == key:
                was = dict(row, **{"Собрано?": "Нет", TRIES: 0})
                tips = former.get(row[TIP], [row[TIP]])
                if text:      # in another language only a translated one can stand there
                    tips = [text(x) for x in tips if text(x) != x] or [text(row[TIP])]
                was[TIP] = tips[pick]
                was.update({c: text(old) if text else old for c, (old, new) in fixes[i].items()})
                was.update(own.get("m%d" % i, {}))
                rows.append([was.get(c, "") for c in head])
        out.append({"name": name, "rows": rows})
    return out


def read(out):
    got = {}
    for s in out["sheets"]:
        head = s["rows"][0]
        for r in s["rows"][1:]:
            row = dict(zip(head, r))
            got[row["Маунт"]] = row
    return {i: got[row["Маунт"]] for i, (k, row) in now.items()}


for layout, pick in (("10", 0), ("11", -1)):      # the released program and the alpha
    up = run(sheets(pick=pick, m1040={TRIES: 12}), layout)
    got = read(up)
    wrong = [(i, c, got[i][c]) for i, f in fixes.items() for c, (old, new) in f.items() if got[i][c] != new]
    check("layout %s > the current one: every cell is corrected" % layout, up["changed"] is True and up["properties"].get("layout") == paths.LAYOUT and not wrong, (up["properties"], wrong))
    check("...with the farming tips of today, the attempts stay", all(got[i][TIP] == row[TIP] for i, (k, row) in now.items()) and got[1040][TRIES] == 12,
          [(i, got[i][TIP][:60]) for i, (k, row) in now.items() if got[i][TIP] != row[TIP]])
again = run(up["sheets"], paths.LAYOUT)
check("the second run changes nothing", again["changed"] is False)

got = read(run(sheets(m1040={RESET: "по средам"}, m304={DIFF: "25", ID: ""}, m1227={CHANCE: "0.2"}, m1481={TIP: "мой совет"}, m2119={ID: ""}), "10"))
check("the player's own words stay", got[1040][RESET] == "по средам" and got[304][DIFF] == "25" and str(got[1227][CHANCE]) == "0.2" and got[1481][TIP] == "мой совет",
      (got[1040][RESET], got[304][DIFF], got[1227][CHANCE], got[1481][TIP]))
check("...the other cells of the same rows are corrected; a row without the number is known by its mount", got[1481][RESET] == fixes[1481][RESET][1] and got[2119][RESET] == fixes[2119][RESET][1],
      (got[1481][RESET], got[2119][RESET]))

# the sheets of the characters hold copies of the difficulty (the addon reads it there) and of the way through a dungeon
CHAR = ["Пытался на этой неделе?", "Аддон", "Рейд", "Маунт", "Босс / достижение / сундук", DIFF, "Скип есть?", "Фармлю"]
CHAR_D = ["Пытался на этой неделе?", "Аддон", "Подземелье / активность", "Маунт", "Босс / достижение / условие", DIFF, "Скип / маршрут", "Фармлю"]
WAY = "Скип / маршрут"
head, boss, mine = now[304][1], "Босс / достижение / сундук", {}
way = [dict(zip(s["columns"], r)) for s in CATALOG["sheets"] if s["key"] == "dungeons" for r in s["rows"]]
way = [r for r in way if r[WAY] in former][0]
for lang, text in [("", lambda ru: ru), ("en", lambda ru: WORDS["content"].get(ru) or ru)]:
    def person(diff, path):
        return [{"name": "Рейды Мирна", "rows": [CHAR, ["Нет", "Wrath", head["Рейд"], head["Маунт"], head[boss], diff, "Да", True]]},
                {"name": "Подземелья Мирна", "rows": [CHAR_D, ["Нет", "Classic", way["Подземелье / активность"], way["Маунт"], way["Босс / достижение / условие"], way[DIFF], path, True]]}]
    old = former[way[WAY]][0] if not lang else way[WAY]      # in English only the Russian has changed there
    said = run(sheets(text if lang else None) + person(text(fixes[304][DIFF][0]), text(old)), "10", lang=lang or None)["sheets"]
    kept = run(sheets(text if lang else None) + person("25", "мой путь"), "10", lang=lang or None)["sheets"]
    mine[lang] = [[s["rows"][1][i] for s in out if s["name"] == n][0] for out in (said, kept) for n, i in (("Рейды Мирна", 5), ("Подземелья Мирна", 6))]
    check((lang or "ru") + ": the sheets of the characters are corrected too, their own words stay", mine[lang] == [fixes[304][DIFF][1], text(way[WAY]), "25", "мой путь"], mine[lang])

# a table in another language holds the translations of the program that made it
for lang in ("en", "de", "fr", "es", "pt"):
    def text(ru):
        return (WORDS["contentL10n"].get(lang) or {}).get(ru) or WORDS["content"].get(ru) or ru
    got = read(run(sheets(text), "10", lang=lang))
    wrong = [(i, c, got[i][c]) for i, f in fixes.items() for c, (old, new) in f.items() if got[i][c] != text(new) and got[i][c] != new]
    left = [(i, c, got[i][c]) for i, f in fixes.items() for c in f if CYRILLIC.search(str(got[i][c])) and not WORDS["words"].get(got[i][c], {}).get(lang)]
    tips = [(i, got[i][TIP][:70]) for i, (k, row) in now.items() if got[i][TIP] != text(row[TIP]) or CYRILLIC.search(got[i][TIP])]
    check(lang + ": the cells and the tips are corrected and translated", not wrong and not left and not tips, (wrong, left, tips))

# «Сводка»: tables made by 2.9.0 and later looked for the dungeon mounts no longer available in the wrong column
LEFT, GONE = '=COUNTIFS(%s!A2:A, "%s", %s!N2:N, "<>%s*")', '=COUNTIFS(%s!A2:A, "%s", %s!N2:N, "%s*")'


def summary(creator, gone=0, formulas=((2, 1), (2, 2), (2, 3), (2, 4)), lang=None):
    name = "Dungeons" if lang else "Подземелья"
    rows = [["Лист", "Всего строк", "Собрано", "Осталось", "Недоступно"], ["Рейды", 92, 0, 79, 13], [name, 68, 1, 67, gone]]
    out = run(sheets() + [{"name": "Сводка", "rows": rows, "formulas": [list(x) for x in formulas]}], "11", creator=creator, applied=True, lang=lang)
    return [(r["updateCells"]["start"]["rowIndex"], r["updateCells"]["start"]["columnIndex"], [v["userEnteredValue"]["formulaValue"] for v in r["updateCells"]["rows"][0]["values"]])
            for batch in out["applied"] for r in batch if "updateCells" in r and "COUNTIFS" in json.dumps(r)]


want = [(2, 3, [f % ("'Подземелья'", "Нет", "'Подземелья'", "Недоступ") for f in (LEFT, GONE)])]
said = [summary("2.9.0"), summary("2.11.0"), summary("2.10.7", lang="en")]
check("«Сводка»: the dungeon mounts no longer available are looked for in «Статус»", said == [want] * 3, said)
said = [summary("2.8.0"), summary(""), summary("2.10.7", gone=5), summary("2.10.7", formulas=((2, 1), (2, 3)))]
check("...not in older tables (Google moved the letter itself), nor where it works or the player has written his own", said == [[]] * 4, said)

ok = sum(c for _, c in checks)
print("\n%d/%d checks passed" % (ok, len(checks)))
sys.exit(ok != len(checks))
