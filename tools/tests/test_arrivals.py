"""2.11.0: mounts of the next game patch ("upcoming" in catalog.json). Their rows are neither in a new nor in a ready table until the
player's own mount journal has the mount; then they are added once, to the master sheets and to every character's sheets.

  python3 test_arrivals.py      (needs tools/cs_host/CollectionHost.exe)
"""
import json, os, re, subprocess, sys, tempfile
import paths

COLL = os.path.join(paths.HOSTS, "CollectionHost.exe")
CATALOG = json.load(open(os.path.join(paths.PROGRAM, "catalog.json"), encoding="utf-8"))
WORDS = json.load(open(os.path.join(paths.PROGRAM, "sheet-i18n.json"), encoding="utf-8"))
UPCOMING = CATALOG["upcoming"]
TMP = tempfile.mkdtemp(prefix="mss-arr-")
RAID, DUNGEON = 3045, 3079
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def run(mode, sheets=(), journal=(), props=None, lang=None, **game):
    path = os.path.join(TMP, "job.json")
    g = dict({"chars": [{"name": "Эйра", "realm": "Гордунни"}, {"name": "Мирна", "realm": "Гордунни"}], "journal": list(journal), "updated": 5}, **game)
    json.dump({"catalog": None, "mode": mode, "sheets": list(sheets), "properties": props or {}, "game": g, "lang": lang or ""},
              open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run(["mono", COLL, path], capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "replace"))
    return json.loads(p.stdout.decode("utf-8"))


def sheet(out, name):
    return [s for s in out["sheets"] if s["name"] == name][0]


def rows(out, name):
    s = sheet(out, name)["rows"]
    return [dict(zip(s[0], r)) for r in s[1:]]


def mounts(out, name):
    return [r["Маунт"] for r in rows(out, name)]


cat = {s["key"]: s for s in CATALOG["sheets"]}
col = {k: {c: i for i, c in enumerate(s["columns"])} for k, s in cat.items()}
new = {r[col[k]["ID в игре"]]: (k, r) for k in ("raids", "dungeons") for r in cat[k]["rows"] if r[col[k]["ID в игре"]] in UPCOMING}
check("every upcoming mount has a row of a raid, a dungeon or a rare",
      set(UPCOMING) == set(new) | {r[8] for r in cat["rare"]["rows"] if r[8] in UPCOMING}, (UPCOMING, sorted(new)))
name = {i: r[col[k]["Маунт"]] for i, (k, r) in new.items()}
before = {i: cat[k]["rows"][cat[k]["rows"].index(r) - 1][col[k]["Маунт"]] for i, (k, r) in new.items()}
PLACES = {RAID: ("Рейды", "Рейды Эйра", "Рейды Мирна"), DUNGEON: ("Подземелья", "Подземелья Эйра", "Подземелья Мирна")}

# ---------------------------------------------------------------- a new table
plain = run("create")
full = run("create", journal=UPCOMING)
check("a new table without them while the game has none", not [s for s in plain["sheets"] for r in s["rows"] if set(name.values()) & set(map(str, r))])
check("...with them in their places once the journal has them",
      all([m for m in mounts(full, s) if m not in name.values()] == mounts(plain, s) and mounts(full, s).count(name[i]) == 1
          for i in PLACES for s in PLACES[i])
      and all(mounts(full, PLACES[i][0])[mounts(full, PLACES[i][0]).index(name[i]) - 1] == before[i] for i in PLACES), mounts(full, "Подземелья")[-3:])
got = run("create", journal=UPCOMING, ids=[RAID])
check("...a collected one is marked and not on the characters' sheets",
      [r["Собрано?"] for r in rows(got, "Рейды") if r["Маунт"] == name[RAID]] == ["Да"] and name[RAID] not in mounts(got, "Рейды Эйра"))
mark = run("arrive", full["sheets"], UPCOMING)
check("...and has nothing to add later", mark["changed"] is False and not mark["applied"] and mark["properties"].get("arrived") == "3045/3079", mark["properties"])

# ---------------------------------------------------------------- a ready table
none = run("arrive", plain["sheets"], [6, 7], {"collectionChecked": "17"})
check("a ready table: nothing until the journal has them", none["changed"] is False and not none["applied"] and "arrived" not in none["properties"], none["properties"])
came = run("arrive", plain["sheets"], [6, *UPCOMING], {"collectionChecked": "17"})
check("the rows go to the end of the sheets", came["changed"] is True and all(mounts(came, s)[-1] == name[i] for i in PLACES for s in PLACES[i]),
      [mounts(came, s)[-1] for i in PLACES for s in PLACES[i]])
check("...one per sheet, the others stay as they were",
      all(sheet(came, s["name"])["rows"][:len(s["rows"])] == s["rows"] and
          len(sheet(came, s["name"])["rows"]) - len(s["rows"]) == sum(s["name"] in p for p in PLACES.values()) for s in plain["sheets"]))
same = [(r, w) for i in PLACES for s in PLACES[i] for r, w in [(rows(came, s)[-1], [x for x in rows(full, s) if x["Маунт"] == name[i]][0])]]
check("...with the cells a new table has", all(r == w for r, w in same), [x for x in same if x[0] != x[1]])
s = sheet(came, "Подземелья")
last, chance = len(s["rows"]) - 1, s["rows"][0].index("Шанс за все попытки")
check("...the chance is a formula of its own row", [last, chance] in s["formulas"] and re.search(r'"=[^"]*\b[A-Z]+%d\b' % (last + 1), json.dumps(came["applied"])) is not None,
      s["formulas"][-2:])
check("the collection and the statistics are checked again", came["properties"].get("arrived") == "3045/3079" and
      came["properties"].get("collectionChecked") == "0", came["properties"])
again = run("arrive", came["sheets"], UPCOMING, came["properties"])
check("the second time nothing", again["changed"] is False and not again["applied"])
for x in came["sheets"]:
    if x["name"] == "Рейды":
        x["rows"].pop()
check("a row the player has deleted does not come back", run("arrive", came["sheets"], UPCOMING, came["properties"])["changed"] is False)
one = run("arrive", plain["sheets"], [RAID])
two = run("arrive", one["sheets"], UPCOMING, one["properties"])
check("one after the other", one["properties"]["arrived"] == "3045" and name[DUNGEON] not in mounts(one, "Подземелья") and
      two["properties"]["arrived"] == "3045/3079" and mounts(two, "Подземелья").count(name[DUNGEON]) == 1 and mounts(two, "Рейды").count(name[RAID]) == 1)

# ---------------------------------------------------------------- tables that differ
def edit(sheets, name, change):
    out = json.loads(json.dumps(sheets, ensure_ascii=False))
    s = [x for x in out if x["name"] == name][0]
    s["rows"] = change(s["rows"])
    s["formulas"] = []
    return out


hand = edit(plain["sheets"], "Рейды", lambda r: r + [[name[RAID] if c == "Маунт" else "" for c in r[0]]])
check("a row the player has added by hand is not doubled", mounts(run("arrive", hand, UPCOMING), "Рейды").count(name[RAID]) == 1)
moved = run("arrive", edit(plain["sheets"], "Подземелья", lambda r: [list(reversed(x)) for x in r]), UPCOMING)
check("columns moved: every value under its header", {k: v for k, v in rows(moved, "Подземелья")[-1].items() if k != "Шанс за все попытки"}
      == {k: v for k, v in rows(came, "Подземелья")[-1].items() if k != "Шанс за все попытки"}, rows(moved, "Подземелья")[-1])
spill = run("arrive", edit(plain["sheets"], "Рейды", lambda r: r + [["" for _ in r[0]]] * 7), UPCOMING)
check("blank rows under the table (the column of attempts left spills there): right after the last filled one",
      len(sheet(spill, "Рейды")["rows"]) == len(sheet(plain, "Рейды")["rows"]) + 1, len(sheet(spill, "Рейды")["rows"]))
# a column of the player's own in the middle, with a formula drawn down below the table (it shows nothing there)
own = run("arrive", edit(plain["sheets"], "Рейды", lambda r: [x[:3] + [["Заметка", "моё"][n > 0] if n < len(r) else ""] + x[3:] for n, x in enumerate(r + [["" for _ in r[0]]] * 3)]), UPCOMING)
at = len(sheet(plain, "Рейды")["rows"])
cells = [q["updateCells"] for b in own["applied"] for q in b if "updateCells" in q and q["updateCells"].get("start", {}).get("rowIndex") == at]
sid = [c["start"]["sheetId"] for c in cells if name[RAID] in json.dumps(c, ensure_ascii=False)][0]
wrote = [(c["start"]["columnIndex"], len(c["rows"][0]["values"])) for c in cells if c["start"]["sheetId"] == sid]
check("a column of the player's own is not written over, not even with nothing",
      wrote == [(0, 3), (4, len(sheet(plain, "Рейды")["rows"][0]) - 3)] and mounts(own, "Рейды")[-1] == name[RAID] and rows(own, "Рейды")[-1]["Заметка"] in ("", None),
      (wrote, rows(own, "Рейды")[-1]))
# a header with a note is still ours, unless the exact one is there too: then the column is the player's
def note(r):
    return [["Маунт (название)" if v == "Маунт" else v for v in r[0]]] + r[1:]


noted = run("arrive", edit(edit(plain["sheets"], "Рейды", note), "Рейды Мирна", note), UPCOMING)
check("«Маунт (название)»: the new row has its mount there", [rows(noted, s)[-1]["Маунт (название)"] for s in ("Рейды", "Рейды Мирна")] == [name[RAID]] * 2,
      [rows(noted, s)[-1] for s in ("Рейды", "Рейды Мирна")])
both = run("arrive", edit(edit(plain["sheets"], "Рейды", lambda r: [["Маунт (мой)", *r[0]]] + [["моё", *x] for x in r[1:]]), "Рейды Мирна",
                          lambda r: [["Маунт (мой)", *r[0]]] + [["моё", *x] for x in r[1:]]), UPCOMING)
check("...beside «Маунт» it is a column of the player's own, on a character's sheet too", [(rows(both, s)[-1]["Маунт"], rows(both, s)[-1]["Маунт (мой)"] or "") for s in ("Рейды", "Рейды Мирна")]
      == [(name[RAID], "")] * 2, [rows(both, s)[-1] for s in ("Рейды", "Рейды Мирна")])
at = 100 + [x["name"] for x in plain["sheets"]].index("Рейды Мирна")
lists = [q["setDataValidation"]["range"]["startColumnIndex"] for b in both["applied"] for q in b if q.get("setDataValidation", {}).get("range", {}).get("sheetId") == at]
check("...the list «Нет / Да» goes to its own column, wherever it stands", lists[:1] == [1], lists)
gone = [x for x in plain["sheets"] if x["name"] not in ("Подземелья", "Подземелья Мирна")]
part = run("arrive", gone, UPCOMING)
import copy
odd = copy.deepcopy(plain["sheets"])
for x in odd:
    if x["name"] == "Рейды":
        x["rows"][0] = ["Награда" if v == "Маунт" else v for v in x["rows"][0]]
first = run("arrive", odd, UPCOMING)
for x in first["sheets"]:
    if x["name"] == "Рейды":
        x["rows"][0] = ["Маунт" if v == "Награда" else v for v in x["rows"][0]]
second = run("arrive", first["sheets"], UPCOMING, props=first["properties"])
check("a renamed column: the row waits until the sheet is ours again", str(RAID) not in (first["properties"].get("arrived") or "") and mounts(second, "Рейды")[-1] == name[RAID],
      (first["properties"].get("arrived"), mounts(second, "Рейды")[-1]))
check("a deleted sheet is not missed", part["changed"] is True and mounts(part, "Рейды")[-1] == name[RAID] and part["properties"]["arrived"] == "3045/3079")

for lang in ("en", "de", "fr", "es", "pt"):
    made = run("create", lang=lang)
    out = run("arrive", made["sheets"], UPCOMING, lang=lang)
    want = run("create", journal=UPCOMING, lang=lang)
    old = {s["name"]: len(s["rows"]) for s in made["sheets"]}
    fresh = {s["name"]: s["rows"][old[s["name"]]:] for s in out["sheets"] if len(s["rows"]) > old[s["name"]]}
    known = {s["name"]: s["rows"] for s in want["sheets"]}
    check(lang + ": the same row as in a new table of this language", len(fresh) == 6 and all(len(r) == 1 and r[0] in known[s] for s, r in fresh.items())
          and not any(re.search("[а-яё]", str(c), re.I) for r in fresh.values() for h, c in zip(known["Рейды"][0], r[0]) if h in ("Маунт", "Рейд")),
          {k: (v, [x for x in known[k] if x[3] == v[0][3]]) for k, v in fresh.items() if v[0] not in known[k]})

ok = sum(c for _, c in checks)
print("\n%d/%d checks passed" % (ok, len(checks)))
sys.exit(ok != len(checks))
