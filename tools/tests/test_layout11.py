"""2.11.0: spreadsheet layout 11 - the rares of the warfront zones give loot once per warfront cycle, not once a day: the word in
"Сброс / частота" and the farming tip change in a ready table, in any language; what the player has written himself stays.

  python3 test_layout11.py      (needs tools/cs_host/CollectionHost.exe)
"""
import json, os, re, subprocess, sys, tempfile
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
CATALOG = json.load(open(os.path.join(paths.PROGRAM, "catalog.json"), encoding="utf-8"))
RENAMED = json.load(open(os.path.join(paths.ROOT, "tools", "i18n", "sheet_renamed.json"), encoding="utf-8"))
WORDS = json.load(open(os.path.join(paths.PROGRAM, "sheet-i18n.json"), encoding="utf-8"))
TMP = tempfile.mkdtemp(prefix="mss-l11-")
FRONTS = {1173, 1174, 1180, 1182, 1183, 1185, 1199, 1200, 1203, 1205}
CYCLE = "Раз в цикл фронта"
CYRILLIC = re.compile("[а-яё]", re.I)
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
old_tip = {v: k for k, v in RENAMED.items()}
check("the catalog names the cycle at the ten rares of both zones and nowhere else", {i for i, r in cat.items() if r[4] == CYCLE} == FRONTS)
check("...and their tips speak of the cycle, not of a day", all("цикл" in cat[i][5] and "раз в день" not in cat[i][5] for i in FRONTS))
check("...two of them only for one side and while it holds the zone",
      "Орды и только" in cat[1173][5] and "Альянса и только" in cat[1174][5], (cat[1173][5], cat[1174][5]))


def row(i, every="Ежедневно", tip=None, attempts=0, with_id=True):
    r = cat[i]
    return ["Нет", r[0], r[1], r[2], r[3], every, "", tip or old_tip.get(r[5], r[5]), r[6], attempts, "", r[7], i if with_id else ""]


others = [i for i in cat if i not in FRONTS]
before = [row(i, attempts=12 if i == 1180 else 0) for i in sorted(FRONTS)] + [row(i, cat[i][4], cat[i][5]) for i in others]
at = {r[12]: r for r in before}
at[1200][5] = "когда придётся"
at[1203][7] = "мой совет"
at[1185][12] = ""          # a row the player has added himself: known by its mount
up = run({"sheets": [{"name": "Редкие монстры", "rows": [RARE] + before}], "properties": {"layout": "10"}})
rows = {r[3]: r for r in up["sheets"][0]["rows"][1:]}
name = {i: r[2] for i, r in cat.items()}
check("layout 10 > the current one", up["changed"] is True and up["properties"].get("layout") == paths.LAYOUT and int(paths.LAYOUT) >= 11, up["properties"])
kama = rows[name[1180]]
check("the word and the tip are new, the attempts stay", kama[5] == CYCLE and kama[7] == cat[1180][5] and kama[9] == 12, kama)
check("a row without the number is known by the mount", rows[name[1185]][5] == CYCLE, rows[name[1185]])
check("the player's own words stay", rows[name[1200]][5] == "когда придётся" and rows[name[1203]][7] == "мой совет" and rows[name[1203]][5] == CYCLE,
      (rows[name[1200]], rows[name[1203]]))
check("no other rare changes", all(rows[name[i]][5] == cat[i][4] and rows[name[i]][7] == cat[i][5] for i in others))
again = run({"sheets": up["sheets"], "properties": {"layout": paths.LAYOUT}})
check("the second run changes nothing", again["changed"] is False)

# a table in another language holds the translations of the program that made it
for lang in ("en", "de", "fr", "es", "pt"):
    word = WORDS["words"][CYCLE].get(lang)
    def text(ru):
        return (WORDS["contentL10n"].get(lang) or {}).get(ru) or WORDS["content"].get(ru) or ru
    old, new = text(old_tip[cat[1180][5]]), text(cat[1180][5])
    got = run({"sheets": [{"name": "Редкие монстры", "rows": [RARE, row(1180, tip=old)]}], "properties": {"layout": "10"}, "lang": lang})["sheets"][0]["rows"][1]
    check(lang + ": the word is translated, the tip in the table changes too",
          word and not CYRILLIC.search(word + old + new) and old != new and got[7] == new and got[5] == CYCLE, (word, old, new, got))

ok = sum(c for _, c in checks)
print("\n%d/%d checks passed" % (ok, len(checks)))
sys.exit(ok != len(checks))
