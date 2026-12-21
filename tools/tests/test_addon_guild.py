from pathlib import Path
from addon_env import start


def client(name):
    env = start()
    env.g.nick = name
    env.L.execute("""
    G=MSS_NS.Guild
    guild="Test"
    UnitName=function() return nick end
    UnitGUID=function() return nick.."GUID" end
    GetNormalizedRealmName=function() return "R" end
    GetGuildInfo=function() return guild end
    IsInGuild=function() return guild~=nil end
    GetNumGuildMembers=function() return 2 end
    GetGuildRosterInfo=function(i)
      return i==1 and "A-R" or "B-R",nil,nil,nil,nil,nil,nil,nil,true
    end
    Enum=Enum or {}
    Enum.SendAddonMessageResult={AddonMessageThrottle=4,ChannelThrottle=5,AddOnMessageLockdown=6,InChatMessagingLockdown=7}
    sent={}
    InCombatLockdown=function() return combat end
    C_ChatInfo={RegisterAddonMessagePrefix=function(p) prefix=p end,
      SendAddonMessage=function(p,m,c)
        assert(c=="GUILD" and p==prefix and #m<=240)
        table.insert(sent,m)
        return result or 0
      end}
    function tick(n) MOCK.now=MOCK.now+(n or 1) RunTimers() end
    function receive(m,name,ch) Fire("CHAT_MSG_ADDON","MSSGroup1",m,ch or "GUILD",name or "A-R") end
    G.Sync()
    db=MSS_NS.GetDB()
    db.drops={["117"]={owner=UnitGUID(),time=time(),n=42},["118"]={owner="Alt",time=time(),n=1234}}
    """)
    return env


a,b = client("A"),client("B")
check = a.check
x,y = a.L.execute,b.L.execute
A,B = a.g,b.g
B.receive("1:Q:117:0:0:0:0:")
B.tick()
check("silent",len(B.sent)==0 and not B.db.guild)
y("G.Save({}) tick()")
check("empty query", B.sent[1]=="1:Q::0:0:0:0:")
day = int(A.MOCK.now//86400)
for i,expected in enumerate(["117:0:0:0:0:",":117:7199:1:0:",":0:0:0:1:",
                             ":0:0:0:0:117."+str(day),":0:0:0:0:"],1):
    x("G.Save({[%d]=true}) s=G.Current() s.goals[117]=true s.search=117 s.untilTime=time()+7200 s.reason=1 G.Changed() tick()"%i)
    check("single option "+str(i),A.sent[i]=="1:"+("Q" if i==1 else "S")+":"+expected,A.sent[i])
x("G.Save({true,true,true,true,true}) s.goals[117]=true s.search=117 s.untilTime=time()+7200 G.Changed() G.Changed() tick()")
msg=A.sent[6]
check("merged, no extra fields",len(A.sent)==6 and msg=="1:S:117:117:7199:1:1:117."+str(day)+".42",msg)
B.receive(msg)
check("received",y("return G.Current().peers['A-R'].drops[117].n")==42)
B.receive("1:S::0:0:0:0:")
check("rate",y("return G.Current().peers['A-R'].help"))
for m in ["garbage","1:S:99999999:0:0:0:0:","x"*241,"1:S::117:7201:1:0:","1:S:"+",".join(["117"]*11)+":0:0:0:0:"]:
    B.tick()
    B.receive(m)
    check("invalid "+m[:16],y("return G.Current().peers['A-R'].help"))
y("hidden={} local real=issecretvalue issecretvalue=function(x) return rawequal(x,hidden) or real and real(x) end receive(hidden) receive('1:D',hidden)")
B.receive(msg,"Fake-R")
B.receive(msg,"B-R")
B.receive("1:D","A-R","PARTY")
check("roster, self, channel",y("local p=G.Current().peers return p['A-R'] and not p['Fake-R'] and not p['B-R']"))
y("local p=G.Current().peers for i=1,199 do p[i]=p['A-R'] end")
check("200 peers",y("local p=G.Current().peers local n=0 for _ in pairs(p) do n=n+1 end return n")==200)
y("GetNumGuildMembers=function() return 3 end local old=GetGuildRosterInfo GetGuildRosterInfo=function(i) if i==3 then return 'C-R' end return old(i) end")
B.receive(msg,"C-R")
check("reject 201",y("return not G.Current().peers['C-R']"))
B.tick(7200)
check("search expires",y("G.People() return not G.Current().peers['A-R'].search"))
B.tick(604801)
check("week and drop expiry",y("G.People() return not next(G.Current().peers)"))
x("combat=true G.Changed() tick()")
check("combat",len(A.sent)==6)
for code in range(4,8):
    A.combat=False
    A.result=code
    A.tick(60)
    check("retry "+str(code),len(A.sent)==code+3)
x("result=0 G.Save({true}) tick(60)")
check("retry rechecks consent",A.sent[11]=="1:S:117:0:0:0:0:")
B.receive(A.sent[11])
x("G.Save(nil) tick()")
B.receive(A.sent[12])
check("forget",A.sent[12]=="1:D" and y("return not next(G.Current().peers)"))
A.receive(B.sent[1],"B-R")
A.tick(15)
check("disabled",len(A.sent)==12)
# Load a fresh module against the saved character table, as after /reload.
loader = b.L.eval("function(src) assert(loadstring(src,'@Guild.lua'))('MountSheetSync', MSS_NS) end")
loader((Path(__file__).resolve().parents[2]/"Guild.lua").read_text(encoding="utf-8"))
check("reload same guild",y("G=MSS_NS.Guild G.Sync() return G.Current().on"))
y("MSS_NS.UI.Toggle() MSS_NS.UI.SelectTab(7) MSS_NS.UI.Guild(nil,function() end)")
y("G.Changed() guild='New' G.Sync() tick()")
check("guild change",not B.G.Current())
a.finish()
