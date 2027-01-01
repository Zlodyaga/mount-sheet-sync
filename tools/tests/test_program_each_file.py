"""2.11.0: what a function-by-function review of every program file found - own sheets of the player, characters called like a column, a game
client whose language changed, an answer of Google's that never came, copies cut short.

  python3 test_program_each_file.py      (needs tools/cs_host/EachFileHost.exe)
"""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

import paths

hits = {}


class Google(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        mark = [{"metadataId": i, "metadataKey": "mountSheetSync.resetAt", "metadataValue": v} for i, v in ((9, "new"), (7, "old"))]
        self.answer(200, {"properties": {"title": "x"}, "developerMetadata": mark})

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        name = self.path.split("/")[-1].split(":")[0]
        hits[name] = hits.get(name, 0) + 1
        code = 504 if name == "twice" else int(name[-3:]) if hits[name] == 1 else 200
        self.answer(code, {})


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Google)
threading.Thread(target=server.serve_forever, daemon=True).start()
p = subprocess.run(["mono", os.path.join(paths.HOSTS, "EachFileHost.exe"), tempfile.mkdtemp(prefix="mss-each-")], capture_output=True,
                   env=dict(os.environ, MSS_GOOGLE_TEST="http://127.0.0.1:%d" % server.server_port))
server.shutdown()
if p.returncode != 0:
    print(p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"))
    sys.exit(1)
r = json.loads(p.stdout.decode("utf-8-sig"))
checks = []


def check(name, key, want):
    ok = r.get(key) == want
    checks.append(ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "\n     %s = %r, must be %r" % (key, r.get(key), want)))


check("«Да» on a sheet of the player's own does not take the mount off a character's sheet", "archive", 1)
check("a new mount: «Собрано?» on his own sheet is marked, «Собрано для друга» is not", "collected", "Да|Да|Нет")
check("...the comparison with the collection does the same, and now the row goes", "compared", "Да|Да|Нет|0")
check("...a friend's mounts with a «Собрано?» of their own are his business", "friend", "Нет")
check("a mount added to «Выпавшие маунты» is a change", "dropIsChange", "1|True")
check("a renamed character does not come back from the journal under the old name", "renamed", "Nova,Old")
check("mounts are called as in the newest file, whatever is read first", "names", "Синий дракон" * 2 + "!" + "|" + "Синий дракон" * 2 + "!")
check("braces and quotes in a name the player typed; a damaged record is lost alone", "braces", "Босс {10%};Босс \"x\" };Третий;Четвёртый")
check("«update the addon» appears in the menu by itself", "addonNote", 2)
check("a world boss: a formula of the player's stays, the row is found", "worldFormula", "already|False")
check("a character called «Собрано»: the tick goes to him, not to the collection", "wordName", "Нет|True")
check("...and the weekly reset takes only his tick off", "wordReset", "Да|False")
check("...also when the player gave «Источник» another name", "wordReset2", "Да")
check("a formula in «Последнее убийство» stays", "rareFormula", "своё")
check("an English table: characters called Mount and Status keep their names", "englishName",
      "Маунт|Босс / достижение / сундук|Источник|Mount|Status|True|True")
check("no «Пытался…» on the sheet: the player's notes are not written over, the answer says why", "noColumn",
      "|not_found|на листе персонажа нет колонки «Пытался на этой неделе?»")
check("a new mount of the game also comes to a sheet whose «Пытался…» was renamed", "arrived", "2|True")
check("a renamed column of the common sheet: a plain message instead of a crash", "noType",
      "SyncException: на листе «Raids» нет колонки «Source type» — верните ей это название")
check("the copy into a new table after the game's language changed: attempts, mark and «Фармлю»", "exportLanguage",
      "Mimirons Kopf|Mimiron's Head|42|Да|False")
check("...two sources of one mount do not mix", "exportSources", "7|9")
check("...a character called «Собрано»: his tick, not the mount's «Собрано?»", "exportWord", "Нет|True")
check("a mount by its name in any language", "mountByName", "304|304|0")
check("rows removed, no answer from Google: the request is not sent again", "delete504", "GoogleApiException")
check("...«too many requests» is repeated: it was not done", "delete429", "")
check("...a column inserted: not sent again", "insert503", "GoogleApiException")
check("...a request that does no harm twice is repeated", "format503", "")
check("...with a sheet removed in it too: Google refuses the second one", "sheet503", "")
check("a property written twice: always the later one", "property", "new|True")
check("...not written, or so it seems: the table is read anew", "propertyError", "True|False")
check("--set-attempts: no number - the counter stays", "setAttempts", "0:42|0:42|0:42|0:43|0:43")
check("a daily copy without sheets is not put over the data", "badCopy", "SyncException|SyncException|SyncException|True")
check("...a whole one is", "goodCopy", True)
check("seven daily copies are kept, a file of the player's next to them too", "copies", "True|7")
check("the move to another folder broke off: the old one stays in use, the half of a copy is not taken for data", "moveFails", "True|False|False")
check("...the next time everything is copied again", "moveAgain", '{"now":1}|True|True|0')
check("...a folder with its own data is taken as it is", "moveKeeps", 'True{"own":1}')
check("no answer to a sending: not in the table - send again; there - do not; the cell was edited - send", "recall", "send0|31|send0")
check("...the mount is looked for by name when rows have moved", "recallMoved", "send0|31")
check("...without the «Попыток» column nothing is known: send", "recallGone", True)
check("the list of a sending under way moves with the list of the sent, a stranger's does not stay", "sendingMoves", "newnow|False|FalseFalse")
check("striped colours over striped colours are left out, the rest goes", "bands", "+--++-|++-|+-+|++-|++|++|-")
counts = {"delete504": 1, "delete429": 2, "insert503": 1, "format503": 2, "sheet503": 2}
r["hits"] = {k: hits.get(k) for k in counts}
check("requests sent to Google", "hits", counts)
print("\n%d/%d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
