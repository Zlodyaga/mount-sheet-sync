"""Two players of one guild, each with their own game: who sees whose search, and how soon.

The game's guild list is stale until it is asked for (C_GuildInfo.GuildRoster), it answers at most once in 10 seconds,
and other windows may have used that answer up: exactly where the search used to get lost (22.12.2026, 3.2.0-alpha4).

    python3 test_addon_guild_pair.py
"""
from addon_env import start

NAMES = ("A", "B")


class World(object):
    def __init__(self, notice=True):
        self.now, self.notice = 0, notice
        self.members, self.online, self.p = {"A", "B"}, set(), {}
        self.log = []

    def login(self, name, saved=None, deaf=0):
        """deaf: seconds the game does not answer the request for the list (its limit is used up)."""
        env = start()
        self.p[name] = env
        env.deaf, env.asked = self.now + deaf, -99
        env.view, env.due = {}, []
        self.online.add(name)
        env.g.nick, env.g.saved = name, saved
        env.g.py_send = lambda m, me=name: self.send(me, m)
        env.g.py_roster = lambda me=name: self.ask(me)
        env.g.py_member = lambda i, me=name: self.row(me, i)
        env.g.py_count = lambda me=name: len(self.p[me].view)
        env.L.execute("""
        G=MSS_NS.Guild
        UnitName=function() return nick end
        UnitGUID=function() return nick.."GUID" end
        GetNormalizedRealmName=function() return "R" end
        GetGuildInfo=function() return "Test" end
        IsInGuild=function() return true end
        GetNumGuildMembers=function() return py_count() end
        GetGuildRosterInfo=function(i)
          local v=py_member(i)
          if v then return v[1],"Member",1,90,"Mage","Zone","","",v[2],0,"MAGE" end
        end
        Enum=Enum or {}
        Enum.SendAddonMessageResult={Success=0,AddonMessageThrottle=3,ChannelThrottle=8,NotInGuild=10,AddOnMessageLockdown=11}
        C_GuildInfo={GuildRoster=function() py_roster() end}
        C_ChatInfo={RegisterAddonMessagePrefix=function() return 0 end,SendAddonMessage=function(_,m) py_send(m) return 0 end}
        local queue={}
        C_Timer.After=function(s,fn) queue[#queue+1]={at=MOCK.now+s,fn=fn} end
        function step()
          MOCK.now=MOCK.now+1
          local now=queue queue={}
          for _,t in ipairs(now) do if t.at<=MOCK.now then t.fn() else queue[#queue+1]=t end end
        end
        function sees(name,id)
          local p=G.People()[name.."-R"]
          return p and p.search and p.search[id] and true or false
        end
        function find(id)
          local s=G.Current()
          s.search=s.search or {}
          s.search[id],s.untilTime=1,time()+7200
          G.Changed()
        end
        if saved then MSS_NS.GetDB().guild=saved end
        """)
        for other in self.online - {name}:   # the others learn only that something changed, and only if the game says so
            if self.notice: self.p[other].due.append((self.now + 1, True))
        env.g.Fire("PLAYER_GUILD_UPDATE", "player")
        return env

    def ask(self, me):
        env = self.p[me]
        if self.now < env.deaf or self.now - env.asked < 10: return
        env.asked = self.now
        env.due.append((self.now + 1, False))

    def row(self, me, i):
        rows = sorted(self.p[me].view.items())
        return self.p[me].L.table(*rows[int(i) - 1]) if 1 <= i <= len(rows) else None

    def send(self, me, msg):
        self.log.append((self.now, me, msg))
        for other in self.online - {me}: self.p[other].inbox = getattr(self.p[other], "inbox", []) + [(self.now + 1, me, msg)]

    def run(self, seconds):
        for _ in range(seconds):
            self.now += 1
            for name in sorted(self.online):
                env = self.p[name]
                for at, notice in [d for d in env.due if d[0] <= self.now]:
                    env.due.remove((at, notice))
                    if not notice: env.view = {m + "-R": m in self.online for m in self.members}
                    env.g.Fire("GUILD_ROSTER_UPDATE", notice)
                box, env.inbox = [m for m in getattr(env, "inbox", []) if m[0] <= self.now], [m for m in getattr(env, "inbox", []) if m[0] > self.now]
                for _, who, msg in box: env.g.Fire("CHAT_MSG_ADDON", "MSSGroup1", msg, "GUILD", who + "-R")
                env.g.step()

    def sees(self, a, b, mount): return bool(self.p[a].g.sees(b, mount))


first = None


def check(name, ok, extra=None):
    first.check(name, ok, extra)


for notice in (True, False):
    how = "the game tells of changes" if notice else "the game says nothing"
    # B logs in after A: A's list still has B offline
    w = World(notice)
    w.online = set()
    a = w.login("A")
    first = first or a
    a.L.execute("G.Save({true,true})")
    w.run(20)
    a.g.find(117)
    w.run(5)
    b = w.login("B")
    b.L.execute("G.Save({true,true})")
    w.run(4)
    b.g.find(118)
    w.run(15)
    check("%s: B logged in later - A sees B's search" % how, w.sees("A", "B", 118), w.log)
    check("%s: ...and B sees A's" % how, w.sees("B", "A", 117), w.log)
    talk = len(w.log)
    w.run(300)
    check("%s: ...then it is quiet, and both are still seen" % how, len(w.log) - talk <= 2 and w.sees("A", "B", 118) and w.sees("B", "A", 117), w.log[talk:])

    # B is a new member, and the game does not answer B's request for the list for half a minute
    w = World(notice)
    w.members = {"A"}
    a = w.login("A")
    a.L.execute("G.Save({true,true})")
    w.run(20)
    a.g.find(117)
    w.run(5)
    w.members.add("B")
    b = w.login("B", deaf=30)
    b.L.execute("G.Save({true,true})")
    w.run(3)
    b.g.find(118)
    w.run(15)
    check("%s: B has just joined, no list yet - both see each other" % how, w.sees("A", "B", 118) and w.sees("B", "A", 117),
          (w.sees("A", "B", 118), w.sees("B", "A", 117), w.log))
    w.run(120)
    check("%s: ...and later too" % how, w.sees("A", "B", 118) and w.sees("B", "A", 117), w.log)

    # B leaves the game: the search is not shown for long
    w.online.discard("B")
    w.run(5)
    if notice: a.g.Fire("GUILD_ROSTER_UPDATE", True)
    a.L.execute("G.Open()")
    w.run(75)
    a.L.execute("G.Open()")
    w.run(15)
    check("%s: B logged off - no search a minute later" % how, not w.sees("A", "B", 118), w.p["A"].view)

# A's list is stale for minutes (the game does not answer): a search that has come must not vanish after a minute
w = World()
a = w.login("A")
a.L.execute("G.Save({true,true})")
w.run(20)
a.deaf = w.now + 300
b = w.login("B")
b.L.execute("G.Save({true,true})")
w.run(3)
b.g.find(118)
w.run(200)
check("the list is stale for minutes: B's search stays", w.sees("A", "B", 118), w.p["A"].view)

# "Refresh": what got lost is asked for again, one question for any number of clicks
w = World()
a, b = w.login("A"), w.login("B")
for e in (a, b): e.L.execute("G.Save({true,true})")
w.run(40)
b.g.find(118)
w.log, kept = [], w.send
w.send = lambda me, msg: None   # the message about B's search never arrives
w.run(5)
w.send = kept
check("a lost search is not seen", not w.sees("A", "B", 118))
a.L.execute("G.Refresh() G.Refresh() G.Refresh()")
check("Refresh says that it is asking", a.L.execute("return G.Asking()"))
w.run(10)
check("...the search is there within 10 seconds, one question", w.sees("A", "B", 118) and len([m for m in w.log if m[1] == "A" and ":Q:" in m[2]]) == 1, w.log)
w.run(2)
check("...and it can be pressed again", not a.L.execute("return G.Asking()"))

first.finish()
