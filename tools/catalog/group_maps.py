"""Which raid or dungeon every part of a mount achievement belongs to: GroupMaps.lua for the «Group» tab.

    python3 tools/catalog/group_maps.py [--write] [--cache DIR]     # without --write: only compare

From the game's tables on wago.tools (Achievement, CriteriaTree, Criteria, JournalInstance, GroupFinderActivity):
ns.ACH_MAPS[achievement][its part] = instance map (0 — the game's tables do not say), ns.WORLD_FINDER[journal
encounter] = the activity «World Bosses (…)» of the game's group finder.
GroupMaps.lua is generated — do not edit it; run this with --write after new achievements or world bosses.
"""
import csv
import io
import os
import re
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
LUA = os.path.join(ROOT, "GroupMaps.lua")
CATALOG_LUA = os.path.join(ROOT, "Catalog.lua")
# world bosses of the catalog: journal encounter -> expansion as GroupFinderActivity counts it (4 — Pandaria)
WORLD = {691: 4, 725: 4, 814: 4, 826: 4, 1262: 5, 2210: 7}


def table(name, cache):
    path = os.path.join(cache, "%s-enUS.csv" % name)
    if not os.path.exists(path) or os.path.getsize(path) < 50:
        req = urllib.request.Request("https://wago.tools/db2/%s/csv?locale=enUS" % name,
                                     headers={"User-Agent": "mount-sheet-sync catalog tool"})
        with urllib.request.urlopen(req, timeout=180) as r, open(path, "wb") as f:
            f.write(r.read())
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(io.StringIO(f.read())))


def build(cache):
    achievements = {r["ID"]: r for r in table("Achievement", cache)}
    criteria = {r["ID"]: r for r in table("Criteria", cache)}
    children = {}
    for r in table("CriteriaTree", cache):
        children.setdefault(r["Parent"], []).append(r)
    names = [(r["Name_lang"], int(r["MapID"])) for r in table("JournalInstance", cache) if len(r["Name_lang"]) > 5]
    names.sort(key=lambda x: -len(x[0]))

    def parts(tree):
        out = []
        for r in children.get(tree, []):
            c = criteria.get(r["CriteriaID"])
            if c and c["Type"] == "8" and c["Asset"] in achievements:   # 8 — another achievement
                out.append(c["Asset"])
            out += parts(r["ID"])
        return out

    def place(a):
        if int(a["Instance_ID"]) > 0:
            return int(a["Instance_ID"])
        return next((m for name, m in names if name in a["Description_lang"]), 0)

    maps = {}
    with open(CATALOG_LUA, encoding="utf-8") as f:
        wanted = sorted({int(x) for x in re.findall(r"^\{ach=(\d+),", f.read(), re.M)})
    for ach in wanted:
        a = achievements.get(str(ach))
        found = {int(p): place(achievements[p]) for p in parts(a["Criteria_tree"])} if a else {}
        known = set(found.values()) - {0}
        if len(known) == 1:                       # one raid: the rest of its parts are there too
            found = {p: next(iter(known)) for p in found}
        if known:
            maps[ach] = found
    finder = {}
    for r in table("GroupFinderActivity", cache):
        if re.match(r"World Bosses \([^)]*\)$", r["FullName_lang"]) and r["GroupFinderCategoryID"] == "3":
            for je, expansion in WORLD.items():
                if int(r["ExpansionID"]) == expansion:
                    finder.setdefault(je, int(r["ID"]))
    return maps, finder


def lua(maps, finder):
    out = ["-- Сгенерировано tools/catalog/group_maps.py --write - не править руками.", "local _, ns = ...", "ns.ACH_MAPS = {"]
    for ach in sorted(maps):
        out.append("  [%d] = { %s }," % (ach, ", ".join("[%d] = %d" % x for x in sorted(maps[ach].items()))))
    out += ["}", "ns.WORLD_FINDER = { %s }" % ", ".join("[%d] = %d" % x for x in sorted(finder.items())), ""]
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    cache = args[args.index("--cache") + 1] if "--cache" in args else os.path.join(tempfile.gettempdir(), "mss-wago")
    os.makedirs(cache, exist_ok=True)
    maps, finder = build(cache)
    text = lua(maps, finder)
    lost = {a: sum(1 for m in p.values() if not m) for a, p in maps.items()}
    print("achievements %d, parts %d, place unknown %d, world bosses %d" % (
        len(maps), sum(map(len, maps.values())), sum(lost.values()), len(finder)))
    print("unknown in:", {a: n for a, n in lost.items() if n})
    if "--write" in args:
        with open(LUA, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return 0
    with open(LUA, encoding="utf-8") as f:
        same = f.read() == text
    print("GroupMaps.lua is up to date" if same else "GroupMaps.lua differs: run with --write")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
