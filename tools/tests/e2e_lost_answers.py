"""2.11.0: the connection breaks (or the computer goes off) right when something is written to the Google sheet. Google may have done it or
not - the program does not know. A kill must not be counted twice, a row of another mount must not go, an old table must still get its
new look. Found by running random evenings against a Google that fails. And two refusals of Google's that would come at every start.

  python3 e2e_lost_answers.py <MountSheetSync.exe> <MountSheetSync-2.1-test.exe>
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import paths

EXE, OLD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
W = paths.work("e2e_lost")
PORT = 18951
BASE = "http://127.0.0.1:%d" % PORT
NOW = int(time.time())
VALUES = "/values:batchUpdate"
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


shutil.rmtree(W, ignore_errors=True)
DATA = os.path.join(W, "data")
WOW = os.path.join(W, "WoW")
SV = os.path.join(WOW, "_retail_", "WTF", "Account", "ACC1", "SavedVariables")
ADDON = os.path.join(WOW, "_retail_", "Interface", "AddOns", "MountSheetSync")
for d in (DATA, SV, ADDON):
    os.makedirs(d)
open(os.path.join(ADDON, "MountSheetSync.toc"), "w").write("## Interface: 120105\n")
BROWSER = os.path.join(W, "browser.txt")
json.dump({"wowPath": WOW, "pollSeconds": 2, "mode": "google"}, open(os.path.join(DATA, "settings.json"), "w"))
ENV = dict(os.environ, MSS_GOOGLE_TEST=BASE, MSS_BROWSER_LOG=BROWSER, LANG="C.UTF-8", MSS_SYSTEM_LANG="ru", MSS_WOW_RUNNING="1")
for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "no_proxy", "NO_PROXY"):
    ENV.pop(k, None)
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
MONO = [] if os.name == "nt" else ["mono"]
mock = subprocess.Popen([sys.executable, os.path.join(HERE, "mock_google.py"), str(PORT), os.path.join(W, "mock_state.json"), os.path.join(W, "mock.log")])
time.sleep(0.8)


def control(**body):
    req = urllib.request.Request(BASE + "/__control", data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    OPENER.open(req, timeout=20).read()


def books():
    return json.loads(OPENER.open(BASE + "/__state", timeout=20).read().decode("utf-8"))["spreadsheets"]


def run(*args, exe=EXE):
    p = subprocess.run(MONO + [exe, "--data", DATA] + list(args), env=ENV, capture_output=True, timeout=180)
    return paths.out_text(p.stdout + p.stderr)


def login():
    proc = subprocess.Popen(MONO + [EXE, "--data", DATA, "--google-login"], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    deadline = time.time() + 60
    while time.time() < deadline and proc.poll() is None:
        if os.path.exists(BROWSER) and open(BROWSER, encoding="utf-8").read().strip():
            try:
                OPENER.open(open(BROWSER, encoding="utf-8").read().strip().splitlines()[-1], timeout=20).read()
            except urllib.error.HTTPError:
                pass
            break
        time.sleep(0.2)
    proc.communicate(timeout=60)
    return proc.returncode


def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(v, list):
        return "{\n" + "".join(lua(x) + ",\n" for x in v) + "}"
    return "{\n" + "".join("[%s] = %s,\n" % (lua(k), lua(x)) for k, x in v.items()) + "}"


CHARS = {n + "-Ревущий фьорд": {"name": n, "realm": "Ревущий фьорд", "class": c, "classFile": f, "level": 90, "seen": NOW}
         for n, c, f in (("Эйра", "Охотница", "HUNTER"), ("Мирна", "Жрица", "PRIEST"))}
kills, drops, moment = [], {}, [NOW]


def kill(boss, diff, place, **more):
    kills.append(dict({"id": "K%d" % (len(kills) + 1), "time": NOW - 3000 + 60 * len(kills), "char": "Эйра", "realm": "Ревущий фьорд", "charKey": "Player-1-A",
                       "source": "encounter", "boss": boss, "kind": "raid", "difficultyID": diff, "weekEnd": NOW + 3 * 86400, "instance": place}, **more))
    save()


def save():
    with open(os.path.join(SV, "MountSheetSync.lua"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\nMountSheetSyncDB = " + lua({"version": 1, "chars": CHARS, "kills": kills, "drops": drops, "collection": {
            "updated": moment[0], "locale": "ruRU", "journal": 2, "collected": 0, "names": [], "ids": [], "mounts": []}}) + "\n")


class Table:
    """The spreadsheet as it is now."""

    def __init__(self):
        self.book = books()[SID]

    def sheet(self, title):
        return [s for s in self.book["sheets"] if s["title"] == title][0]

    def column(self, title, head):
        return [int(k.split(",")[1]) for k, v in self.sheet(title)["cells"].items() if k.startswith("0,") and v.get("stringValue") == head][0]

    def value(self, title, mount, head):
        s, c = self.sheet(title)["cells"], self.column(title, "Маунт")
        r = [k.split(",")[0] for k, v in s.items() if k.endswith(",%d" % c) and v.get("stringValue") == mount][0]
        v = s.get("%s,%d" % (r, self.column(title, head)), {})
        return v.get("stringValue", v.get("numberValue"))

    def mounts(self, title):
        s, c = self.sheet(title)["cells"], self.column(title, "Маунт")
        return [s["%d,%d" % (r, c)]["stringValue"] for r in range(1, self.sheet(title)["rows"]) if s.get("%d,%d" % (r, c), {}).get("stringValue")]

    def layout(self):
        return [m["metadataValue"] for m in self.book["devmeta"] if m["metadataKey"] == "mountSheetSync.layout"]


def sent():
    """Kills the program considers sent, and the list of a sending under way."""
    done = ""
    for f in glob.glob(os.path.join(DATA, "sent-ids-google*.txt")):
        done += open(f, encoding="utf-8-sig").read()
    return [k["id"] for k in kills if k["id"] + "\t" in done], len(glob.glob(os.path.join(DATA, "*.sending")))


AGAIN = "Прошлая отправка дошла до таблицы"
try:
    save()
    check("sign-in", login() == 0)
    run("--create-sheet")
    SID = list(books())[0]
    run("--once")

    # ---------------------------------------------------------------- written, and the answer never came
    kill("Сильвана Ветрокрылая", 16, "Святилище Господства")
    control(lose={"end": VALUES, "done": True})
    out = run("--once")
    t = Table()
    check("the kill is written, its answer is lost: the program does not know yet", t.value("Рейды", "Отмщение", "Попыток") == 1
          and sent() == ([], 1) and "нет связи с Google" in out, (t.value("Рейды", "Отмщение", "Попыток"), sent(), out[-600:]))
    out = run("--once")
    t = Table()
    check("the next pass sees it in the table: one attempt, not two", t.value("Рейды", "Отмщение", "Попыток") == 1 and AGAIN in out,
          (t.value("Рейды", "Отмщение", "Попыток"), out[-600:]))
    check("...the mark is there, the kill counts as sent", t.value("Рейды Эйра", "Отмщение", "Пытался на этой неделе?") == "Да" and sent() == (["K1"], 0), sent())
    out = run("--once")
    check("...and that is the end of it", Table().value("Рейды", "Отмщение", "Попыток") == 1 and AGAIN not in out, out[-400:])

    # ---------------------------------------------------------------- the connection broke before Google did anything
    kill("Король-лич", 6, "Цитадель Ледяной Короны")
    control(lose={"end": VALUES, "done": False})
    run("--once")
    check("the kill did not get through", not Table().value("Рейды", "Непобедимый", "Попыток") and sent() == (["K1"], 1), (Table().value("Рейды", "Непобедимый", "Попыток"), sent()))
    out = run("--once")
    check("...the next pass sends it", Table().value("Рейды", "Непобедимый", "Попыток") == 1 and sent() == (["K1", "K2"], 0) and AGAIN not in out,
          (Table().value("Рейды", "Непобедимый", "Попыток"), sent(), out[-600:]))

    # ---------------------------------------------------------------- two kills in one sending, the second needs a new column
    heads = lambda t: [v.get("stringValue") for k, v in t.sheet("Рейды Эйра")["cells"].items() if k.startswith("0,")]
    tries = lambda *names: [Table().value("Рейды", n, "Попыток") for n in names]
    kill("Ал'акир", 4, "Трон Четырех Ветров")
    kill("Госпожа Сашж'ин", 15, "Гробница Саргераса")
    kill("Малигос", 4, "Око Вечности", kind="mount", mount="Лазурный дракон", mountID=246, source="mount")
    control(lose={"end": SID + ":batchUpdate", "has": "N/H/M", "done": True})
    out = run("--once")
    check("the connection breaks at a new column: neither kill is half written", "N/H/M" in heads(Table()) and tries("Дракон южного ветра", "Червь бездны") == [0, 0]
          and "нет связи с Google" in out, (tries("Дракон южного ветра", "Червь бездны"), out[-600:]))
    control(lose={"end": SID + ":batchUpdate", "has": "Лазурный дракон", "done": False})
    out = run("--once")
    t = Table()
    check("...the next pass: each kill once, one column", tries("Дракон южного ветра", "Червь бездны") == [1, 1] and heads(t).count("N/H/M") == 1
          and t.value("Рейды Эйра", "Червь бездны", "N/H/M") == "H", (tries("Дракон южного ветра", "Червь бездны"), heads(t), out[-600:]))
    check("a dropped mount: its row on «Выпавшие маунты» did not get through, the kills of the sending are not counted again",
          t.value("Рейды", "Лазурный дракон", "Собрано?") == "Да" and t.mounts("Выпавшие маунты") == [] and sent() == ([k["id"] for k in kills], 0), (t.mounts("Выпавшие маунты"), sent()))
    drops["246"] = {"n": 3, "time": NOW - 600}
    moment[0] += 60
    save()
    out = run("--once")
    check("...the row comes with the next look at the collection", Table().mounts("Выпавшие маунты") == ["Лазурный дракон"] and tries("Дракон южного ветра", "Червь бездны") == [1, 1], out[-600:])

    # ---------------------------------------------------------------- the row of a collected mount goes, and the answer is lost
    t = Table()
    before = {n: t.mounts(n) for n in ("Рейды Эйра", "Рейды Мирна")}
    gone = before["Рейды Эйра"][4]
    s, c = t.sheet("Рейды"), t.column("Рейды", "Маунт")
    row = [k.split(",")[0] for k, v in s["cells"].items() if k.endswith(",%d" % c) and v.get("stringValue") == gone][0]
    s["cells"]["%s,%d" % (row, t.column("Рейды", "Собрано?"))] = {"stringValue": "Да"}   # the player has marked it by hand
    control(setBook=t.book)
    kill("Сильвана Ветрокрылая", 16, "Святилище Господства")
    control(lose={"end": SID + ":batchUpdate", "has": "deleteDimension", "done": True})
    out = run("--once")
    t = Table()
    for n in before:
        check("a collected mount, the answer is lost: «%s» loses its row and no other" % n, t.mounts(n) == [m for m in before[n] if m != gone],
              ([m for m in before[n] if m not in t.mounts(n)], gone))
    check("...the program said the connection had failed", "Убрать строки собранных маунтов с листов персонажей не получилось" in out, out[-600:])
    check("...the kill of the same pass is marked in the right row", t.value("Рейды", "Отмщение", "Попыток") == 2
          and t.value("Рейды Эйра", "Отмщение", "Пытался на этой неделе?") == "Да", (t.value("Рейды", "Отмщение", "Попыток"), out[-600:]))

    # ---------------------------------------------------------------- the last mount of a sheet whose empty rows he has removed
    t = Table()
    s = t.sheet("Рейды Эйра")
    for k in [k for k in s["cells"] if int(k.split(",")[0]) > 1]:
        del s["cells"][k]
    s["rows"] = 2
    last, other = t.mounts("Рейды Эйра")[0], t.mounts("Подземелья Эйра")[0]
    for title, mount in (("Рейды", last), ("Подземелья", other)):
        s, c = t.sheet(title), t.column(title, "Маунт")
        for k in [k for k, v in s["cells"].items() if k.endswith(",%d" % c) and v.get("stringValue") == mount]:
            s["cells"]["%s,%d" % (k.split(",")[0], t.column(title, "Собрано?"))] = {"stringValue": "Да"}
    control(setBook=t.book)
    kill("Сильвана Ветрокрылая", 16, "Святилище Господства")
    out = run("--once")
    t = Table()
    check("the last mount of a sheet: Google does not let all its rows go, one is added", t.mounts("Рейды Эйра") == [] and other not in t.mounts("Подземелья Эйра")
          and "не получилось" not in out, (t.mounts("Рейды Эйра"), other, out[-700:]))

    # ---------------------------------------------------------------- an old table where the last rows were cleared, not deleted
    shutil.rmtree(DATA)
    os.makedirs(DATA)
    os.remove(BROWSER)
    json.dump({"wowPath": WOW, "pollSeconds": 2, "mode": "google"}, open(os.path.join(DATA, "settings.json"), "w"))
    del kills[:]
    save()
    have = set(books())
    login()
    run("--create-sheet", exe=OLD)
    SID = [k for k in books() if k not in have][0]
    t = Table()
    s = t.sheet("Рейды Эйра")
    last = max(int(k.split(",")[0]) for k, v in s["cells"].items() if v.get("stringValue"))
    for k in [k for k in s["cells"] if k.startswith("%d," % last)]:
        del s["cells"][k]                 # Delete on the keyboard: the row stays, its striped colours too
    control(setBook=t.book)
    out = run("--once")
    t = Table()
    check("the striped colours are there already: Google's refusal does not stop the new look", t.layout() == [paths.LAYOUT] and "Обновить вид таблицы не получилось" not in out,
          (t.layout(), out[-900:]))
    check("...and the new mounts have come", len(t.mounts("Рейды Эйра")) > last, (len(t.mounts("Рейды Эйра")), last))
finally:
    mock.terminate()

failed = [n for n, ok in checks if not ok]
print("%d/%d checks passed" % (len(checks) - len(failed), len(checks)))
sys.exit(1 if failed else 0)
