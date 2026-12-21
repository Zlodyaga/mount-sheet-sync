"""MSS-06. Запуск из корня: python tools/bench/bench_addon.py"""
import argparse
import io
import json
import math
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from unittest.mock import patch

import lupa

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools/tests"))
import addon_env

SETUP = """
local seed, count, size, pending, lag = ...
local function pick(n)
  seed = seed * 16807 % 2147483647
  return seed % n + 1
end
local ns, db, s = MSS_NS, MountSheetSyncDB, MountSheetSyncSheet
db.kills, db.chars = {}, {}
db.journal = {instances={{id=1,map=2481,name="Raid"}}, encounters={}}
s.mounts, s.chars, s.seen, s.known = {}, {}, {}, {16}
s.generated = MOCK.now - (lag and 1 or pending * 30 + 1)
s.resetAt = MOCK.now - 345600
for i=1,250 do
  local rare = i%5 == 0
  local boss = "Boss"..i.."X"
  s.mounts[i] = {id=900000+i, mount="Mount"..i, boss=boss, names={string.lower(boss)},
    kind=rare and "rare" or "raid", every=rare and 3600 or nil, p=.01, n=i,
    e={10000+i}, d={16}, je=i, im=2481+math.floor((i-1)/10)}
end
for j=1,count do
  local name = j==1 and MOCK.name or "Alt"..j
  db.chars[name]={name=name, realm=MOCK.realm, guid=j==1 and MOCK.guid or "G"..j}
  local ch={name=name, keys={j==1 and "эйра" or string.lower(name)}, items={}}
  s.chars[j]=ch
  for k=1,15 do
    local item={}
    for key,v in pairs(s.mounts[((j-1)*13+k-1)%250+1]) do item[key]=v end
    ch.items[k]=item
  end
end
for i=1,size do
  local ch=s.chars[pick(count)]
  local m=ch.items[pick(#ch.items)]
  local id="K"..i
  if i<=size-pending then s.seen[id]=true end
  db.kills[i]={id=id, boss=m.boss, encounterID=m.e[1], char=ch.name, realm=MOCK.realm,
    charKey=db.chars[ch.name].guid, difficultyID=16, kind=m.kind=="rare" and "world" or "raid",
    time=MOCK.now-(size-i+1)*30, weekEnd=ns.WeekEnd()}
end
function resetRaid() db.runOpen=nil; db.enterSeen=nil end
"""
CASES = {"Осталось": "GetSummary", "Попытки": "GetAttemptsList",
         "Рейд": "RunsOnZone", "Минута ОС": "GetSummary",
         "Минута П": "GetAttemptsList", "Индекс": "KnownIds", "Босс": "BossHint"}


def runtime(seed, data):
    env = addon_env.start(status={}, before="MOCK.now=1800000000")
    env.L.execute(SETUP, seed, *data)
    return env


def snapshot(env):
    ns = env.ns
    out = {}
    if ns.GetAttemptsList:
        out["attempts"] = {r.name: [r.n, r.left] for r in ns.GetAttemptsList().values()}
    if ns.GetSummary:
        out["rows"] = {r.item.mount: len(r.names) for r in ns.GetSummary().values()}
    if ns.GetAllRemaining:
        out["left"] = {c.name: c.r.left for c in ns.GetAllRemaining().values()}
    if ns.BossHint:
        out["hint"] = [r.n for r in ns.BossHint("Boss1X").values()]
    return out


def measure(env, case, warm):
    owner = env.ns.Match if case == "Индекс" else env.ns
    fn = owner and owner[CASES[case]]
    if not fn:
        return None
    args = ("Boss1X",) if case == "Босс" else ()
    if case == "Индекс":
        args = (env.g.MountSheetSyncSheet,)
    if warm:
        fn(*args)
    if case.startswith("Минута"):
        env.g.Advance(60)
    if case == "Рейд":
        env.g.resetRaid()
    gc = env.g.collectgarbage
    gc("collect")
    before = gc("count")
    start = time.perf_counter_ns()
    result = fn(*args)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    after = gc("count")
    gc("collect")
    if case == "Рейд":
        assert env.g.MountSheetSyncDB.runOpen
    elif case == "Индекс":
        assert result[16]
    else:
        assert len(result)
    return elapsed, before, after, after - gc("count")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def write_tables(reports, out):
    lines = []
    for name in reports[0]["runs"]:
        lines.extend([f"## {name}", "", "| Ревизия | Отличия от первой | Строк ОС | Осталось | Строк П | Сумма n | Босс |",
                      "|---|---|---:|---:|---:|---:|---|"])
        base = reports[0]["runs"][name]["values"]
        for report in reports:
            values = report["runs"][name]["values"]
            diff = ", ".join(k for k in sorted(values.keys() | base.keys())
                             if values.get(k) != base.get(k)) or "нет"
            attempts = values.get("attempts", {})
            lines.append(f"| {report['sha'][:7]} | {diff} | {len(values.get('rows', {}))} | "
                         f"{sum(values.get('left', {}).values())} | {len(attempts)} | "
                         f"{sum(pair[0] for pair in attempts.values())} | {values.get('hint')} |")
        lines.extend(["", "| Сценарий | " + " | ".join(r["sha"][:7] for r in reports) + " |",
                      "|---|" + "---:|" * len(reports)])
        for label in reports[0]["runs"][name]["samples"]:
            cells = []
            for report in reports:
                samples = report["runs"][name]["samples"][label]
                if not samples:
                    cells.append("нет API")
                    continue
                times, before, after, garbage = zip(*samples)
                median = statistics.median
                p95 = sorted(times)[math.ceil(.95 * len(times)) - 1]
                cells.append(f"{median(times):.4f} / {p95:.4f} / {max(times):.4f}"
                             f"<br>{median(before):.1f} / {median(after):.1f} / {median(garbage):.1f}")
            lines.append("| " + label + " | " + " | ".join(cells) + " |")
        lines.append("")
    (out / "tables.md").write_text("\n".join(lines), encoding="utf8")


def standalone(folder):
    """Measure the shipped catalog separately from the synthetic sheet."""
    catalog = Path(folder) / "Catalog.lua"
    if not catalog.exists():
        return {}
    raw = catalog.read_bytes()
    samples = {"load": [], "build": [], "summary": [], "summary_cached": [],
               "attempts": [], "attempts_cached": []}
    for _ in range(20):
        env = addon_env.start(with_sheet=False)
        assert env.ns.standalone
        for key, fn in [
            ("load", lambda: env.L.execute(raw, "MountSheetSync", env.L.table())),
            ("build", env.ns.BuildStandalone),
            ("summary", env.ns.GetSummary), ("summary_cached", env.ns.GetSummary),
            ("attempts", env.ns.GetAttemptsList), ("attempts_cached", env.ns.GetAttemptsList),
        ]:
            env.g.collectgarbage("collect")
            start = time.perf_counter_ns()
            fn()
            samples[key].append((time.perf_counter_ns() - start) / 1e6)
    print("Standalone ms (median, p95)", {k: (round(statistics.median(v), 4), round(sorted(v)[18], 4))
                                          for k, v in samples.items()}, flush=True)
    return samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("refs", nargs="*", default=["addon-v3.0.12", "addon-v3.0.13", "HEAD"])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    reports = []
    for ref in args.refs:
        sha = git("rev-parse", "--verify", "--end-of-options", ref+"^{commit}").decode().strip()
        archive = git("archive", "--format=zip", sha, "--", "*.lua", "*.toc")
        report = dict(ref=ref, sha=sha, seed=args.seed, python=platform.python_version(),
                      lupa=lupa.__version__, os=platform.platform(), cpu=platform.processor(), runs={})
        reports.append(report)
        with tempfile.TemporaryDirectory() as folder, patch.object(addon_env.paths, "ADDON_DIR", folder):
            zipfile.ZipFile(io.BytesIO(archive)).extractall(folder)
            report["standalone_ms"] = standalone(folder)
            for name, data, n in [("Обычный", (20,400,20,False),20),
                                  ("Стресс", (50,10000,2000,False),5),
                                  ("Задержка", (50,2000,2000,True),5)]:
                print(ref, name, flush=True)
                values = snapshot(runtime(args.seed, data))
                runs = {}
                report["runs"][name] = dict(values=values, samples=runs)
                for case in CASES if name != "Задержка" else ["Попытки"]:
                    for warm in [False, True]:
                        rows = []
                        for _ in range(n):
                            row = measure(runtime(args.seed, data), case, warm)
                            if row is None:
                                break
                            rows.append(row)
                        runs[case + (" +" if warm else " -")] = rows
                (out / (sha+".json")).write_text(json.dumps(report, ensure_ascii=False), encoding="utf8")
    write_tables(reports, out)


if __name__ == "__main__":
    main()
