"""3.3.0: weeks of play with a known answer. Three characters kill bosses, world bosses and rares, join raids that are half done
(accept, refuse, let the time run out), switch the difficulty, log out and wait for the resets. The test keeps its own count of the
attempts - every own kill of a boss that can drop the mount is one, nothing else is - and compares it with «Attempts» after each step.

  python3 test_addon_play.py [first seed] [how many] [steps]      # more weeks than the usual run
"""
import collections
import random
import sys

import lupa.lua51 as lupa

from addon_env import start

WEEK, DAY, HOUR = 604800, 86400, 3600
CHARACTERS = [("Аа", "Player-1-00000001", "Horde"), ("Бб", "Player-1-00000002", "Horde"), ("Вв", "Player-1-00000003", "Alliance")]
RAID = (3, 4, 5, 6, 9, 14, 15, 16)          # difficulties to play; normal and heroic of an old raid of one size are one lockout
DUNGEON = (1, 2, 23)                        # normal: no lockout, heroic: a day, mythic: a week...
DAILY = (1762, 2652, 2805, 2811, 2993)      # ...in the dungeons of the seasons with a daily mythic (since patch 12.0) - a day
SIZE = {5: 3, 6: 4}

GAME = """
function RespondInstanceLock() end
C_DateAndTime.GetSecondsUntilDailyReset = function() return MOCK.untilReset % 86400 end
FLAG, SIDE, MAP = {}, 2, 14
C_QuestLog = { IsQuestFlaggedCompleted = function(id) return (FLAG[MOCK.guid] or {})[id] == true end }
C_ContributionCollector = { GetState = function() return SIDE, 0, nil, 0 end }
C_Map = { GetBestMapForUnit = function() return MAP end, GetMapInfo = function(id) return { mapID = id, mapType = 3, name = "Zone" } end,
          GetMapChildrenInfo = function() return {} end }
Enum = { UIMapType = { Continent = 2 } }
"""
PLAYER = """
s, db = MSS_NS, MountSheetSyncDB
SAVED, BOSSES, PROMPT, CORPSE = {}, {}, nil, 0
function GetNumSavedInstances() return #SAVED end
function GetSavedInstanceInfo(i)
  local v = SAVED[i]
  return v.name, 100 + i, v.reset, v.diff, true, false, 1, v.raid, 10, "D" .. v.diff, #v.bosses, 1, false, v.map
end
function GetSavedInstanceEncounterInfo(i, j) local b = SAVED[i].bosses[j] return b[1], 1, b[2], false end
function GetNumSavedWorldBosses() return #BOSSES end
function GetSavedWorldBossInfo(i) return BOSSES[i][1], BOSSES[i][2], MOCK.untilReset end
function GetInstanceLockTimeRemaining()
  local dead = 0
  for _, b in ipairs(PROMPT or {}) do dead = dead + (b[2] and 1 or 0) end
  return 60, false, #(PROMPT or {}), dead
end
function GetInstanceLockTimeRemainingEncounter(i) return PROMPT[i][1], "", PROMPT[i][2], false end
function RequestRaidInfo() ASKED = true end
function wait(seconds)                 -- time goes on, the reset comes once a week
  Advance(seconds)
  if MOCK.untilReset <= 0 then MOCK.untilReset = MOCK.untilReset % 604800 end
end
function settle()                      -- the timers run, the game answers the questions about the lockouts
  for _ = 1, 8 do Advance(4) RunTimers() if ASKED then ASKED = nil Fire("UPDATE_INSTANCE_INFO") end end
end
function enter(map, kind, diff) MOCK.inst = { name = map > 0 and "M" .. map or "Мир", type = kind, diff = diff, max = 10, id = map } end
function login(name, guid, faction)
  MOCK.name, MOCK.guid, MOCK.realm, MOCK.faction = name, guid, "Мир", faction
  UnitFactionGroup = function() return faction end
  s.RememberCharacter() s.StartMode() s.OnChange() s.ScanFronts() RequestRaidInfo() settle()
end
function loot(npc, name)               -- a rare met alive, killed and looted
  CORPSE = CORPSE + 1
  local guid = "Creature-0-1-1-1-" .. npc .. "-" .. CORPSE
  local realGuid, realName, dead = UnitGUID, UnitName, false
  UnitGUID = function(u) return u == "target" and guid or MOCK.guid end
  UnitName = function(u) return u == "target" and name or MOCK.name end
  UnitClassification = function() return "rareelite" end
  UnitIsDead = function() return dead end
  Fire("PLAYER_TARGET_CHANGED")
  dead = true
  GetNumLootItems = function() return 1 end
  GetLootSourceInfo = function() return guid, 1 end
  Fire("LOOT_READY")
  UnitGUID, UnitName = realGuid, realName
end
function counts()
  local sum, out = {}, {}
  for _, r in ipairs(s.GetAttemptsList()) do sum[r.id] = (sum[r.id] or 0) + (r.n or 0) end
  for id, n in pairs(sum) do out[#out + 1] = id .. "=" .. n end
  return table.concat(out, " ")
end
"""


def plain(value):
    return {k: plain(v) for k, v in value.items()} if lupa.lua_type(value) == "table" else value


class Play:
    def __init__(self, seed):
        self.random, self.log = random.Random(seed), []
        self.env = start(with_sheet=False, guard=False, before=GAME)
        self.L, self.g = self.env.L, self.env.L.globals()
        self.L.execute(PLAYER)
        # the reset is on the full hour, as in the game; the rest of the week depends on the seed only
        self.L.execute("MOCK.now = 1798700400 MOCK.untilReset = %d" % (self.random.randint(2, 160) * HOUR))
        items = [plain(i) for i in self.L.eval("s.CATALOG.items").values()]
        npcs = {m["id"]: list(m["npcs"].values()) for m in map(plain, self.L.eval("s.CATALOG.mounts").values()) if m.get("npcs")}
        self.fronts = plain(self.L.eval("s.FRONT_RARES"))
        self.names = {i["id"]: "%s (%s)" % (i["mount"], i["boss"]) for i in items}
        self.rows, self.places = collections.defaultdict(list), collections.defaultdict(set)
        for i in items:
            if i["kind"] in ("raid", "dungeon") and i.get("e") and i.get("im") and i.get("src") != "reward" and not i.get("ach"):
                for e in i["e"].values():
                    self.rows[i["im"], e].append(i)
                    self.places[i["kind"], i["im"]].add(e)
        rares = [dict(i, npcs=npcs[i["id"]]) for i in items if i["kind"] == "rare" and i.get("every") == "daily" and i["id"] in npcs]
        self.rares = [i for i in rares if i["id"] not in self.fronts]
        self.front = [i for i in rares if i["id"] in self.fronts]
        self.worlds = [i for i in items if i["kind"] == "world" and i.get("e")]
        self.want = collections.Counter()
        self.locks, self.world, self.today, self.cycle = collections.defaultdict(dict), {}, {}, collections.defaultdict(set)
        self.login(CHARACTERS[0])

    now = property(lambda self: int(self.L.eval("time()")))
    weekly = property(lambda self: int(self.L.eval("MOCK.untilReset")))
    daily = property(lambda self: self.weekly % DAY)

    # what the game has saved for the character
    def push(self):
        locks, now = self.locks[self.me[1]], self.now
        for key in [k for k, v in locks.items() if v["end"] <= now]:
            del locks[key]
        self.g.SAVED = self.table([self.table({
            "name": "M%d" % place, "map": place, "diff": v["diff"], "raid": v["raid"], "reset": v["end"] - now,
            "bosses": self.table([self.table([self.boss(place, e), dead]) for e, dead in sorted(v["dead"].items())])})
            for (place, _), v in locks.items()])
        self.g.BOSSES = self.table([self.table([name, e]) for (who, name, e), end in self.world.items() if who == self.me[1] and end > now])

    def table(self, value):
        return self.L.table_from(value)

    def boss(self, place, e):
        return self.rows[place, e][0]["boss"].split(" / ")[0]

    def lock(self, kind, place, diff, make=False):
        locks, key = self.locks[self.me[1]], (place, SIZE.get(diff, diff))
        if make and key not in locks:
            locks[key] = {"raid": kind == "raid", "dead": {e: False for e in self.places[kind, place]},
                          "end": self.now + (self.daily if kind == "dungeon" and (diff == 2 or place in DAILY) else self.weekly)}
        if make:
            locks[key]["diff"] = diff       # one lockout, the difficulty is the last one played
        return locks.get(key)

    def pick(self, only_many=False):
        kind, place = self.random.choice([p for p in sorted(self.places) if not only_many or len(self.places[p]) > 1])
        bosses, known = sorted(self.places[kind, place]), RAID if kind == "raid" else DUNGEON
        return kind, place, bosses, known

    def difficulties(self, place, bosses, known):
        return sorted({d for e in bosses for i in self.rows[place, e] for d in (i.get("d") or {}).values() if d in known})

    def outside(self):
        self.g.enter(0, "none", 0)

    # the steps
    def login(self, who):
        self.me = who
        self.outside()
        self.push()
        self.g.login(*who)
        self.note("login")

    def hours(self):
        self.g.wait(self.random.choice([1, 2, 5, 11, 20, 30, 50]) * HOUR + self.random.randint(0, 3000))
        self.push()
        self.L.execute("s.OnChange() RequestRaidInfo()")
        if self.random.random() < 0.1:
            self.cycle.clear()
            self.L.execute("FLAG = {}")
            self.note("a new warfront cycle")

    def kill(self, kind, place, e, diff, how):
        saved = not (kind == "dungeon" and diff == 1)
        if saved:
            lock = self.lock(kind, place, diff)
            if lock and lock["dead"][e]:
                return
            self.lock(kind, place, diff, True)["dead"][e] = True
        for i in {i["id"]: i for i in self.rows[place, e] if not i.get("d") or diff in i["d"].values()}:
            self.want[i] += 1
        self.push()
        name = self.boss(place, e)
        if how == "seen":
            self.g.Fire("ENCOUNTER_END", e, name, diff, 10, 1)
            self.g.Fire("BOSS_KILL", e, name)
        elif how == "hidden":               # the game keeps the fight secret, the lockouts tell
            self.L.execute("Fire('ENCOUNTER_END', SECRET, SECRET, SECRET, SECRET, SECRET) Fire('BOSS_KILL', SECRET, SECRET)")
        self.L.execute("RequestRaidInfo()")
        self.note("kills %s, map %d, difficulty %d, %s" % (name, place, diff, how))

    def fight(self):
        kind, place, bosses, known = self.pick()
        e = self.random.choice(bosses)
        diffs = self.difficulties(place, [e], known)
        if diffs:
            diff = self.random.choice(diffs)
            self.g.enter(place, "raid" if kind == "raid" else "party", diff)
            self.kill(kind, place, e, diff, "seen" if diff == 1 else self.random.choice(["seen"] * 7 + ["hidden", "missed"]))

    def join(self):
        kind, place, bosses, known = self.pick(only_many=True)
        diffs = self.difficulties(place, bosses, [d for d in known if d != 1])
        if not diffs:
            return
        diff = self.random.choice(diffs)
        dead = [e for e in bosses if self.random.random() < 0.6] or bosses[:1]
        self.g.enter(place, "raid" if kind == "raid" else "party", diff)
        self.g.PROMPT = self.table([self.table([self.boss(place, e), e in dead]) for e in bosses])
        self.g.Fire("INSTANCE_LOCK_START")
        answer = self.random.choice(["yes", "yes", "no", "time", "left"])
        self.L.execute("Advance(%d)" % (60 if answer == "time" else 5))
        if answer in ("yes", "no"):
            self.g.RespondInstanceLock(answer == "yes")
        self.g.PROMPT = None
        if answer in ("yes", "time"):
            lock = self.lock(kind, place, diff, True)
            for e in dead:
                lock["dead"][e] = True
        self.push()
        self.g.Fire("INSTANCE_LOCK_STOP")
        self.note("joins map %d, difficulty %d, dead: %s; %s" % (place, diff, [self.boss(place, e) for e in dead], answer))
        if answer in ("no", "left") or self.random.random() < 0.4:
            self.outside()
        elif self.random.random() < 0.6:
            self.g.settle()
            self.kill(kind, place, self.random.choice(bosses), diff, "seen")
        self.g.settle()

    def world_boss(self):
        i = self.random.choice(self.worlds)
        e = list(i["e"].values())[0]
        key = (self.me[1], i["boss"], e)
        if self.world.get(key, 0) <= self.now:
            self.world[key] = self.now + self.weekly
            self.want[i["id"]] += 1
            self.push()
            if self.random.random() < 0.7:
                self.g.Fire("BOSS_KILL", e, i["boss"])
            self.L.execute("RequestRaidInfo()")
            self.note("world boss " + i["boss"])

    def rare(self):
        i = self.random.choice(self.rares)
        day = round((self.now + self.daily) / 60)
        if self.today.get((self.me[1], i["id"])) != day:
            for other in self.rares:
                if i["npcs"][0] in other["npcs"]:
                    self.today[self.me[1], other["id"]] = day
                    self.want[other["id"]] += 1
            self.g.loot(i["npcs"][0], i["boss"].split(" / ")[0])
            self.note("rare " + i["boss"])

    def front_rare(self):                   # its loot is once per cycle: a second corpse is no attempt
        i = self.random.choice(self.front)
        area, quests, side = (self.fronts[i["id"]].get(k) for k in (1, 2, 3))
        if side in ("Horde", "Alliance") and side != self.me[2]:
            return
        quests = list(quests.values())
        self.g.MAP = area
        self.g.loot(i["npcs"][0], i["boss"].split(" / ")[0])
        self.L.execute("FLAG[MOCK.guid] = FLAG[MOCK.guid] or {} FLAG[MOCK.guid][%d] = true" % quests[-1 if self.me[2] == "Horde" else 0])
        if i["id"] not in self.cycle[self.me[1]]:
            self.cycle[self.me[1]].add(i["id"])
            self.want[i["id"]] += 1
        self.note("warfront rare " + i["boss"])

    def note(self, text):
        self.log.append("%s %s" % (self.me[0], text))

    def step(self):
        self.g.wait(self.random.randint(180, 900))
        self.push()
        self.L.execute("RunTimers()")
        what = self.random.choices(["login", "hours", "fight", "join", "world_boss", "rare", "front_rare"], [12, 18, 32, 14, 8, 9, 7])[0]
        if what == "login":
            self.login(self.random.choice(CHARACTERS))
        else:
            getattr(self, what)()
        self.g.settle()
        if self.random.random() < 0.5:
            self.outside()

    def wrong(self):
        have = {int(i): int(n) for i, n in (x.split("=") for x in self.g.counts().split())}
        return ["%s: %d, must be %d" % (self.names[i], have[i], self.want[i]) for i in have if have[i] != self.want[i]]


first, many, steps = (int(sys.argv[i]) if len(sys.argv) > i else n for i, n in ((1, 1), (2, 4), (3, 250)))
failed = 0
for seed in range(first, first + many):
    play = Play(seed)
    bad = []
    for number in range(steps):
        play.step()
        bad = play.wrong()
        if bad:
            break
    error = play.L.eval("s.lastError and s.lastError.text")
    ok = not bad and not error
    failed += not ok
    print("%s seed %d: %d steps, %d attempts, the count is right after each" % ("PASS" if ok else "FAIL", seed, number + 1, sum(play.want.values())))
    if not ok:
        print("     " + "\n     ".join(bad[:4] + [str(error or "")] + play.log[-8:]))
print("\n%d/%d checks passed" % (many - failed, many))
sys.exit(1 if failed else 0)
