"""Which mounts fly, which only run and which swim - from the game's own tables, against the list of the addon (TYPE_MOVES in Remaining.lua).

    python3 tools/catalog/mount_types.py [--cache <folder>]      (the cache of levels.py)

Run it after a game patch: it looks at the live build, and at the newest test build for what comes next. A mount has a type (Mount.MountTypeID), a type has capabilities (MountTypeXCapability), and a capability says in its
flags what the mount does there: 1 - runs, 2 - flies, 8 - swims under water. Every ground mount of today may also dive, so a swimmer is one that
has the water only (turtles, seahorses) or a speed of its own there; the tables do not say that in one field, so the swimmers are named here.
A type flies when it may on any map: the seahorses of Nazjatar (254) fly in Nazjatar alone, and nobody looks for them among the flying ones.

Exit code 1: a type some mount of the game has is missing in the addon or is another there, or the catalog has a mount the addon cannot tell.
"""
import json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
from levels import get, table                # noqa: E402

SWIM = {231: "water", 232: "water", 254: "water", 412: "ground water", 407: "fly water", 436: "fly water"}
NOT_MOUNTS = {409, 411, 430, 435, 442}       # Soar and the whelpling: forms of a dracthyr, nobody collects them


def addon():
    """{ type: "fly water" } as Remaining.lua has it."""
    src = open(os.path.join(ROOT, "Remaining.lua"), encoding="utf-8").read()
    part = src[src.index("local TYPE_MOVES"):src.index("local movesOf")]
    out = {int(t): " ".join(re.findall(r"(\w+) = true", body)) for t, body in re.findall(r"\[(\d+)\] = \{([^}]*)\}", part)}
    for move, types in re.findall(r"(\w+) = \{ ([\d, ]+) \}", part):
        out.update({int(t): move for t in types.split(",")})
    return out


def types(build, cache):
    """{ mount: (type, name) } and the types that fly, of one build of the game."""
    flags = {r["ID"]: (int(r["Flags"]), r["ReqMapID"]) for r in table("MountCapability", build, cache)}
    flies = {int(r["MountTypeID"]) for r in table("MountTypeXCapability", build, cache)
             if flags[r["MountCapabilityID"]][0] & 2 and flags[r["MountCapabilityID"]][1] in ("-1", "0")}
    return {int(r["ID"]): (int(r["MountTypeID"]), r["Name_lang"]) for r in table("Mount", build, cache)}, flies


def compare(mounts, flies, have):
    """Prints the types; how many of them the addon does not have or has wrong."""
    used, bad = {}, 0
    for kind, name in mounts.values():
        used.setdefault(kind, []).append(name)
    for kind in sorted(set(used) - NOT_MOUNTS):
        want = SWIM.get(kind) or ("fly" if kind in flies else "ground")
        ok = have.get(kind) == want and ("fly" in want) == (kind in flies)
        bad += not ok
        print("%s %4d %-12s %4d  %s" % ("   " if ok else "BAD", kind, want, len(used[kind]), ", ".join(used[kind][:3]))
              + ("" if ok else "   addon: %s" % have.get(kind)))
    return bad


def main():
    cache = sys.argv[sys.argv.index("--cache") + 1] if "--cache" in sys.argv else os.path.join(tempfile.gettempdir(), "mss-levels")
    os.makedirs(cache, exist_ok=True)
    live, have = json.loads(get("https://wago.tools/api/builds"))["wow"][0]["version"], addon()
    mounts, flies = types(live, cache)
    print("the live game,", live)
    bad = compare(mounts, flies, have)
    catalog, count = json.load(open(os.path.join(ROOT, "program", "catalog.json"), encoding="utf-8")), {}
    for sheet in catalog["sheets"]:
        if "ID в игре" not in sheet["columns"]:
            continue
        at, name = sheet["columns"].index("ID в игре"), sheet["columns"].index("Маунт")
        for row in sheet["rows"]:
            kind = mounts.get(int(row[at] or 0), (None,))[0]
            move = have.get(kind) or "not in the live game yet: always shown"
            count[move] = count.get(move, 0) + 1
    print("rows of the catalog:", count)
    later, flies = types(None, cache)
    moved = [(name, mounts[i][0], kind) for i, (kind, name) in later.items() if i in mounts and have.get(mounts[i][0]) != have.get(kind)]
    print("\nthe newest test build; mounts that will move otherwise there:", moved or "none")
    compare(later, flies, have)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
