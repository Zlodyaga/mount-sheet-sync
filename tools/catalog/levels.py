"""The level of the monsters in every raid and dungeon of the catalog, from the game's own tables.

    python3 tools/catalog/levels.py [--cache <folder>] [--write]

Since the level squish an old raid has one level for its monsters and for its door: 30 for Classic, Burning Crusade and Wrath, 35 for Cataclysm
and Mists and so on; a normal dungeon follows the player up to its highest level. MapDifficulty names a ContentTuning for every difficulty of a
map, its MaxLevelSquish is that level. Written to Levels.lua:

- ns.LEVELS[map] = level, or { [DifficultyID] = level } where the difficulties differ;
- ns.SEASON[map]: a dungeon that is in the keystone rotation of this build (true) or was in an earlier one of the newest expansion (false). The
  heroic and mythic of an old one are as high as the newest ones while it is in; LEVELS holds the level it has out of season. The mythic of a
  dungeon of the newest expansion is open only while it is in (since 12.1). In the game the rotation is asked from the game (Basics.lua), the
  "true" of this list is only for when it does not answer;
- ns.RESETS[map] = { [DifficultyID] = "repeat", "daily" or "weekly" }: how often the save of a dungeon opens again (ResetInterval), where it is
  not the usual "normal - at once, heroic - every day, mythic - every week". Heroic from Shadowlands on has no save at all, the mythic of the
  newest dungeons and of the rotation is a daily one since 12.1;
- ns.DIFFS[map] = { DifficultyID, ... }: the difficulties one chooses at the portrait that the place has, easiest first; only where there is a choice (Door.lua);
- ns.MOUNT_LEVELS[mount] = level: what has no map of its own. A rare - the lowest level of its zone (the monsters of a zone follow the player from
  there on): the zone of its point, AreaTable names its ContentTuning; a zone with two of them (Arathi, Darkshore) - the one of the mount's
  expansion. A world boss, or a zone the tables do not tell - the highest level of the expansion. Timewalking - the level its queue opens at.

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
USUAL = {1: "repeat", 2: "daily", 23: "weekly"}       # normal, heroic and mythic dungeon
INTERVAL = {"0": "repeat", "1": "daily", "2": "weekly"}   # ResetInterval of MapDifficulty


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


def timewalking(build, cache):
    """The level from which the group finder lets one into the Timewalking dungeons."""
    tuning = {r["ID"]: r for r in table("ContentTuning", build, cache)}
    return min(int(tuning[r["ContentTuningID"]]["MinLevelSquish"]) for r in table("LFGDungeons", build, cache)
               if r["DifficultyID"] == "24" and r["ContentTuningID"] in tuning)


def rotation(build, cache):
    """{map: in the rotation now} for the keystone seasons of the newest expansion; now - the newest season the build tracks."""
    place = {r["ID"]: int(r["MapID"]) for r in table("MapChallengeMode", build, cache)}
    ours = {r["ID"] for r in table("DisplaySeason", build, cache) if int(r["ExpansionID"]) == NEWEST}
    rows = [r for r in table("MythicPlusSeasonTrackedMap", build, cache) if r["DisplaySeasonID"] in ours and r["MapChallengeModeID"] in place]
    last, out = max(int(r["DisplaySeasonID"]) for r in rows), {}
    for r in rows:
        m = place[r["MapChallengeModeID"]]
        out[m] = out.get(m, False) or int(r["DisplaySeasonID"]) == last
    return out


def resets(build, cache):
    """{map: {difficulty: how often the save opens again}} for every dungeon"""
    dungeons, out = {r["ID"] for r in table("Map", build, cache) if r["InstanceType"] == "1"}, {}
    for r in table("MapDifficulty", build, cache):
        d = int(r["DifficultyID"])
        if d in USUAL and r["MapID"] in dungeons and r["ResetInterval"] in INTERVAL:
            here, word = out.setdefault(int(r["MapID"]), {}), INTERVAL[r["ResetInterval"]]
            if here.setdefault(d, word) != word:
                raise SystemExit("two resets for map %s, difficulty %d" % (r["MapID"], d))
    return out


def choices(build, cache):
    """{map: the difficulties one chooses at the portrait}"""
    out = {}
    for r in table("MapDifficulty", build, cache):
        d = int(r["DifficultyID"])
        if d in CHOSEN and d != 9:
            out.setdefault(int(r["MapID"]), set()).add(d)
    return out


def collect(cache):
    live = json.loads(get("https://wago.tools/api/builds"))["wow"][0]["version"]
    now, later = levels_of(live, cache), levels_of(None, cache)
    home = {int(r["ID"]): int(r["ExpansionID"]) for r in table("Map", None, cache)}
    lowest, walk = zones(live, cache), timewalking(live, cache)
    pool, own, new = rotation(live, cache), resets(live, cache), resets(None, cache)
    maps, season, opens, mounts, missing = {}, {}, {}, {}, []
    there, soon, choose = choices(live, cache), choices(None, cache), {}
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
                        if not pool.get(m):
                            raise SystemExit("map %d is raised, but not in the rotation" % m)
                        level = BY_NUMBER[home[m]]
                    out[d] = level
                maps[m] = out
                if m in pool:
                    season[m] = pool[m]
                open_ = there.get(m) or soon.get(m) or set()
                if len(open_) > 1:
                    choose[m] = sorted(open_, key=[1, 2, 23, 3, 4, 5, 6, 14, 15, 16].index)
                unusual = {d: word for d, word in (own.get(m) or new.get(m) or {}).items() if word != USUAL[d]}
                if unusual:
                    opens[m] = unusual
            if not here:
                expansion = str(row[0])
                level = walk if expansion == "Timewalking" else EXPANSIONS.get(expansion)
                spot = str(row[point] or "").replace(";", " ").replace(",", " ").split() if point is not None else []
                zone = lowest.get(int(spot[0])) if spot and spot[0].isdigit() else None
                if zone and level:
                    level = zone.get(list(EXPANSIONS).index(expansion), min(zone.values()))
                for x in str(row[cols.index("ID в игре")] or "").replace("/", " ").split():
                    if x.isdigit() and level:
                        mounts[int(x)] = level
    if missing:
        raise SystemExit("no level for: %s" % missing)
    return live, maps, season, opens, mounts, choose


def lua(live, maps, season, opens, mounts, choose):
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

-- In the keystone rotation of that build (true; the game is asked first, Basics.lua) or in an earlier one of the same expansion (false)
ns.SEASON = { %s }

-- How often the save of a dungeon opens again, where it is not "normal - at once, heroic - every day, mythic - every week": [map] = { [DifficultyID] = ... }
ns.RESETS = {
%s
}

-- The difficulties to choose from at the portrait, easiest first, where there is a choice: [map] = { DifficultyID, ... }
ns.DIFFS = {
%s
}

-- What has no map of its own, by the mount: a rare - the lowest level of its zone, a world boss - the highest one of the expansion
ns.MOUNT_LEVELS = {
%s
}
""" % (live, lines("[%d] = %s" % (m, one(maps[m])) for m in sorted(maps)), ", ".join("[%d] = %s" % (m, str(season[m]).lower()) for m in sorted(season)),
       lines("[%d] = { %s }" % (m, ", ".join('[%d] = "%s"' % (d, opens[m][d]) for d in sorted(opens[m]))) for m in sorted(opens)),
       lines("[%d] = { %s }" % (m, ", ".join(map(str, choose[m]))) for m in sorted(choose)),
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
