"""A player without the program (3.3.0): weeks of play from the first login, relogs, three characters, languages, marks by hand, corrected
numbers, ordinary creatures. The attempts and «killed» are counted here, apart from the addon, and compared after every step.

    python3 test_addon_solo_weeks.py              three players
    python3 test_addon_solo_weeks.py 101 160 24   players 101..160, 24 days each
"""
import random
import sys
from addon_env import start, lua_str as q

chars = [("Player-1-A","Аня","HUNTER","Horde",90),("Player-1-B","Боб","MAGE","Alliance",90),("Player-1-C","Вика","PRIEST","Horde",90)]

WEEK, DAY, T0 = 604800, 86400, 1798000200
def weekend(t): return T0 + 3*DAY + ((t - T0 - 3*DAY)//WEEK + 1)*WEEK
def daily(t): return T0 + 7*3600 + ((t - T0 - 7*3600)//DAY + 1)*DAY
SER = r'''
function DUMP(v) local t = type(v)
  if t == "table" then local o = {} for k, x in pairs(v) do o[#o+1] = "[" .. DUMP(k) .. "]=" .. DUMP(x) end return "{" .. table.concat(o, ",") .. "}" end
  if t == "number" then return string.format("%.17g", v) elseif t == "string" then return string.format("%q", v) end return tostring(v) end'''


def play(seed, days, more=True):
    rnd = random.Random(seed)
    db = "MountSheetSyncDB = nil"; now = T0; bad = []
    tries, killed, saved, world, rares = {}, {}, {}, {}, {}   # what must come out
    def note(s): bad.append(s); print("!!", s)
    session = 0
    stat = dict(keys=0, tries=0, rows=0, done=0)
    while now < T0 + days*DAY:
        session += 1; guid, name, cls, side, level = rnd.choice(chars)
        sv = "{" + ",".join("{%s,%d,%d,{%s}}" % (q(n), im, d, ",".join(map(q, bs))) for (g, w, im, d), (n, bs) in saved.items() if g == guid and w == weekend(now)) + "}"
        wd = "{" + ",".join('{%s,%d}' % (q(b), e) for (g, w), l in world.items() if g == guid and w == weekend(now) for b, e in l) + "}"
        before = db + SER + '''
    MOCK.now, MOCK.name, MOCK.guid, MOCK.untilReset = %d, "%s", "%s", %d
    MOCK.inst = { name = "Оргриммар", type = "none", diff = 0, max = 0, id = 1 }
    WE, DE = %d, %d
    C_DateAndTime.GetSecondsUntilWeeklyReset = function() while WE <= MOCK.now do WE = WE + 604800 end return WE - MOCK.now end
    C_DateAndTime.GetSecondsUntilDailyReset = function() while DE <= MOCK.now do DE = DE + 86400 end return DE - MOCK.now end
    UnitClass = function() return "%s", "%s", 1 end UnitFactionGroup = function() return "%s", "%s" end UnitLevel = function() return %d end GetMaxLevelForLatestExpansion = function() return 90 end
    SAVED, BOSSES = %s, %s
    function GetNumSavedInstances() return #SAVED end
    function GetSavedInstanceInfo(i) local v = SAVED[i] return v[1], 100 + i, WE - MOCK.now, v[3], true, false, 1, true, 25, "D" .. v[3], #v[4], 1, false, v[2] end
    function GetSavedInstanceEncounterInfo(i, j) return SAVED[i][4][j], 1, true, false end
    function GetNumSavedWorldBosses() return #BOSSES end
    function GetSavedWorldBossInfo(i) return BOSSES[i][1], BOSSES[i][2], WE - MOCK.now end
    ''' % (now, name, guid, weekend(now)-now, weekend(now), daily(now), cls, cls, side, side, level, sv, wd)
        if more: before += 'GetLocale = function() return "%s" end\n' % rnd.choice(['ruRU', 'enUS', 'deDE'])
        env = start(with_sheet=False, before=before, guard=False); L, g = env.L, env.g
        L.execute('''S = MSS_NS LAST = nil assert(S.standalone, "not standalone")
    function GetNumLootItems() return LOOT and 1 or 0 end function GetLootSourceInfo() return LOOT, 1 end
    function UnitExists(u) return TARGET ~= nil end
    UnitGUID = function(u) if u == nil or u == "player" then return MOCK.guid end return TARGET and TARGET.guid end
    UnitName = function(u) if u == nil or u == "player" then return MOCK.name end return TARGET and TARGET.name end
    UnitIsDead = function() return true end
    function tick(n) for i = 1, n or 6 do Advance(2) RunTimers() end end
    Fire("PLAYER_ENTERING_WORLD") Fire("UPDATE_INSTANCE_INFO") tick()
    function list(t) local o = {} for k, v in pairs(t or {}) do o[#o+1] = tostring(v) end return table.concat(o, ",") end
    ''')
        if session == 1:
            rows = [r.split("\1") for r in L.eval('(function() local o = {} for i, m in ipairs(S.CATALOG.items) do o[#o+1] = table.concat({ i, m.kind, m.id or 0, list(m.e), list(m.d), m.im or 0, m.boss, m.place or "", tostring(m.every), tostring(m.group or m.src), tostring(m.any), S.AttemptKey(m), m.mount }, "\1") end return table.concat(o, "\\n") end)()').split("\n")]
            mounts = [r.split("\1") for r in L.eval('(function() local o = {} for i, m in ipairs(S.CATALOG.mounts) do o[#o+1] = table.concat({ i, m.kind, m.id or 0, list(m.e), list(m.d), m.boss, tostring(m.group or m.src), tostring(m.any), S.AttemptKey(m), list(m.names), list(m.npcs) }, "\1") end return table.concat(o, "\\n") end)()').split("\n")]
            raids = [r for r in rows if r[1] == "raid" and r[3] and "," not in r[3] and r[4]]; bosses = [r for r in rows if r[1] == "world" and r[3]]; daylies = [r for r in rows if r[1] == "rare" and r[8] == "daily" and "/" not in r[6]]
            mobs = {r[2] for r in rows if r[9] == "mobs"}; herds = [m for m in mounts if m[2] in mobs and m[10]]; assert herds
            npc = {m[5]: m[10].split(",")[0] for m in mounts if m[1] == "rare" and m[10]}; fronts = set(L.eval("(function() local o = {} for _, m in ipairs(S.CATALOG.mounts) do if S.FrontTaken(m.id, S.GetPlayer().key) ~= nil then o[#o+1] = m.boss end end return table.concat(o, \"\\1\") end)()").split("\1")); daylies = [r for r in daylies if r[6] in npc and r[6] not in fronts]; own = set()
            assert raids and bosses and daylies, (len(raids), len(bosses), len(daylies))
        def compare(what):
            got = dict(x.split("\t") for x in L.eval('(function() local o = {} for _, m in ipairs(S.GetAttemptsList()) do o[#o+1] = S.AttemptKey(m.raw or m) .. "\\t" .. m.n end return table.concat(o, "\\n") end)()').split("\n"))
            for m in mounts:
                stat["keys"] += m[8] in got; stat["tries"] += int(got.get(m[8], 0))
                if m[8] in got and int(got[m[8]]) != tries.get(m[8], 0): note("seed %d session %d %s: attempts of %s: %s, must be %d" % (seed, session, what, m[8], got[m[8]], tries.get(m[8], 0)))
            for c in chars:
                res = L.eval('(function(k) for _, c in ipairs(S.GetAllRemaining()) do if c.name == k then local o = {} for _, e in ipairs(c.r.items) do o[#o+1] = table.concat({ e.item.kind, list(e.item.e), list(e.item.d), e.item.boss, tostring(e.done == true), tostring(e.item.every) }, "\\t") end return table.concat(o, "\\n") end end end)("%s")' % c[1])
                if not res: continue
                for r in (x.split("\t") for x in res.split("\n")):
                    stat["rows"] += 1; stat["done"] += r[4] == "true"
                    kd = killed.get((c[0], weekend(now)), set())
                    if r[0] == "raid" and r[1]:
                        ds = [d for e, d in kd if e in r[1].split(",")]
                        if r[4] == "true" and not ds: note("seed %d session %d %s: %s done for %s, never killed this week" % (seed, session, what, r[3], c[1]))
                        if r[4] == "false" and ds and r[2] and set(r[2].split(",")) <= set(ds): note("seed %d session %d %s: %s killed %s, still left for %s" % (seed, session, what, r[3], ds, c[1]))
                    elif r[0] == "world" and r[1]:
                        must = any(e in r[1].split(",") for e, d in kd)
                        if (r[4] == "true") != must: note("seed %d session %d %s: world %s %s for %s" % (seed, session, what, r[3], r[4], c[1]))
                    elif r[0] == "rare" and r[5] == "daily" and r[3] not in fronts:
                        must = rares.get((c[0], r[3]), 0) == daily(now)
                        if (r[4] == "true") != must: note("seed %d session %d %s: rare %s %s for %s" % (seed, session, what, r[3], r[4], c[1]))
        now = int(L.eval("MOCK.now"))
        compare("login")
        for _ in range(rnd.randint(0, 6)):
            now = int(L.eval("MOCK.now")); w = weekend(now)
            if w - now < 4000 or daily(now) - now < 4000: break
            x = rnd.random(); kd = killed.setdefault((guid, w), set())
            if more and x > .97:   # a row «not farmed» and back
                L.execute("(function() local l = S.GetRemaining().items local e = l[%d %% #l + 1] if S.AddPlan(e.item, 'row', false) then tick(1) OFFS = (OFFS or 0) + 1 S.AddPlan(e.item, 'row', true) tick(1) end end)()" % rnd.randint(1, 500)); continue
            if x > .92 and x <= .97:   # ordinary creatures: every corpse is an attempt
                r = rnd.choice(herds); n = rnd.choice(r[10].split(","))
                for _ in range(rnd.randint(1, 5)):
                    L.execute('TARGET = { guid = "Creature-0-1-1-1-%s-%08X", name = "Моб" } LOOT = TARGET.guid Fire("LOOT_READY", false) tick(1) LOOT = nil TARGET = nil Fire("LOOT_CLOSED") Advance(%d)' % (n, rnd.getrandbits(32), rnd.choice([5, 40, 1000])))
                    for m in mounts:
                        if m[1] == "rare" and n in m[10].split(","): tries[m[8]] = tries.get(m[8], 0) + 1
                continue
            if x < .06:    # world boss by hand
                r = rnd.choice(bosses); e = r[3].split(",")[0]
                if (e, "0") in kd: continue
                L.execute("S.AddManual(%s) tick(1)" % q(r[6])); kd.add((e, "0"))
                hit = lambda m: m[1] == "world" and e in m[3].split(",")
            elif x < .1:   # the number corrected in the game
                m = rnd.choice(mounts); n = rnd.randint(0, 40)
                ok = L.eval("(function(k) for _, e in ipairs(S.GetAttemptsList()) do if S.AttemptKey(e.raw) == k then return S.SetAttempts(e.raw, %d) end end end)(%s)" % (n, q(m[8])))
                if ok: tries[m[8]] = n
                continue
            elif x < .6:
                r = rnd.choice(raids); d = rnd.choice(r[4].split(","))
                if (r[3], d) in kd: continue
                L.execute('MOCK.inst = { name = %s, type = "raid", diff = %s, max = 25, id = %s } Fire("PLAYER_ENTERING_WORLD") tick(3) Advance(%d)' % (q(r[7]), d, r[5], rnd.randint(60, 1500)))
                L.execute('Fire("ENCOUNTER_START", %s, %s, %s, 25) Advance(90) Fire("ENCOUNTER_END", %s, %s, %s, 25, 1) Fire("BOSS_KILL", %s, %s) tick(2)' % (r[3], q(r[6]), d, r[3], q(r[6]), d, r[3], q(r[6])))
                kd.add((r[3], d)); saved.setdefault((guid, w, int(r[5]), int(d)), (r[7], []))[1].append(r[6])
                L.execute('MOCK.inst = { name = "Оргриммар", type = "none", diff = 0, max = 0, id = 1 } Fire("PLAYER_ENTERING_WORLD") tick(2)')
                hit = lambda m: m[1] == "raid" and r[3] in m[3].split(",") and (not m[4] or d in m[4].split(","))
            elif x < .75:
                r = rnd.choice(bosses); e = r[3].split(",")[0]
                if (e, "0") in kd: continue
                L.execute('Fire("BOSS_KILL", %s, %s) tick(2)' % (e, q(r[6]))); kd.add((e, "0")); world.setdefault((guid, w), []).append((r[6], int(e)))
                hit = lambda m: m[1] == "world" and e in m[3].split(",")
            else:
                r = rnd.choice(daylies)
                if rares.get((guid, r[6])) == daily(now): continue
                L.execute('TARGET = { guid = "Creature-0-1-1-1-%s-%08X", name = %s } LOOT = TARGET.guid Fire("PLAYER_TARGET_CHANGED") Fire("LOOT_READY", false) tick(2) LOOT = nil TARGET = nil Fire("LOOT_CLOSED")' % (npc[r[6]], rnd.getrandbits(32), q(r[6])))
                rares[(guid, r[6])] = daily(now)
                hit = lambda m: m[1] == "rare" and m[5] == r[6]
            for m in mounts:
                if hit(m): tries[m[8]] = tries.get(m[8], 0) + 1
            if rnd.random() < .3: now = int(L.eval("MOCK.now")); compare("after " + r[6])
        if rnd.random() < .5:   # the game tells its lockouts once more
            L.execute("SAVED, BOSSES = {}, {} Fire('UPDATE_INSTANCE_INFO') tick()")
        now = int(L.eval("MOCK.now")); compare("logout")
        if L.eval("S.lastError and tostring(S.lastError.text)"): note("error: %s" % L.eval("S.lastError.text"))
        L.execute('Fire("PLAYER_LOGOUT")'); db = "MountSheetSyncDB = " + L.eval("DUMP(MountSheetSyncDB)") + "\n"
        now = int(L.eval("MOCK.now")) + rnd.choice([5, 60, 3600, 20000, 90000, 200000])
    return "seed %d: %d sessions, %d attempts" % (seed, session, sum(tries.values())), bad, stat


args = [int(a) for a in sys.argv[1:]] or [1, 3, 12]
ok = total = 0
for seed in range(args[0], args[1] + 1):
    text, bad, stat = play(seed, args[2])
    for name, good in ((text + ": the addon counts the same", not bad), ("...and there was something to compare", stat["tries"] > 100 and stat["done"] > 50)):
        total += 1; ok += good
        print(("PASS " if good else "FAIL ") + name, "" if good else stat)
print("\n%d/%d checks passed" % (ok, total))
sys.exit(ok != total)
