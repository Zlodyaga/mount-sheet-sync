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
    C_GuildInfo={GuildRoster=function() Fire("GUILD_ROSTER_UPDATE") end}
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


sender = client("A")
sender.L.execute("G.Save({true}) combat=true G.Save(nil) tick()")
reload = client("A")
reload.g.saved = sender.g.db.guild.AGUID.pendingDelete
restored = reload.L.execute("""
guild=nil G.Sync()
db.guild={AGUID={tag="Test-R",on=false,pendingDelete=saved,peers={},goals={},reset=time()+100}}
guild="Test" combat=true G.Sync() tick()
assert(#sent==0)
combat=false tick(60)
return sent[1]=="1:D" and not db.guild.AGUID.pendingDelete
""")
twin = client("A")      # the mammoth of the Alliance (286) has no row of its own: the others know it by the row of the Horde's (287)
twin.L.execute("""db.drops={["286"]={owner=UnitGUID(),time=time(),n=7}} G.Save({true,false,false,true,true}) tick()""")
told = twin.L.eval("table.concat(sent,' ')")
heard = client("B").L.execute("""G.Save({true,true}) tick() receive("1:S:286:286:120:1:0:286."..math.floor(time()/86400))
local p = G.Current().peers["A-R"]
return G.Count(287) .. " " .. G.Count(287,nil,true) .. " " .. tostring(p.drops[287] ~= nil)""")
regressions = [("B1", restored), ("...and heard under it", heard == "1 1 true"), ("the other faction's twin is told with the number of the row", "287." in told and "286" not in told and twin.L.eval("G.Item(286)==G.Item(287)"))]
for issue, setup, assertion in [
    ("B3", """G.Save({true}) tick() guild=nil Fire('PLAYER_GUILD_UPDATE') tick(11)
      guild='Test' Fire('PLAYER_GUILD_UPDATE') tick()""", "not G.Current() and #sent==1"),
    ("B3, the roster event first", """G.Save({true}) tick() guild=nil Fire('GUILD_ROSTER_UPDATE') Fire('PLAYER_GUILD_UPDATE') tick(11)
      guild='Test' Fire('PLAYER_GUILD_UPDATE') tick()""", "not G.Current() and #sent==1"),
    ("B4", """G.Save({true}) tick()
      for i=1,200 do G.Current().peers[i]={goals={[117]=true},drops={},reset=time()+999,untilTime=0} end
      receive('1:Q:118:0:0:0:0:') tick(15)""", "G.Count(118)==0 and sent[2] and sent[2]:match('^1:S')~=nil"),
    ("a loading screen says 'no guild' for a moment: the choice stays", """G.Save({true}) tick() guild=nil Fire('PLAYER_GUILD_UPDATE')
      guild='Test' Fire('PLAYER_GUILD_UPDATE') tick(11)""", "G.Current() and db.guild.BGUID.on"),
    ("a guild of a connected realm, its realm not named yet at login: the choice stays", """
      home='Other' GetGuildInfo=function() return guild,nil,nil,home end guild=nil G.Sync() guild='Test' G.Save({true}) tick()
      guild=nil G.Sync() n=#sent home=nil guild='Test' G.Sync() tick() quiet=not G.Current() and #sent==n and db.guild.BGUID home='Other' G.Sync() tick(30)""",
     "quiet and G.Current() and G.Info()=='Test-Other' and db.guild.BGUID.on"),
    ("another guild: nothing is shared there; back in the first one the form is filled in, but the consent is new", """G.Save({true,all=true}) tick()
      n=#sent guild='New' G.Sync() tick() away=not G.Current() guild='Test' G.Sync() tick()""",
     "away and n==#sent and not G.Current() and G.Choice()[1] and not G.Choice().all"),
    ("a guild of the same name on another realm: nothing is sent before its realm is known, nor after", """
      home='Other' GetGuildInfo=function() return guild,nil,nil,home end guild=nil G.Sync() guild='Test' G.Save({true}) tick()
      n=#sent guild=nil G.Sync() home=nil guild='Test' G.Sync() tick(5) home='Third' G.Sync() tick(30)""", "n==#sent and not G.Current()"),
    ("the realm never named: after 20 seconds it is the guild of this realm, the saved consent does not fit", """
      home='Other' GetGuildInfo=function() return guild,nil,nil,home end guild=nil G.Sync() guild='Test' G.Save({true}) tick()
      n=#sent guild=nil G.Sync() home=nil guild='Test' G.Sync() tick(25)""", "n==#sent and G.Info()=='Test-R' and not G.Current()"),
    ("from guild to guild within 10 seconds: each loses its own 'for all'", """G.Save({true,all=true}) guild=nil Fire('PLAYER_GUILD_UPDATE') tick(1)
      guild='New' Fire('PLAYER_GUILD_UPDATE') G.Save({true,all=true}) guild=nil Fire('PLAYER_GUILD_UPDATE') tick(11)
      guild='New' Fire('PLAYER_GUILD_UPDATE') new=G.Current() guild='Test' Fire('PLAYER_GUILD_UPDATE')""", "not new and not G.Current()"),
    ("chosen before 3.2.3: the next character finds it filled in too", """G.Save({true,false,true}) tick() db.guildChoice=nil guild=nil G.Sync() guild='Test' G.Sync()
      nick='C' G.Sync()""", "not G.Current() and G.Choice()[1] and G.Choice()[3] and not G.Choice().all"),
    ("two loading screens 9 seconds apart: the choice stays", """G.Save({true}) tick() q={} C_Timer.After=function(d,f) if d==10 then q[#q+1]=f end end
      guild=nil Fire('PLAYER_GUILD_UPDATE') guild='Test' Fire('PLAYER_GUILD_UPDATE') guild=nil Fire('PLAYER_GUILD_UPDATE')
      q[1]() guild='Test' Fire('PLAYER_GUILD_UPDATE') q[2]()""", "#q==2 and G.Current()"),
    ("the next character: filled in, but not joined by itself", """G.Save({true,false,true}) tick() nick='C' n=#sent G.Sync() tick()""",
     "not G.Current() and n==#sent and G.Choice()[1] and G.Choice()[3] and not G.Choice()[2]"),
    ("for all my characters: the next one joins with the same", """G.Save({true,false,true,all=true}) tick() nick='C' n=#sent G.Sync() tick(5) early=G.Current() or #sent>n tick(17) G.Sync() tick(3)
      local s=not early and G.Current()""", "s and s[1] and not s[2] and s[3] and s~=db.guild.BGUID and sent[#sent]:find('^1:Q')~=nil"),
    ("...but not in a guild of the same name on another realm", """G.Save({true,all=true}) tick() nick='C' n=#sent G.Sync() tick(5)
      GetGuildInfo=function() return guild,nil,nil,'Other' end G.Sync() tick(30)""", "n==#sent and not G.Current() and G.Info()=='Test-Other'"),
    ("...an edit on one is an edit on all", """G.Save({true,all=true}) nick='C' G.Sync() tick(25) G.Save({true,true}) nick='B' G.Sync()""", "G.Current()[2] and G.Choice().all"),
    ("...off on one is off on all, and each asks to delete its data", """G.Save({true,all=true}) nick='C' G.Sync() tick(25) G.Save(nil) tick(3)
      one=sent[#sent] nick='B' G.Sync() off=not G.Current() tick(3) nick='D' G.Sync()""", "one=='1:D' and off and sent[#sent]=='1:D' and not G.Current()"),
    ("...the tick taken off: who joined only by it leaves and asks to delete its data, who joined itself stays", """G.Save({true}) nick='E' G.Sync() G.Save({true,all=true})
      nick='C' G.Sync() tick(25) joined=G.Current() G.Save({true,false,true}) nick='E' G.Sync() G.Save({true,all=false}) stays=G.Current() tick(3)
      nick='B' G.Sync() self=G.Current() nick='C' G.Sync() tick(3)""", "joined and stays and self and not G.Current() and sent[#sent]=='1:D'"),
    ("...really left the guild: a new invite does not switch it on", """G.Save({true,all=true}) guild=nil Fire('PLAYER_GUILD_UPDATE') tick(11)
      guild='Test' Fire('PLAYER_GUILD_UPDATE') tick()""", "not G.Current()"),
    ("goals stay with the player, unsent, while sharing is off", """G.Save({true}) G.Current().goals[117]=true
      G.Save({[3]=true}) tick() quiet=not sent[#sent]:find("117") G.Save(nil) tick() G.Save({true})""", "quiet and G.Current().goals[117]"),
    ("D", """G.Save({true}) receive('1:S:117:0:0:0:0:') receive('1:D')
      receive('1:Q:118:0:0:0:0:')""", "G.Count(118)==1"),
    (1, "G.Save({true}) s=G.Current() s.goals[117]=true guild=nil IsInGuild=function() return true end G.Sync() tick()",
     "db.guild.BGUID==s and not G.Current() and #sent==0"),
    ("the question does not wait for the list", "C_GuildInfo={GuildRoster=function() end} GetNumGuildMembers=function() return 0 end G.Save({true}) tick() receive('1:S:117:0:0:0:0:')",
     "sent[1]:find('1:Q') and G.Count(117)==1"),
    ("a sender the list does not know: a minute", "G.Save({true}) receive('1:S:117:0:0:0:0:','Fake-R') before=G.Count(117) tick(61)",
     "before==1 and G.Count(117)==0"),
    (2, "G.Save({true}) s=G.Current() s.goals={[117]=true,[118]=true} s.reset=0 C_MountJournal.GetMountInfoByID=function(id) return nil,nil,nil,nil,nil,nil,nil,nil,nil,nil,id==118 end G.People()",
     "s.goals[117] and not s.goals[118]"),
    (3, "G.Save({[5]=true}) tick()", "#sent==0 and not G.Current()"),
    (4, "G.Save({true}) receive('1:S::0:0:0:1:')", "G.Count(117)==0"),
    (5, """G.Save({true}) N=MSS_NS calls=0 N.BossHint=function() return {{id=117,name='M'}} end
      N.GetAllRemaining=function() calls=calls+1 return {{current=true}} end
      N.GroupGoals=function() return {{m={id=117}}} end
      N.BossHintLines('X') before=calls receive('1:S::117:120:1:0:')
      lines=N.BossHintLines('X') N.BossHintLines('X')""", "before==0 and calls==1 and #lines==2"),
    (7, """G.Save({true}) receive('1:S::117:120:1:0:')
      GetGuildRosterInfo=function() return 'A-R',nil,nil,nil,nil,nil,nil,nil,false end before=G.Count(117) tick(61) Fire('GUILD_ROSTER_UPDATE')""",
     "before==1 and G.Count(117)==0 and not G.People()['A-R'].search"),
    (8, """G.Save({true}) tick() local u=MSS_NS.UI u.Toggle() u.SelectTab(7)
      calls=0 u.RequestRefresh=function() calls=calls+1 end
      for i=1,5 do Fire('GUILD_ROSTER_UPDATE') end tick()""", "calls==1"),
]:
    e = client("B")
    regressions.append((issue,e.L.execute(setup+" return "+assertion)))

a,b = client("A"),client("B")
check = a.check
for issue, passed in regressions:
    check("guild regression A"+str(issue), passed)
x,y = a.L.execute,b.L.execute
A,B = a.g,b.g
B.receive("1:Q:117:0:0:0:0:")
B.tick()
check("silent",len(B.sent)==0 and not B.db.guild)
y("G.Save({}) tick()")
check("empty stays private",len(B.sent)==0 and not B.G.Current())
y("G.Save({true}) tick()")
check("initial query", B.sent[1]=="1:Q::0:0:0:0:")
day = int(A.MOCK.now//86400)
for i,expected in enumerate(["117:0:0:0:0:",":117:7199:1:0:",":0:0:0:1:",
                             ":0:0:0:0:117."+str(day),":0:0:0:0:117."+str(day)+".42"],1):
    x("G.Save({[%d]=true,[4]=%s}) s=G.Current() s.goals[117]=true s.search,s.ends=117,nil s.untilTime=time()+7200 s.reason=1 G.Changed() tick()"%(i,str(i>=4).lower()))
    check("single option "+str(i),A.sent[i]=="1:"+("Q" if i==1 else "S")+":"+expected,A.sent[i])
x("G.Save({true,true,true,true,true}) s.goals[117]=true s.search,s.ends=117,nil s.untilTime=time()+7200 G.Changed() G.Changed() tick()")
msg=A.sent[6]
check("alpha 2 state becomes a list",a.L.execute("local s=G.Current().search return s[117]==1"))
check("merged, no extra fields",len(A.sent)==6 and msg=="1:S:117:117:7199:1:1:117."+str(day)+".42",msg)
B.receive(msg)
check("received",y("return G.Current().peers['A-R'].drops[117].n")==42)
check("one searched mount",y("local p=G.Current().peers['A-R'] return p.search[117]==1 and G.Count(117,nil,true)==1 and G.Count(118,nil,true)==0"))
B.receive("1:S::0:0:0:0:")
check("rate",y("return G.Current().peers['A-R'].help"))
for m in ["garbage","x"*241,"1:S::117:7201:1:0:","1:S:"+",".join(["117"]*11)+":0:0:0:0:",
          "1:S::117,118:7199:1:1:","1:S::117,117:7199:1,1:1:","1:S::117:7199:3:1:","1:S::117,:7199:1,1:1:","1:S::0:7199:1:1:"]:
    B.tick()
    B.receive(m)
    check("invalid "+m[:16],y("return G.Current().peers['A-R'].help"))
# a guild member with a newer addon, or with a clock a little off: only the unknown part is skipped, not the whole message
for what,m in [("a goal","117,99999999:118:600:2:1:"),("a search",":99999999,118:600:1,2:1:"),("a drop",":118:600:2:1:99999999.%d"%day),
               ("tomorrow's drop",":118:600:2:1:117.%d.3"%(day+1)),("a drop just over a week old",":118:600:2:1:117.%d"%(day-7))]:
    B.tick()
    B.receive("1:S:"+m)
    check("not known here: "+what+" - the search is still seen",y("return G.Count(118,nil,true)")==1)
check("...and tomorrow's drop is of today",y("G.Current().peers['A-R']=nil return true") and (B.tick(),B.receive("1:S:::0:0:0:") ,B.tick(),B.receive("1:S::0:0:0:0:117.%d.3"%(day+1)),
      y("return G.Current().peers['A-R'].drops[117].day"))[-1]==day)
B.tick()
B.receive("1:S:117:117:7199:1:1:117.%d.42"%day)
y("hidden={} local real=issecretvalue issecretvalue=function(x) return rawequal(x,hidden) or real and real(x) end receive(hidden) receive('1:D',hidden)")
B.receive(msg,"B-R")
B.receive("1:D","A-R","PARTY")
check("roster, self, channel",y("local p=G.Current().peers return p['A-R'] and not p['B-R']"))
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
# alpha 3: several searches in one message, the common list, stopping one and all of them
one, two = client("A"), client("B")
one.L.execute("""
G.Save({false,true}) tick()
local s=G.Current()
s.search,s.untilTime={[117]=1,[118]=2},time()+7200
G.Changed() tick()
""")
packet = one.g.sent[len(one.g.sent)]
check("two searches in one message",packet in ("1:S::117,118:7199:1,2:0:","1:S::118,117:7199:2,1:0:"),packet)
two.L.execute("G.Save({true,true}) tick()")
two.g.receive(packet)
check("…read with their reasons",two.L.execute("local p=G.Current().peers['A-R'] return p.search[117]==1 and p.search[118]==2"))
# each search has its own two hours: a second one does not renew the first, and the guild hears when the first ends
three=client("C")
three.L.execute("""
G.Save({false,true}) tick()
G.Find(117,1) tick()
tick(3600) G.Find(118,2) tick()
""")
s3=lambda code: three.L.eval(code)
check("a second search leaves the first one its time", s3("G.Ends(G.Current(),118)-G.Ends(G.Current(),117)")>=3600)
three.L.execute("before=#sent tick(3601) tick(2)")
check("the first ends in its own hour, the second goes on", s3("not G.Current().search[117] and G.Current().search[118]==2"))
check("...and the guild is told by a message with the second alone", s3("#sent")>s3("before") and s3("sent[#sent]").startswith("1:S::118:"), s3("sent[#sent]"))
three.L.execute("tick() tick(3600) G.People() n=#sent tick(2) tick(2)")
check("the last one too, even if the open page noticed it first", s3("not G.Current().search and sent[#sent]")=="1:S::0:0:0:0:", s3("sent[#sent]"))
three.L.execute("G.Find(117,1) tick(60) tick() G.Find(117,nil) tick() tick() n=#sent tick(7300) tick(2)")
check("a cancelled search sends nothing more when its time comes", s3("#sent==n"), s3("#sent-n"))
three.L.execute("local s=G.Current() s.search,s.ends,s.untilTime={[117]=1},nil,time()+600")
check("a search kept from alpha 7 lives by its old common time", s3("G.Ends(G.Current(),117)-time()")==600)
two.L.execute("""
local ui=MSS_NS.UI
local goals={}
for i=1,2 do goals[i]={section=1,key="k"..i,m={id=116+i,boss="Boss"..i,mount="Mount"..i}} end
MSS_NS.GroupGoals=function() return goals end
C_LFGList={GetAvailableCategories=function() return {} end}
function visible(r)
  while r do if r.IsShown and not r:IsShown() then return false end r=r._parent end
  return true
end
function press(label)
  for _,b in ipairs(ALL_REGIONS) do
    if b._type=="Button" and visible(b) and b:GetText()==label and b:GetScript("OnClick") then b:GetScript("OnClick")(b) return true end
  end
end
function seen(label)
  local n=0
  for _,b in ipairs(ALL_REGIONS) do
    if b._type=="FontString" and visible(b) and tostring(b:GetText()):find(label,1,true) then n=n+1 end
  end
  return n
end
function card(label)
  for _,b in ipairs(ALL_REGIONS) do
    if b._type=="FontString" and visible(b) and b:GetText()==label and b._parent:GetScript("OnClick") then b._parent:GetScript("OnClick")() return true end
  end
end
l=ui.private.L
ui.Toggle() ui.SelectTab(7)
for _,b in ipairs(ALL_REGIONS) do
  if b._type=="Button" and b:GetScript("OnClick") and b._parent==ui.state.group and b._points[1].x==121 then b:GetScript("OnClick")() break end
end
""")
z = lambda code: two.L.execute("return "+code)
check("the guild tab opens on the common list: the person under both targets", z("seen('A') and seen(l.gg_reason)==1 and seen(l.gg_run)==1"),
      (z("seen(l.gg_reason)"), z("seen(l.gg_run)")))
two.L.execute("""
ui=MSS_NS.UI
keep,saved=G.Current(),db.guildChoice
db.guildChoice=nil keep.on=false ui.SelectTab(1) G.Sync() ui.SelectTab(7) ui.Refresh()
function ticks()
  local t={}
  for _,b in ipairs(ALL_REGIONS) do if b._type=="CheckButton" and visible(b) and b._parent==ui.state.group then t[#t+1]=tostring(b.Text:GetText())..tostring(b:GetChecked()) end end
  return table.concat(t,";")
end
FORM,TITLE,ZERO=ticks(),seen(l.gg_title),0
for _,b in ipairs(ALL_REGIONS) do if b._type=="FontString" and visible(b) and tostring(b:GetText())=="0" then ZERO=ZERO+1 end end
keep.on,db.guildChoice=true,saved ui.SelectTab(1) ui.SelectTab(7) ui.Refresh() ui=nil
""")
check("the form says what for; goals and search are ticked, the rest is not; no numbers before anyone is seen",
      z("TITLE==1 and FORM:find(l.gg_1..'true',1,true) and FORM:find(l.gg_2..'true',1,true) and FORM:find(l.gg_3..'false',1,true) and FORM:find(l.gg_4..'false',1,true) and ZERO==0"), (z("FORM"),z("TITLE"),z("ZERO")))
check("a card: search for it", z("card('Boss1') and press(l.gg_find) and G.Current().search[117]==1"))
check("another card: its own button, a second search beside the first", z("card('Boss2') and press(l.gg_find) and G.Current().search[117] and G.Current().search[118] and true"))
check("cancelling one keeps the other", z("press(l.gg_cancel) and G.Current().search[117] and not G.Current().search[118]"))
check("the common list can be refreshed", two.L.execute("""
tick(20) card(l.gg_who) local n=#sent
press(l.gr_refresh) tick() local asking=seen(l.gg_asking) press(l.gr_refresh) tick(2)
return asking==1 and #sent==n+1 and sent[#sent]:find('^1:Q')~=nil"""))
check("the common list shows my own search; cancel all", z("card(l.gg_who) and seen(l.gg_you)>0 and press(l.gg_stopall) and not G.Current().search"))
# 3.2.2: "Need help" chosen on one goal used to stand on every other goal too
check("«Нужна помощь» on one goal, nothing is sent yet", z("card('Boss1') and press(l.gg_reason) and not G.Current().search"))
check("…the next goal keeps «Пойти вместе»", z("card('Boss2') and press(l.gg_find) and G.Current().search[118]==1"), z("(G.Current().search or {})[118]"))
check("…back on the first its own choice is kept", z("card('Boss1') and press(l.gg_find) and G.Current().search[117]==2"), z("(G.Current().search or {})[117]"))
check("…changing a running search changes that goal alone", z("press(l.gg_run) and G.Current().search[117]==1 and card('Boss2') and press(l.gg_reason) and G.Current().search[118]==2 and G.Current().search[117]==1"))
two.L.execute("card(l.gg_who) press(l.gg_stopall) tick(2)")
# the page "Help": what the others need, also what is not on my own list; "Invite" beside "Whisper"
two.L.execute("""
tick(20)
raid=nil
for _,m in ipairs(MSS_NS.CATALOG.items) do if m.kind=="raid" and m.id and not m.ach then raid=m break end end
receive("1:S:118:"..raid.id..":600:2:0:","A-R")
INVITED={}
C_PartyInfo={InviteUnit=function(n) INVITED[#INVITED+1]=n end}
UnitInParty=function(n) return IN and (n=="A-R" or n=="A") end
tick(2) press(l.gg_invite)
""")
check("a card has Invite too", z("#INVITED")==1 and z("INVITED[1]")=="A-R", z("#INVITED"))
two.L.execute("tick(20) receive('1:S:118:'..raid.id..':600:2:0:','A-R') for _,b in ipairs(ALL_REGIONS) do if b._type=='Button' and b._parent==MSS_NS.UI.state.group and b._points[1].x==216 and b:GetScript('OnClick') then b:GetScript('OnClick')() break end end tick()")
two.L.execute("PLACE,MOUNT=MSS_NS.UI.private.Safe(MSS_NS.Shown(raid,'place')),MSS_NS.UI.private.Safe(MSS_NS.Shown(raid,'mount'))")
check("Help: a raid that is not on my own list, with the raid's name", z("seen(MOUNT)")==2 and z("seen(PLACE)")>=1, (z("seen(MOUNT)"),z("seen(PLACE)")))
check("...who looks, why, and who only needs a mount", z("seen(l.gg_seek)")==2 and z("seen(l.gg_reason)")==1 and z("seen(l.gh_need)")==1,
      (z("seen(l.gg_seek)"),z("seen(l.gg_reason)"),z("seen(l.gh_need)")))
two.L.execute("n=#INVITED press(l.gg_invite) after=#INVITED press(l.gg_invited)")
check("...Invite asks once and rests", z("after==n+1 and #INVITED==after"), (z("n"),z("after"),z("#INVITED")))
two.L.execute("tick(11) OLD=C_PartyInfo.InviteUnit C_PartyInfo.InviteUnit=function() error('no') end MSS_NS.UI.Refresh() press(l.gg_invite) REST=seen(l.gg_invited) C_PartyInfo.InviteUnit=OLD MSS_NS.UI.Refresh()")
check("...refused by the game: not called sent", z("REST")==0, z("REST"))
two.L.execute("n=#INVITED press(l.gg_invite) after=#INVITED IN=true Fire('GROUP_ROSTER_UPDATE') tick()")
check("...joined: In group", z("seen(l.gg_ingroup)+(press(l.gg_ingroup) and 1 or 0)")>=1 and z("#INVITED==after"))
two.L.execute("IN=nil tick(11) card(MSS_NS.UI.private.Safe(MSS_NS.Shown(G.Item(118),'mount'))) tick()")
check("...a click on another card opens it", z("press(l.gg_invite)"))
two.L.execute("was=G.Current()[3] for _,b in ipairs(ALL_REGIONS) do if b._type=='CheckButton' and visible(b) and b.Text and b.Text:GetText()==l.gg_3 then b:GetScript('OnClick')(b) break end end")
check("...ready to help is switched here", z("G.Current()[3]~=was"), z("tostring(was)"))
two.L.execute("receive('1:D','A-R') tick(2)")
check("...nobody needs anything: said so", z("seen(l.gh_empty:match('^(.-%.)'))")==1)
two.L.execute("MSS_NS.UI.GroupProbe.show(true,true) MSS_NS.UI.Refresh()")
two.L.execute("""
local s=G.Current()
s.search,s.untilTime={},time()+7200
for i=1,10 do s.search[1000+i]=1 end
MSS_NS.GroupGoals=function() local m={id=117,boss="Glory",mount="M"} return {{section=1,key="a",m=m,raid="One"},{section=1,key="b",m=m,raid="Two"}} end
MSS_NS.UI.Refresh()
""")
check("ten searches: the button is dim and does nothing", z("card('Glory')") and z("not press(l.gg_find) and seen('10/10')==1"))
check("an achievement of several raids is one card in the guild", z("seen('One')==0 and seen('Two')==0 and seen('Glory')>=1"))
# my goals on top, what is left of the achievement, its window
two.L.execute("""
ui=MSS_NS.UI
local s=G.Current()
s.search,s.goals=nil,{}
MSS_NS.GroupGoals=function() return {
  {section=1,key="g",m={id=117,ach=500,boss="Glory",mount="M"},also={id=119,ach=500,boss="Glory",mount="Second"}},
  {section=2,key="b",m={id=118,boss="Boss2",mount="N"}}} end
GetAchievementNumCriteria=function() return 13 end
GetAchievementCriteriaInfo=function(_,i) return "Part "..i,8,i<=12-(more or 0),0,0,nil,0,600+i end
GetAchievementInfo=function(id) return id,"n",0,false,0,0,0,"about "..id end
opened=nil
ui.private.ShowAchievement=function(id) opened=id end
ui.Refresh()
function order(...)   -- the texts of the list on the left, from top to bottom
  local want,at={...},{}
  for i,r in ipairs(FRAMES) do
    if visible(r) and r._parent and r._parent._pool then
      for _,k in ipairs(r._children) do
        if k._type=="FontString" and visible(k) then
          for n,w in ipairs(want) do if k:GetText()==w and not at[n] then at[n]=i end end
        end
      end
    end
  end
  for n=1,#want do if not at[n] or n>1 and at[n]<=at[n-1] then return false end end
  return true
end
function tip(label)
  for _,b in ipairs(ALL_REGIONS) do
    if b._type=="FontString" and visible(b) and b:GetText()==label and b._parent:GetScript("OnEnter") then
      b._parent:GetScript("OnEnter")(b._parent)
      return table.concat(GameTooltip.lines,"|")
    end
  end
end
""")
check("no goals yet: no section of its own", z("seen(l.gg_mygoals)==0 and order('Glory','Boss2')"))
check("one achievement with two mounts: both on the card", z("seen('M, Second')>=1"))
check("what is left: only the open part, the count above", z("card('Glory') and seen('- Part 13')==1 and seen('- Part 12')==0 and seen(l.gr_todo..' (1)')==1"))
check("a click on the part opens it", z("card('- Part 13') and opened==613"), z("opened"))
check("the button opens the whole achievement", z("press(l.gr_openach) and opened==500"), z("opened"))
check("the line «done 12 of 13» too, its tooltip lists the rest",
      z("card(string.format(l.gr_done,12,13)) and opened==500 and tip(string.format(l.gr_done,12,13)):find('- Part 13',1,true)~=nil"))
check("the tooltip of a part says what to do", "about 613" in str(z("tip('- Part 13')")), z("tip('- Part 13')"))
two.L.execute("more=8 ui.Refresh()")
check("many parts: five and «N more»", z("seen('- Part 9')==1 and seen('- Part 10')==0 and seen('- '..string.format(l.gr_more,4))==1"))
two.L.execute("""
G.Current().goals={[118]=true}
ui.Refresh()
""")
check("my goals come first under their own heading", z("order(l.gg_mygoals..' 1/10','Boss2',l.gr_ach,'Glory')"))
two.L.execute("G.Current().goals={[119]=true} ui.Refresh()")
check("the second mount of the achievement, ticked in an older version, counts for the card",
      z("G.Current().goals[117] and not G.Current().goals[119] and order(l.gg_mygoals..' 1/10','Glory',l.gr_hard,'Boss2')"))
two.L.execute("""
other=nil
for _,m in ipairs(MSS_NS.CATALOG.items) do if m.kind=="raid" and m.id==349 then other=m end end
G.Current().goals={[349]=true}
ui.Refresh()
""")
check("a goal the list no longer has is still shown and can be taken back",
      z("order(l.gg_mygoals..' 1/10',MSS_NS.Shown(other,'boss')) and card(MSS_NS.Shown(other,'boss'))"))
two.L.execute("""
for _,b in ipairs(ALL_REGIONS) do
  if b._type=="CheckButton" and visible(b) and b._parent==ui.state.group then b:GetScript("OnClick")(b) break end
end
""")
check("taken back: the section is gone", z("not next(G.Current().goals) and seen(l.gg_mygoals)==0"))
loader = b.L.eval("function(src) assert(loadstring(src,'@Guild.lua'))('MountSheetSync', MSS_NS) end")
loader((Path(__file__).resolve().parents[2]/"Guild.lua").read_text(encoding="utf-8"))
check("reload same guild",y("G=MSS_NS.Guild G.Sync() return G.Current().on"))
y("MSS_NS.UI.Toggle() MSS_NS.UI.SelectTab(7) for _,b in ipairs(ALL_REGIONS) do if b._type=='Button' and b:GetScript('OnClick') and b._parent==MSS_NS.UI.state.group and b._points[1].x==121 then b:GetScript('OnClick')() break end end")
y("G.Changed() guild='New' G.Sync() tick()")
check("guild change",not B.G.Current())
a.finish()
