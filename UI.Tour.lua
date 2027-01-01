--[[
Mount Sheet Sync — инструкция по окну («?» справа вверху)
=========================================================
Каждая вкладка объясняет себя по шагам: окно затемнено, один участок обведён, рядом — что это и как работает.
На это время окно рисует пример с вымышленными персонажами и игроками (Example): функции данных подменяются
только на время одной перерисовки и сразу возвращаются. В сохранения, гильдию и чат пример не попадает.
]]
local _,ns=...
local UI=ns.UI
local S,P=UI.state,UI.private
local L,Skin=P.L,P.Skin

---------------------------------------------------------------------------
-- Пример
---------------------------------------------------------------------------
-- маунт каталога: попытки, шанс одной
local MOUNTS={
  {363,42,.01},{304,57,.01},{183,118,.017},{349,23,.01},{445,9,.01},
  {69,64,.008},{185,31,.01},{213,76,.03},{473,28,.0005},{515,15,.0005},{1314,12,.01},
  {1500,18,.03},   -- each difficulty has its own save: letters instead of a circle
  {1818,6,.01},    -- too early for the first and the last of them: the column of levels, the grey line, the number in the grid
}
local LEVELS={72,nil,nil,nil,45}   -- the others are of the highest level
local CLASSES={"DRUID","MAGE","PALADIN","SHAMAN","DEATHKNIGHT"}

local function split(text)
  local out={}
  for v in text:gmatch("[^|]+") do out[#out+1]=v end
  return out
end

local function Example()
  local names,members,titles=split(L.demo_names),split(L.demo_guild),split(L.demo_titles)
  local now=time()
  local byId,ach={},{}
  for _,m in ipairs(ns.CATALOG.items) do
    if m.id and not m.ach and not byId[m.id] then byId[m.id]=m end
    if m.src=="reward" and m.ach and #ach<9 then ach[#ach+1]=m end
  end
  -- "Achievements": what is earned here is part of the example, not the player's own collection (demo, read by AchievementDone)
  local rewards,want={},{raid=3,dungeon=2,mplus=1,saddle=4}
  for _,m in ipairs(ns.CATALOG.rewards) do
    local kind=m.via=="saddle" and "saddle" or m.group
    if m.ach and (want[kind] or 0)>0 then
      want[kind]=want[kind]-1
      rewards[#rewards+1]=setmetatable({demo=want[kind]==0 and (kind=="raid" or kind=="dungeon")},{__index=m})
    end
  end
  local items,tries={},{}
  for _,v in ipairs(MOUNTS) do
    local m=byId[v[1]]
    if m then
      items[#items+1]=m
      tries[m]={v[2],v[3]}
    end
  end

  local all={}
  for i,name in ipairs(names) do
    local r={state="ok",left=0,total=0,generated=now-3600,items={},off={},marked={},early={},level=LEVELS[i]}
    for j,m in ipairs(items) do
      if ns.IsClosed(m,r.level) then   -- the season has moved on since the list above was made: not in the example
      elseif ns.TooEarly(m,r.level) then r.early[#r.early+1]={item=m}
      elseif i>1 and not m.sep and (i*3+j)%7==0 then r.off[#r.off+1]=m
      else
        local killed=m.sep and {N=i<4 or nil,H=i==2 or nil} or nil
        local parts=killed and 3-(killed.N and 1 or 0)-(killed.H and 1 or 0) or 1
        local again=ns.DungeonCycle(m)=="repeat" or nil
        local done=not killed and not again and (i+j)%4==0
        r.items[#r.items+1]={item=m,done=done,killed=killed,partsLeft=parts,repeatable=again}
        if not again then r.total=r.total+(killed and 3 or 1) end
        if not done and not again then r.left=r.left+parts end
      end
    end
    all[i]={name=name,listKey="demo"..i,classFile=CLASSES[i],current=i==1,who={key="demo"..i,name=name},r=r}
  end

  local attempts,drops,kills,earlier={},{},{}
  for i,m in ipairs(items) do
    local n,p=tries[m][1],tries[m][2]
    attempts[i]={name=ns.Shown(m,"mount"),boss=ns.Shown(m,"boss"),n=n,p=p,left=i%#names,diff=m.diff,kind=m.kind,
      id=m.id,je=m.je,im=m.im,raw=m,coins=0}
    if i%3==1 then
      drops[#drops+1]={id=m.id,name=ns.Shown(m,"mount"),boss=ns.Shown(m,"boss"),n=math.ceil(n/2),p=p,sure=true,
        time=now-i*9*86400,char=names[i%#names+1],group=ns.DropGroup(m)}
    elseif i==9 then   -- bought or given, not dropped
      drops[#drops+1]={id=m.id,name=ns.Shown(m,"mount"),boss=ns.Shown(m,"boss"),n=0,p=p,bought=true,time=now-50*86400,char=names[2],group=ns.DropGroup(m)}
    elseif i==2 then   -- collected before the addon: behind the grey line
      earlier={id=m.id,name=ns.Shown(m,"mount"),boss=ns.Shown(m,"boss"),n=0,p=p,old=true,time=0,group=ns.DropGroup(m)}
    end
    kills[i]={id="demo"..i,kind=m.kind,boss=ns.Shown(m,"boss"),instance=ns.Shown(m,"place"),char=names[i%#names+1],charKey="demo"..(i%#names+1),time=now-(#items-i)*2700}
  end
  drops[#drops+1]=earlier

  local classOf,people={},{}
  for i,name in ipairs(names) do
    classOf[name]=CLASSES[i]
    people["demo"..i]={name=name,guid="demo"..i,classFile=CLASSES[i]}
  end
  local function stop(m,char,current,secs,runs)
    return {item=m,diff=m.diff,bosses={ns.Shown(m,"boss")},mounts={ns.Shown(m,"mount")},char=char,name=char,colored=P.ClassColored(char,classOf[char]),current=current,
      seconds=secs,runs=runs,none=1-tries[m][2],drops={}}
  end
  local order,legs={},{420,390,810,560}
  for i,v in ipairs({{3,1},{5,1},{8,2},{6,2}}) do
    if items[v[1]] then order[#order+1]=stop(items[v[1]],names[v[2]],v[2]==1,({300,330,480,420})[i],i%2==1 and 3 or 0) end
  end

  local miss=1
  for _,s in ipairs(order) do miss=miss*s.none end

  local goals,counts={},{}
  local function goal(section,m)
    if not m then return end
    goals[#goals+1]={section=section,key="demo"..#goals,map=m.im,m=m}
    counts["demo"..(#goals-1)]=({3,0,3,1,2,1})[#goals]
  end
  for _,m in ipairs(ach) do
    if #goals<2 and m.group~="mplus" then goal(1,m) end
  end
  goal(2,byId[2569]) goal(2,byId[2607]) goal(3,byId[473]) goal(3,byId[515])
  if byId[265] then goals[#goals+1]={section=4,key="demo265",m=byId[265]} end
  local card=goals[3] or goals[1]
  local groups={}
  for i,title in ipairs(titles) do
    groups[i]={id="demo"..i,status=i==1 and "applied" or "none",section={name=P.Safe(ns.Shown(card.m,"place")),max=20},
      info={name=title,leaderName=members[i],numMembers=20-i*4,age=i*i*150}}
  end

  local peers,online,classes={},{},{}
  for i,name in ipairs(members) do
    peers[name]={goals={},untilTime=now+i*1900,drops={}}
    online[name],classes[name]=i~=3,CLASSES[i+1]
  end
  local a,b,c,d=peers[members[1]],peers[members[2]],peers[members[3]],peers[members[4]]
  a.search,b.goals[card.m.id],c.goals[card.m.id],d.help={[card.m.id]=2},true,true,true
  if items[4] then d.drops[items[4].id]={day=math.floor(now/86400)-2,n=42} end
  local mine={on=true,true,true,true,true,true,goals={[card.m.id]=true},untilTime=now+5400,
    search={[(goals[4] or card).m.id]=1}}

  local chars={}
  for i,name in ipairs(names) do
    chars[i]={name=name,class=CLASSES[i],kills=61-i*9,runs=24-i*4,secs=(24-i*4)*520,drops=0}
    for _,d in ipairs(drops) do if d.char==name and not d.bought then chars[i].drops=chars[i].drops+1 end end
  end
  local week,month,dated,unknown,last=0,0,0,0,0   -- the same drops as on "Dropped"
  for _,d in ipairs(drops) do
    if d.bought then   -- no drop
    elseif d.time>0 then dated,last=dated+1,math.max(last,d.time) else unknown=unknown+1 end
    if d.time>now-30*86400 then month=month+1 end
    if d.time>now-7*86400 then week=week+1 end
  end
  table.sort(chars,function(x,y) return x.name<y.name end)

  local db=setmetatable({kills=kills,chars=people,attemptsView={}},{__index=ns.GetDB()})   -- настройки — игрока, данные — примера
  local function none() end
  return {
    plan={order=order,legs=legs,seconds=2180,chance=1-miss,unknownTime={},unknownChance={}},
    group={key=card.key,counts=counts},
    ns={
      GetDB=function() return db end,
      GetPlayer=function() return {name=names[1],realm=L.demo_realm,key="demo1"} end,
      CountThisWeek=function() return #kills end,
      GetAllRemaining=function() return all end,
      GetRemaining=function() return all[1].r end,
      GetAchievementRows=function() return rewards end,
      GetAttemptsList=function() return attempts end,
      GetDrops=function() return drops end,
      ItemAttempts=function(m) local v=tries[m] or {} return v[1],v[2],m.id end,
      RunAverage=function(_,d) return 300+(d and #d or 0)*25,3 end,
      HiddenKinds=function() return {} end,
      Wanted=function() return true end, MovesText=none,
      HiddenText=none, RemainingNote=none,
      GroupGoals=function() return goals end,
      Activities=function() return 3,{1},{} end,
      GroupRead=function() return {} end,
      GroupResults=function() return groups end,
    },
    guild={
      Info=function() return "demo",names[1],mine end,
      People=function() return peers,online,classes end,
      Sync=none, Changed=none,
    },
    history={
      Last=none,
      Summary=function()
        return {chars=chars,current=week,recent=month,runs=60,secs=31200,avg=31200/math.max(1,dated),unknown=unknown,since=now-120*86400,best=1,
          day=ns.History.Date(last)}
      end,
    },
  }
end

P.TourExample=Example   -- замер в «Оптимизации» рисует ту же «Группу» (UI.Load.lua)

-- Перерисовка с примером вместо данных игрока. Ошибка тоже возвращает всё на место.
local active
local function withExample(fn,...)
  local d=S.demo
  if not d or active then return fn(...) end
  local saved={}
  local function swap(target,new)
    if not target then return end
    local old={}
    for k,v in pairs(new) do old[k],target[k]=target[k],v end
    saved[#saved+1]={target,new,old}
  end
  active=true
  swap(ns,d.ns)
  swap(ns.Guild,d.guild)
  swap(ns.History,d.history)
  local check,plan=UI.PlanCheck,S.planView
  UI.PlanCheck,S.planView=function() end,d.planView
  local ok,err=pcall(fn,...)
  UI.PlanCheck,S.planView=check,plan
  for _,v in ipairs(saved) do
    for k in pairs(v[2]) do v[1][k]=v[3][k] end
  end
  active=false
  if not ok then
    UI.TourStop()
    error(err,0)
  end
end
for _,name in ipairs({"Refresh","RefreshHeader"}) do
  local fn=UI[name]
  UI[name]=function(...) return withExample(fn,...) end
end

---------------------------------------------------------------------------
-- Участки: { текст, где окошко, левый край, правый, верх, низ } или { текст, где, {x, y, w, h} } внутри панели
---------------------------------------------------------------------------
local function head(label)
  for _,c in ipairs(P.headCells) do
    if c:IsShown() and c.labelKey==label then return c end
  end
end
local function column(key,side,first,last)
  local a,b=head(first),head(last or first)
  return a and b and {key,side,a,b,a,S.listBox} or false
end
local function find(test)
  local row
  S.listBox:ForEachFrame(function(b) if b.elem and test(b.elem) then row=row or b end end)
  return row
end
local function again(key)
  local row=find(function(e) return e.repeats end)
  return row and {key,"above",row,row,row,row} or false
end
-- A row with an orange "!": the drop has a condition.
local function marked(key)
  local row=find(function(e) return e.ruleTip and not e.fold end)
  return row and {key,"below",row,row,row,row} or false
end
-- The row of the grid with N H M: from the first character to the last.
local function letters(key,side)
  local row,first,last=find(function(e) return e.killed and next(e.killed) end)
  for _,c in ipairs(P.headCells) do
    if c:IsShown() and c.charIndex then first,last=first or c,c end
  end
  return row and first and {key,side,first,last,row,row} or false
end
local function box(key,side,a,b) return {key,side,a,b or a,a,b or a} end
-- The pages of "Group" and "History" grow with the window (UI.Group.lua, D.fit): the frame around a part grows with them.
local function rect(key,side,x,y,w,h) return {key,side,{x,y,w,h}} end
local function cards(key) return rect(key,"right",3,32,276+P.Draw.A,422) end
local function page(key,side,x,y,w,h,atRight)   -- atRight: a button that keeps to the right edge
  local D=P.Draw
  return rect(key,side,x+D.A+(atRight and D.B or 0),y,w+(not atRight and w>500 and D.B or 0),h)
end
local function middle(key,side,x,...) return rect(key,side,x+math.floor((P.Draw.A+P.Draw.B)/2),...) end

local STEPS={
  left=function() return {
    box("tour_side","right",S.charBox),
    box("tour_left","in",S.listBox),
    column("tour_diff","right","col_diff"),
    column("tour_level","right","col_level"),
    marked("tour_rule"),
    column("tour_chance","left","col_attempts","col_chance"),
    again("tour_repeat"),
    box("tour_hide","below",S.hideLabel,S.hideButtons[1]),
    box("tour_look","below",S.search),
    box("tour_week","below",S.header2),
    box("tour_save","above",S.syncButton),
  } end,
  all=function() return {
    box("tour_grid","in",S.listBox),
    column("tour_diff","right","col_diff"),
    letters("tour_parts","below"),
    again("tour_repeat"),
    column("tour_total","left","col_total"),
    box("tour_hide","below",S.hideLabel,S.hideButtons[1]),
    box("tour_look","below",S.search),
    box("tour_side","right",S.charBox),
  } end,
  ach=function() return {
    box("tour_ach","in",S.listBox),
    column("tour_cond","left","col_cond"),
    column("tour_track","left","col_track"),
  } end,
  attempts=function() return {
    box("tour_tries","in",S.listBox),
    column("tour_diff","left","col_diff"),
    column("tour_n","left","col_attempts"),
    column("tour_chance","left","col_chance"),
    column("tour_who","left","col_can"),
    column("tour_min","left","col_min"),
    box("tour_filter","below",P.filterButtons[1],S.hideZeroCheck.Text),
    box("tour_look","below",S.search),
  } end,
  log=function() return {
    box("tour_log","in",S.listBox),
    box("tour_mark","below",S.editBox,S.addButton),
    box("tour_scan","below",S.scanButton),
  } end,
  drops=function() return {
    box("tour_drops","in",S.listBox),
    column("tour_luck","left","col_attempts","col_drop_total"),
    rect("tour_hist","below",4,2,214,28),
  } end,
  history=function() return {
    middle("tour_sums","below",7,42,821,80),
    middle("tour_records","right",7,158,312,290),
    middle("tour_chars","left",336,158,484,290),
  } end,
  plan=function() return {
    box("tour_time","below",S.planChips[1],S.planChips[5]),
    box("tour_everyone","below",S.planChips[6],S.planChips[7]),
    S.planGo:IsShown() and box("tour_clock","under",S.planGo) or false,   -- «Без лимита»: считать нечего
    box("tour_band","below",S.planBand),
    box("tour_plan","in",S.listBox),
    column("tour_road","left","col_min"),
  } end,
  group=function() return {
    cards("tour_goals"),
    page("tour_search","below",584,48,113,36,true),
    page("tour_groups","in",292,100,540,320),
    page("tour_create","under",697,48,133,36,true),
    rect("tour_modes","below",4,2,214,28),
    S.groupPick and S.groupPick:IsShown() and box("tour_pick","under",S.groupPick) or false,
  } end,
  guild=function() return {
    cards("tour_wanted"),
    page("tour_find","left",662,48,168,36,true),
    page("tour_why","below",294,125,540,34),
    page("tour_goal","below",294,98,160,28),
    page("tour_people","in",292,160,540,248),
    box("tour_old","corner",S.gear),
    box("tour_me","above",S.footerHint),
  } end,
  help=function() return {
    cards("tour_helplist"),
    page("tour_helppeople","in",292,116,540,292),
    page("tour_helpask","left",715,48,115,36,true),
    page("tour_helpready","above",294,413,200,34),
  } end,
}

---------------------------------------------------------------------------
-- Затемнение, обводка и окошко
---------------------------------------------------------------------------
local PAD=5
local tour
local function build()
  if tour then return tour end
  local cover=CreateFrame("Frame",nil,S.frame)
  cover:SetAllPoints()
  cover:SetFrameStrata("DIALOG")
  cover:SetFrameLevel(20)
  cover:EnableMouse(true)   -- пример только показывает: щелчки до окна не доходят
  cover:EnableMouseWheel(true)
  cover:SetScript("OnMouseWheel",function() end)
  cover:Hide()
  local hole=CreateFrame("Frame",nil,cover)
  local function dark()
    local t=cover:CreateTexture(nil,"BACKGROUND")
    t:SetColorTexture(0,0,0,.72)
    return t
  end
  local top,bottom,left,right=dark(),dark(),dark(),dark()
  top:SetPoint("TOPLEFT")
  top:SetPoint("RIGHT")
  top:SetPoint("BOTTOM",hole,"TOP")
  bottom:SetPoint("BOTTOMLEFT")
  bottom:SetPoint("RIGHT")
  bottom:SetPoint("TOP",hole,"BOTTOM")
  left:SetPoint("LEFT")
  left:SetPoint("TOP",hole,"TOP")
  left:SetPoint("BOTTOMRIGHT",hole,"BOTTOMLEFT")
  right:SetPoint("RIGHT")
  right:SetPoint("TOP",hole,"TOP")
  right:SetPoint("BOTTOMLEFT",hole,"BOTTOMRIGHT")
  local gold=Skin.COLOR.gold
  local function edge(out,size,alpha)   -- четыре полоски вокруг участка
    for _,v in ipairs({{"TOPLEFT","TOPRIGHT",-out,out,out,out-size},{"BOTTOMLEFT","BOTTOMRIGHT",-out,size-out,out,-out},
        {"TOPLEFT","BOTTOMLEFT",-out,out,size-out,-out},{"TOPRIGHT","BOTTOMRIGHT",out-size,out,out,-out}}) do
      local t=cover:CreateTexture(nil,"ARTWORK")
      t:SetColorTexture(gold[1],gold[2],gold[3],alpha)
      t:SetPoint("TOPLEFT",hole,v[1],v[3],v[4])
      t:SetPoint("BOTTOMRIGHT",hole,v[2],v[5],v[6])
    end
  end
  edge(5,3,.12)
  edge(2,2,1)

  local f=Skin.Window("MountSheetSyncTour",400,190,"DIALOG",cover)
  f:SetFrameLevel(60)
  f.body=f:CreateFontString(nil,"OVERLAY","MSSFontName")
  f.body:SetPoint("TOPLEFT",20,-46)
  f.body:SetWidth(360)
  f.body:SetJustifyH("LEFT")
  f.body:SetWordWrap(true)
  f.count=f:CreateFontString(nil,"OVERLAY","MSSFontDim")
  f.count:SetPoint("BOTTOMLEFT",20,20)
  f.next=Skin.Button(f,96,26)
  f.next:SetPoint("BOTTOMRIGHT",-16,14)
  f.back=Skin.Secondary(f,96,26)
  f.back:SetPoint("RIGHT",f.next,"LEFT",-8,0)
  f.next:SetScript("OnClick",function() UI.TourStep(1) end)
  f.back:SetScript("OnClick",function() UI.TourStep(-1) end)
  f:SetScript("OnHide",function() UI.TourStop() end)
  S.frame:HookScript("OnHide",function() UI.TourStop() end)
  tour={cover=cover,hole=hole,f=f}
  S.tour=tour
  return tour
end

local PLACE={
  right={"TOPLEFT","TOPRIGHT",16,0}, left={"TOPRIGHT","TOPLEFT",-16,0},
  below={"TOP","BOTTOM",0,-16}, above={"BOTTOMLEFT","TOPLEFT",0,16}, ["in"]={"BOTTOM","BOTTOM",0,16},
  under={"TOPRIGHT","BOTTOMRIGHT",0,-16}, corner={"BOTTOMRIGHT","TOPRIGHT",0,16},
}

function UI.TourStep(by)
  if not S.demo then return end
  local i=tour.i+by
  if i>#tour.steps then return UI.TourStop() end
  if i<1 then return end
  tour.i=i
  local v,hole,f=tour.steps[i],tour.hole,tour.f
  hole:ClearAllPoints()
  if v[4] then
    hole:SetPoint("LEFT",v[3],"LEFT",-PAD,0)
    hole:SetPoint("RIGHT",v[4],"RIGHT",PAD,0)
    hole:SetPoint("TOP",v[5],"TOP",0,PAD)
    hole:SetPoint("BOTTOM",v[6],"BOTTOM",0,-PAD)
  else
    hole:SetPoint("TOPLEFT",S.groupParent,"TOPLEFT",v[3][1],-v[3][2])
    hole:SetSize(v[3][3],v[3][4])
  end
  local title,body=L[v[1]]:match("^([^\n]+)\n(.*)$")
  if v[1]=="tour_save" then title=L.button_sync end   -- with a sheet the button is called otherwise
  f.titleText:SetText(title)
  f.body:SetText((body:gsub("\n","\n\n")))
  f.count:SetText(string.format(L.tour_step,i,#tour.steps))
  f:SetHeight(math.max(130,(f.body:GetStringHeight() or 60)+110))
  f.back:SetText(L.tour_back)
  f.back:SetShown(i>1)
  f.next:SetText(i==#tour.steps and L.tour_done or L.tour_next)
  local p=PLACE[v[2]]
  f:ClearAllPoints()
  f:SetPoint(p[1],hole,p[2],p[3],p[4])
end

-- The very first opening after the installation: what this is and where to begin. Once.
local hello
-- The words of the first window: what this is, where to begin, what is done by itself. The second value - the row to go to.
local function HelloWords()
  local rows, low, from = ns.FirstTarget(), ns.TooLow()
  local first = rows and rows[1]
  local step
  if low then
    step, first = string.format(L.hello_low,tostring(ns.GetPlayer().name or "?"),low,from), nil
  elseif first then
    local mounts = {}
    for i,item in ipairs(rows) do
      local sizes = ns.RaidSize(item) and " ("..ns.DiffOf(item)..")" or ""   -- each size its own mount
      mounts[i] = "|cffc9a0ff"..P.Safe(ns.Shown(item,"mount")).."|r"..sizes
    end
    step = string.format(ns.IsSure(first) and L.hello_sure or L.hello_first,P.Safe(ns.Shown(first,"place")),P.Safe(ns.Shown(first,"boss")),table.concat(mounts,", "))
  else
    step = L.hello_plan
  end
  return L.hello_intro.."\n\n"..step.."\n\n"..(first and L.hello_next.." " or "")..L.hello_end, first, low ~= nil
end

function UI.Welcome()
  local db=ns.GetDB()
  if not db.newcomer or S.demo then return end
  if not hello then
    hello=Skin.Window("MountSheetSyncWelcome",500,250,"DIALOG",S.frame)
    hello:SetFrameLevel(60)
    hello:SetPoint("CENTER",S.frame,"CENTER",0,0)
    hello.body=hello:CreateFontString(nil,"OVERLAY","MSSFontName")
    hello.body:SetPoint("TOPLEFT",20,-46)
    hello.body:SetWidth(460)
    hello.body:SetJustifyH("LEFT")
    hello.body:SetWordWrap(true)
    hello.ok=Skin.Secondary(hello,110,26)
    hello.ok:SetPoint("BOTTOMRIGHT",-16,14)
    hello.ok:SetScript("OnClick",function() hello:Hide() end)
    hello.show=Skin.Button(hello,166,26)
    hello.show:SetPoint("RIGHT",hello.ok,"LEFT",-8,0)
    hello.show:SetScript("OnClick",function() hello:Hide() UI.Tour() end)
    hello.go=Skin.Button(hello,166,26)
    hello.go:SetPoint("RIGHT",hello.show,"LEFT",-8,0)
    hello.go:SetScript("OnClick",function()
      local first=hello.first
      hello:Hide()
      if first then
        S.frame:Hide()   -- the way is on the map and in the world, behind the window
        P.ShowRoute(P.PlanPlace({},first))
      else
        for tab,key in pairs(P.TAB_KEYS) do if key=="plan" then UI.SelectTab(tab) end end
      end
    end)
    hello:SetScript("OnHide",function() ns.GetDB().newcomer=nil end)
    S.frame:HookScript("OnHide",function() hello:Hide() end)
    S.welcome=hello
  end
  local text,first,low=HelloWords()
  hello.first=first or false
  hello.titleText:SetText(L.hello_title)
  hello.body:SetText(text)
  hello.go:SetText(first and L.hello_go or L.hello_go_plan)
  hello.go:SetShown(not low)
  Skin.Quiet(hello.show,not low)   -- one red button: the way, and for a low character the guide
  hello:SetHeight(math.max(150,(hello.body:GetStringHeight() or 120)+110))
  hello.show:SetText(L.hello_show)
  hello.ok:SetText(L.tour_done)
  hello:Show()
end

function UI.Tour()
  if S.demo or S.measuring or not S.frame or not S.frame:IsShown() then return end
  if hello then hello:Hide() end
  local key=P.TAB_KEYS[S.frame.selectedTab] or "left"
  if key=="left" and S.gridShown then key="all"
  elseif key=="group" and S.groupGuild then key=S.groupGuild=="help" and "help" or "guild"
  elseif key=="drops" and S.showHistory then key="history" end
  local d=Example()
  d.planView=P.PlanView(d.plan,{},function() return 0 end,function() end)
  build()
  S.demo,S.tourChar=d,S.selectedChar
  if key=="left" then S.selectedChar=nil end   -- "All characters" with a single one listed is his own list; the example has more: it would be the grid
  S.shownList,S.shownChars=nil,nil
  UI.Refresh()
  local steps={}
  for _,v in ipairs(STEPS[key]()) do
    if v then steps[#steps+1]=v end   -- столбца может не быть в этом виде
  end
  tour.steps,tour.i=steps,0
  tour.cover:Show()
  tour.f:Show()
  UI.TourStep(1)
end

function UI.TourStop()
  if not S.demo then return end
  S.demo,S.selectedChar,S.tourChar=nil,S.tourChar,nil
  tour.cover:Hide()
  tour.f:Hide()
  S.shownList,S.shownChars=nil,nil
  UI.Refresh()
end
