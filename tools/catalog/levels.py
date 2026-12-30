"""The level of the monsters in every raid and dungeon of the catalog, from the game's own tables.

    python3 tools/catalog/levels.py [--cache <folder>] [--write]

Since the level squish an old raid has one level for its monsters and for its door: 30 for Classic, Burning Crusade and Wrath, 35 for Cataclysm
and Mists and so on; a normal dungeon follows the player up to its highest level. MapDifficulty names a ContentTuning for every difficulty of a
map, its MaxLevelSquish is that level. Written to Levels.lua:

- ns.LEVELS[map] = level, or { [DifficultyID] = level } where the difficulties differ;
- ns.SEASON[map] = true: a dungeon of the keystone rotation of this build. Its heroic and mythic are as high as the newest ones; LEVELS holds the
  level it has out of season. In the game the rotation is asked from the game (Basics.lua), this list is only for when it does not answer;
- ns.MOUNT_LEVELS[mount] = level: what has no map of its own. A rare - the lowest level of its zone (the monsters of a zone follow the player from
  there on): the zone of its point, AreaTable names its ContentTuning; a zone with two of them (Arathi, Darkshore) - the one of the mount's
  expansion. A world boss, or a zone the tables do not tell - the highest level of the expansion.

How much higher a character has to be to go there alone is a judgement, not a fact, and stands in Basics.lua (ns.AloneFrom).
The live build is taken; places it does not have yet come from the newest test build.
"""
import csv, io, json, os, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
CATALOG = os.path.join(ROOT, "program", "catalog.json")
OUT = os.path.join(ROOT, "Levels.lua")
AGENT = {"User-Agent": "mount-sheet-sync catalog tool"}
EXPANSIONS = {"Classic": 30, "The Burning Crusade": 30, "Wrath of the Lich King": 30, "Cataclysm": 35, "Mists of Pandaria": 35, "Warlords of Draenor": 40,
              "Legion": 45, "Battle for Azeroth": 50, "Shadowlands": 60, "Dragonflight": 70, "The War Within": 80, "Midnight": 90}
BY_NUMBER = dict(enumerate(EXPANSIONS.values()))      # ExpansionID of the tables: 0 - Classic
NEWEST = len(EXPANSIONS) - 1
CHOSEN = {1, 2, 23, 3, 4, 5, 6, 9, 14, 15, 16}         # difficulties one chooses; not Raid Finder, Timewalking, keystones, story mode


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=180) as r:
        return r.read()


def table(name, build, cache):
    path = os.path.join(cache, "%s-%s.csv" % (name, build or "newest"))
    if not os.path.exists(path) or os.path.getsize(path) < 50:
        data = get("https://wago.tools/db2/%s/csv%s" % (name, "?build=" + build if build else ""))
        with open(path, "wb") as f:
            f.write(data)
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(io.StringIO(f.read())))


def levels_of(build, cache):
    """{map: {difficulty: (level, ExpansionID of the tuning)}}"""
    tuning = {r["ID"]: r for r in table("ContentTuning", build, cache)}
    out = {}
    for r in table("MapDifficulty", build, cache):
        t = tuning.get(r["ContentTuningID"])
        if t and int(r["DifficultyID"]) in CHOSEN and int(t["MaxLevelSquish"]) > 0:
            out.setdefault(int(r["MapID"]), {})[int(r["DifficultyID"])] = (int(t["MaxLevelSquish"]), int(t["ExpansionID"]))
    return out


def zones(build, cache):
    """{UiMap: {ExpansionID: lowest level}}"""
    tuning = {r["ID"]: r for r in table("ContentTuning", build, cache)}
    areas = {r["ID"]: r for r in table("AreaTable", build, cache)}
    out = {}
    for r in table("UiMapAssignment", build, cache):
        area = areas.get(r["AreaID"])
        while area and area["ContentTuningID"] == "0" and area["ParentAreaID"] != "0":
            area = areas.get(area["ParentAreaID"])
        t = tuning.get(area["ContentTuningID"]) if area else None
        if t and int(t["MinLevelSquish"]) > 0 and int(t["MaxLevelSquish"]) > 0:
            here, expansion = out.setdefault(int(r["UiMapID"]), {}), int(t["ExpansionID"])
            here[expansion] = min(here.get(expansion, 999), int(t["MinLevelSquish"]))
    return out


def collect(cache):
    live = json.loads(get("https://wago.tools/api/builds"))["wow"][0]["version"]
    now, later = levels_of(live, cache), levels_of(None, cache)
    home = {int(r["ID"]): int(r["ExpansionID"]) for r in table("Map", None, cache)}
    lowest = zones(live, cache)
    maps, season, mounts, missing = {}, set(), {}, []
    with open(CATALOG, encoding="utf-8") as f:
        sheets = json.load(f)["sheets"]
    for sheet in sheets:
        cols = sheet["columns"]
        if "ID в игре" not in cols:
            continue
        place = cols.index("ID места") if "ID места" in cols else None
        point = cols.index("Точка") if "Точка" in cols else None
        for row in sheet["rows"]:
            here = [int(x) for x in str(row[place] if place is not None else "").replace("/", " ").split() if x.isdigit()]
            for m in here:
                found = now.get(m) or later.get(m)
                if not found:
                    missing.append((row[1], m))
                    continue
                out = {}
                for d, (level, expansion) in found.items():
                    if expansion == NEWEST and home.get(m, NEWEST) < NEWEST:
                        season.add(m)
                        level = BY_NUMBER[home[m]]
                    out[d] = level
                maps[m] = out
            if not here:
                expansion = str(row[0])
                level = EXPANSIONS.get(expansion)
                spot = str(row[point] or "").replace(";", " ").replace(",", " ").split() if point is not None else []
                zone = lowest.get(int(spot[0])) if spot and spot[0].isdigit() else None
                if zone and level:
                    level = zone.get(list(EXPANSIONS).index(expansion), min(zone.values()))
                for x in str(row[cols.index("ID в игре")] or "").replace("/", " ").split():
                    if x.isdigit() and level and "Timewalking" not in str(row):
                        mounts[int(x)] = level
    if missing:
        raise SystemExit("no level for: %s" % missing)
    return live, maps, season, mounts


def lua(live, maps, season, mounts):
    def one(levels):
        if len(set(levels.values())) == 1:
            return str(next(iter(levels.values())))
        return "{ " + ", ".join("[%d] = %d" % (d, levels[d]) for d in sorted(levels)) + " }"

    def lines(items):
        out, line = [], " "
        for text in items:
            if len(line) + len(text) > 138:
                out.append(line)
                line = " "
            line += " " + text + ","
        return "\n".join(out + [line])
    return """-- Made by tools/catalog/levels.py from the game's tables (build %s). Do not edit: change the script and run it with --write.
-- The level of the monsters, which is also the level of the door of an old raid. What a character needs to go alone: Basics.lua.
local _, ns = ...

-- [map] = level, or { [DifficultyID] = level }
ns.LEVELS = {
%s
}

-- Dungeons of the keystone rotation of that build; the game is asked first (Basics.lua)
ns.SEASON = { %s }

-- What has no map of its own, by the mount: a rare - the lowest level of its zone, a world boss - the highest one of the expansion
ns.MOUNT_LEVELS = {
%s
}
""" % (live, lines("[%d] = %s" % (m, one(maps[m])) for m in sorted(maps)), ", ".join("[%d] = true" % m for m in sorted(season)),
       lines("[%d] = %d" % (m, mounts[m]) for m in sorted(mounts)))


def main():
    args = sys.argv[1:]
    cache = args[args.index("--cache") + 1] if "--cache" in args else os.path.join(tempfile.gettempdir(), "mss-wago")
    os.makedirs(cache, exist_ok=True)
    text = lua(*collect(cache))
    if "--write" in args:
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(text if "--write" not in args else "Levels.lua: %d lines" % text.count("\n"))


if __name__ == "__main__":
    main()
