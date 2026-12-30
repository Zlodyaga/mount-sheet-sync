"""Standalone vs a synthetic LocalBook, plus Lua-only regressions."""
import json
import os
from pathlib import Path
import shutil
import sys
from addon_env import start

env = start(with_sheet=False)
L, check = env.L, env.check
UPCOMING = json.loads((Path(__file__).resolve().parents[2] / "program" / "catalog.json").read_text(encoding="utf-8"))["upcoming"]
for i in UPCOMING:   # the snapshot's player has them in the journal too
    L.execute("MOCK.mounts[%d] = { 'Mount %d', %d }" % (i, i, 900000 + i))
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
alt = s.GetAllRemaining()[2]
function available(name)
  for _, row in ipairs(s.GetSummary()) do
    for _, n in ipairs(row.names) do if n == name then return true end end
  end
end
function find(rows,id)
  for _,m in ipairs(rows) do if m.id == id then return m end end
end
raid = find(s.CATALOG.items,168)
world = find(s.CATALOG.mounts,473)
""")
# Не заходил после сброса - значит, никого и не убил: цели доступны, как после сброса недели программой.
L.execute("""
for key, c in pairs(db.chars) do if key ~= s.GetPlayer().key then c.seen = time() - 8*86400 end end
s.BuildStandalone()
alt = s.GetAllRemaining()[2]
""")
check("boss hint counts an alt not seen since the reset", L.eval("s.BossHint(world.boss)[1].left == #s.ListCharacters()"),
      L.eval("s.BossHint(world.boss)[1].left"))
check("alt not seen since the reset has a full list", L.eval("(alt.r.left or 0) > 0"))
check("alt not seen since the reset is available", L.eval("available(alt.name)"))
L.execute("""
db.chars = {["Example-Realm"]={name="Example",realm="Realm",seen=time(),guid="A"},
            ["Example-Other"]={name="Example",realm="Other",seen=time(),guid="B"}}
db.standalone.active=nil
MountSheetSyncSheet={chars={{name="Example-Other",keys={s.Norm("Example-Other")},off={}},
                            {name="Example",keys={s.Norm("Example")},off={raid}}}}
db.mode="local"
s.StartMode()
""")
check("realm overrides short name", L.eval("not next(db.standalone.off.B or {}) and next(db.standalone.off.A) ~= nil"))
L.execute("""
db.chars["Example-Other"]=nil
db.collection={ids={473,307}}
s.BuildStandalone()
s.LocalEdit(raid,12)
""")
win = Path(os.environ.get("WINDIR", "")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
if win.exists() or (shutil.which("mcs") and shutil.which("mono")):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "catalog"))
    from addon_catalog import snapshot
    r = env.g.raid
    book = snapshot(r.mount, r.boss, r.diff, env.g.world.mount, L.eval("find(s.CATALOG.rewards,307).mount"))
    local = env.g.MountSheetSyncSheet

    def rows(data, key):
        seq = data.chars[1][key] if key in ("items", "off") else data[key]
        return sorted((m.id or 0, m.kind or "", m.boss or "", m.diff or "", m.mount or "",
                       m.n or 0, bool(m.got), m.ach or 0, bool(m.sep), str(m.every)) for m in (seq[i] for i in range(1, len(seq or [])+1)))

    check("characters", len(book.chars) == len(local.chars) == 1 and book.chars[1].name == local.chars[1].name)
    for key in ("items", "off", "mounts", "had", "rewards"):
        a, b = rows(book,key), rows(local,key)
        check(key, a == b, (len(a),len(b),list(set(a)^set(b))[:3]))
else:
    print("SKIP LocalBook (needs Framework csc or mcs + mono)")
L.execute("""
db.chars = {}
db.collection = nil
db.kills = {}
s.RememberCharacter()
s.BuildStandalone()
function kill(id,kind,d)
  local m = find(s.CATALOG.items,id)
  local me = s.GetPlayer()
  s.Journal.Add({id="test-"..id.."-"..d, kind=kind, char=me.name, charKey=me.key,
    time=time(), weekEnd=s.WeekEnd(), boss=m.boss, difficultyID=d})
end
function entry(id)
  for _,e in ipairs(s.GetRemaining().items) do if e.item.id==id then return e end end
end
kill(791,"raid",14)
""")
check("normal leaves heroic and mythic", L.eval("entry(791).partsLeft == 2"))
L.execute('kill(791,"raid",15); kill(791,"raid",16)')
check("all lockouts used", L.eval("entry(791).done and db.standalone.attempts[791]==3"))
L.execute('kill(1314,"world",0)')
check("daily rare on cooldown", L.eval("entry(1314).againAt > time()"))
L.execute('Advance(86401)')
check("daily rare available", L.eval("not entry(1314).done"))
L.execute("""
CHAT = {}
MOCK.inst = {name="Test", type="raid", diff=6, max=25, id=720}
Fire("ENCOUNTER_END",1205,"Test",6,25,1)
""")
check("no companion prompt after standalone kill", L.eval("""
#CHAT > 0 and not table.concat(CHAT):find(s.L.announce_offline,1,true)
"""))
L.execute('kill(473,"world",0); Fire("CURRENCY_DISPLAY_UPDATE",697,9,-1)')
check("world bonus roll", L.eval("entry(473).done and db.standalone.attempts[473]==2"))
L.execute('s.ToggleHidden("world")')
check("hide world", L.eval("not entry(473)"))
check("the report does not date a sheet that is not there", "List made by the addon, characters" in env.ns.SelfCheck() and "by program nil" not in env.ns.SelfCheck())
check("standalone diagnostics", env.ns.ModeText() in env.ns.SelfCheck())
env.finish()
