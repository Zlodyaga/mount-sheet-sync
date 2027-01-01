--[[
Mount Sheet Sync — проверка в игре: /mss test (3.2.0)
=====================================================
/mss check смотрит, есть ли в игре всё нужное; /mss test ещё и нажимает: открывает форму группы и поиск по названию,
проходит все вкладки и всю инструкцию «?», меряет окошки и обрезанные тексты настоящими шрифтами игры.
С 3.3.0 ещё: подсказки всего, на что можно навести, и меню строк на каждой вкладке, «Закрепить» и «Не сегодня» в «Плане»
(на копии отметок), страницы настроек и прочие окна, картинки, карты, время расчёта списков.
Группу не создаёт, заявок, писем и отметок не отправляет; поиск групп — один, такой же, как по кнопке.
Поиск групп идёт первым и сразу: игра разрешает его только в ответ на действие игрока (Enter в чате).
Итог — окно отчёта: сначала эта проверка, под ней /mss check. Строки — по-английски, метки как в Check.lua.
]]
local addon,ns=...
local UI=ns.UI
local S,P=UI.state,UI.private
local L=P.L

local FUNCTIONS={"PVEFrame_ShowFrame","LFGListCategorySelection_SelectCategory","LFGListCategorySelection_StartFindGroup",
  "LFGListEntryCreation_Show","LFGListEntryCreation_Select","LFGListFrame_SetActivePanel","IsActivityLockedForCustomText"}
-- вид окна: вкладка, что ещё выбрать на ней
local VIEWS={{"left"},{"all","left"},{"ach"},{"attempts"},{"log"},{"drops"},{"history","drops"},{"plan"},{"group"},{"guild","group"},{"help","group"}}
local MEDIA={"ArrowDown","ArrowRight","CheckMark","Close","Dot","Gear","Icon","Pill","Pin","RadioMark","Round3","Round6"}
local EVENTS={"ADDON_ACTION_BLOCKED","ADDON_ACTION_FORBIDDEN","LFG_LIST_SEARCH_RESULTS_RECEIVED","LFG_LIST_SEARCH_FAILED","PLAYER_LOGOUT"}
local run,watch

local function public(v)
  if issecretvalue and issecretvalue(v) then return nil end
  return v
end
local function add(mark,name,text,...)
  if mark=="!!" then run.bad=run.bad+1 end
  run.out[#run.out+1]=string.format("[%s] %s: "..text,mark,name,...)
end
local function step(name,fn)
  local err=ns.lastError
  local ok,why=pcall(fn)
  if not ok then add("!!",name,"error %s",tostring(why)) end
  if ns.lastError~=err and ns.lastError then add("!!",name,"error inside: %s",tostring(ns.lastError.text)) end
end

local function onEvent(_,e,who,what)
  if not run then return end
  if e=="PLAYER_LOGOUT" then   -- /reload посреди проверки: сохраняются отметки игрока, а не копия
    if run.marks then ns.GetDB().plan=run.marks.was end
    ns.GetDB().tab=run.tab
  elseif e:find("^ADDON_") then
    if public(who)==addon then run.blocked[#run.blocked+1]=tostring(public(what)) end
  elseif run.asked and not run.answer then
    run.answer=e=="LFG_LIST_SEARCH_FAILED" and "failed: "..tostring(public(who)) or "ok"
  end
end

---------------------------------------------------------------------------
-- Поиск групп
---------------------------------------------------------------------------
local function goals(guild)
  local me
  for _,c in ipairs(ns.GetAllRemaining() or {}) do if c.current then me=c end end
  if not me then add("--","character","this one is not in the list, the group finder has nothing to try") end
  return ns.GroupGoals(me,guild)
end
local function finder()
  local missing={}
  for _,name in ipairs(FUNCTIONS) do if type(_G[name])~="function" then missing[#missing+1]=name end end
  for _,key in ipairs({"CategorySelection","EntryCreation","SearchPanel"}) do
    if not (LFGListFrame and LFGListFrame[key]) then missing[#missing+1]="LFGListFrame."..key end
  end
  add(#missing==0 and "OK" or "!!","finder","%s",#missing==0 and "all functions present" or "missing "..table.concat(missing,", "))

  local list,without,rare,any=goals(false),{},nil,nil
  for _,t in ipairs(list) do
    if ns.Activities(t) then any=any or t else without[#without+1]=tostring(t.m.boss) end
    if t.section==4 then rare=rare or t end
  end
  add(#list>0 and "OK" or "--","goals","%d, without a finder section: %s",#list,#without>0 and table.concat(without,", ") or "none")

  if #missing>0 then return end
  if IsInGroup and IsInGroup() or C_LFGList.HasActiveEntryInfo and public(C_LFGList.HasActiveEntryInfo()) then
    return add("--","form","skipped: in a group or a group is listed already")
  end
  local was={CreateListing=UI.GroupProbe.refused("CreateListing"),Search=UI.GroupProbe.refused("SearchClick")}
  local function form(name,t)
    if not t then return add("--",name,"nothing to try it on") end
    if was.CreateListing then return add("!!",name,"the game refused it earlier in this build") end
    local n=#run.blocked
    S.finderError=nil
    if UI.GroupProbe.create(t)=="steps" then
      S.groupSteps:Hide()
      return add(#run.blocked==n and "OK" or "!!",name,"%s: the game writes the title itself, our steps are shown instead",tostring(t.m.boss))
    end
    local f=LFGListFrame.EntryCreation
    local _,ids=ns.Activities(t)
    local want=ids and ids[#ids]
    local open=f:IsVisible() and public(f.selectedActivity)==want
    local button=f.ListGroupButton
    add(open and #run.blocked==n and "OK" or "!!",name,"%s: activity %s, open %s; own title %s; the game's button waits for: %s",tostring(t.m.boss),
      tostring(public(f.selectedActivity)),tostring(open),S.groupTitle and S.groupTitle:IsShown() and "allowed" or "not allowed",
      tostring(button and public(button.errorText) or "nothing"))
    if S.finderError then add("!!",name,"error in the game's window: %s",tostring(public(S.finderError))) end
  end
  form("form",any~=rare and any or nil)
  form("form for a rare",rare)
  if not rare then add("--","search by title","no rare to try it on")
  elseif was.Search then add("!!","search by title","the game refused it earlier in this build")
  else
    run.asked=true
    S.finderError=nil
    UI.GroupProbe.byName(rare)
    add(LFGListFrame.SearchPanel:IsVisible() and "OK" or "!!","search by title","panel open %s, category %s",
      tostring(LFGListFrame.SearchPanel:IsVisible()),tostring(public(LFGListFrame.SearchPanel.categoryID)))
    if S.finderError then add("!!","search by title","error in the game's window: %s",tostring(public(S.finderError))) end
  end
end
local function finderEnd()
  if run.asked then
    local ok,n=pcall(C_LFGList.GetFilteredSearchResults)
    add(run.answer=="ok" and "OK" or "!!","search answer","%s, %s groups",run.answer or "none in 5 seconds",ok and tostring(public(n)) or "?")
  end
  add(#run.blocked==0 and "OK" or "!!","refused by the game","%s",#run.blocked==0 and "nothing" or table.concat(run.blocked,", "))
  if not run.finderWas and PVEFrame and PVEFrame:IsShown() then HideUIPanel(PVEFrame) end
end

---------------------------------------------------------------------------
-- Вкладки и инструкция
---------------------------------------------------------------------------
local function texts(frame,found)
  for _,r in ipairs({frame:GetRegions()}) do
    if r:GetObjectType()=="FontString" and r:IsVisible() then
      found.n=found.n+1
      local str=public(r:GetText())
      if str and str~="" and public(r:IsTruncated()) then
        found.cut=found.cut+1
        if #found<4 then found[#found+1]=str end
      end
    end
  end
  for _,c in ipairs({frame:GetChildren()}) do if c:IsVisible() then texts(c,found) end end
  return found
end
local function count(frame)
  local found=texts(frame,{n=0,cut=0})
  return found,string.format("%d texts, %d cut%s",found.n,found.cut,#found>0 and ": "..table.concat(found," | ") or "")
end
local function onScreen(f)
  local scale=f:GetEffectiveScale()/UIParent:GetEffectiveScale()
  local left,right,top,bottom=f:GetLeft(),f:GetRight(),f:GetTop(),f:GetBottom()
  if not (left and top) then return nil end
  return left*scale>=-1 and right*scale<=UIParent:GetWidth()+1 and bottom*scale>=-1 and top*scale<=UIParent:GetHeight()+1
end
-- Навести на всё, у чего есть подсказка, и убрать курсор.
local function hover(frame,found)
  for _,c in ipairs({frame:GetChildren()}) do
    if c:IsVisible() then
      local enter,leave=c:GetScript("OnEnter"),c:GetScript("OnLeave")
      if enter then
        GameTooltip:Hide()
        local ok,why=pcall(enter,c)
        if not ok then found.wrong=found.wrong or tostring(why)
        elseif GameTooltip:IsShown() then
          found.n=found.n+1
          local h=public(GameTooltip:GetHeight())
          if h and h*GameTooltip:GetEffectiveScale()>UIParent:GetHeight()*UIParent:GetEffectiveScale() then
            found.wrong=found.wrong or string.format("one is higher than the screen (%.0f)",h)
          end
        end
        if leave then
          ok,why=pcall(leave,c)
          if not ok then found.wrong=found.wrong or tostring(why) end
        end
        GameTooltip:Hide()
      end
      hover(c,found)
    end
  end
  return found
end
local function tips(name,frame)
  local found=hover(frame,{n=0})
  add(found.wrong and "!!" or "OK","tooltips "..name,"%d%s",found.n,found.wrong and "; "..found.wrong or "")
end
-- Меню правого щелчка: открыть у первых строк, где оно есть, и закрыть; пункты не нажимаются.
local function menu(name)
  local manager=Menu and Menu.GetManager and Menu.GetManager()
  if not manager or not manager.GetOpenMenu then return end
  local rows,tried={},{}
  for _,box in ipairs({S.listBox,name=="left" and S.charBox or nil}) do
    if box:IsVisible() then box:ForEachFrame(function(row) rows[#rows+1]=row end) end
  end
  local n,wrong=0,nil
  for _,row in ipairs(rows) do
    local e=row.elem or {}
    local kind=e.stop and "stop" or e.gridItem and "grid" or e.forget and "record" or e.attempt and "attempt" or e.listKey and "character"
      or e.entry and not e.entry.done and "row"
    local edit=_G.MountSheetSyncAttemptsFrame
    local typing=edit and edit:IsShown()   -- игрок правит число: ни строк попыток, ни закрывать его окошко
    if kind and not tried[kind] and not (typing and kind=="attempt") then
      local ok,why=pcall(row:GetScript("OnClick"),row,"RightButton")
      if not ok then wrong=wrong or tostring(why) end
      if manager:GetOpenMenu() then n,tried[kind]=n+1,true manager:CloseMenus() end
      edit=_G.MountSheetSyncAttemptsFrame   -- без замеров заходов вместо меню — сразу окошко числа
      if not typing and edit and edit:IsShown() then n,tried[kind]=n+1,true edit:Hide() end
      if not ok then tried[kind]=true end
    end
  end
  if n>0 or wrong then add(wrong and "!!" or "OK","menus "..name,"%d opened%s",n,wrong and "; "..wrong or "") end
end
local function show(v)
  local tab
  for i,key in ipairs(P.TAB_KEYS) do if key==(v[2] or v[1]) then tab=i end end
  S.selectedChar=v[1]=="all" and P.ALL_CHARS or nil
  S.showHistory=v[1]=="history"
  UI.GroupProbe.show(v[1]=="guild",true,v[1]=="help")
  UI.SelectTab(tab)
end
local function guide(name)
  UI.Tour()
  if not S.demo then return add("!!","guide "..name,"did not open") end
  local tour,wrong=S.tour,{}
  local n=#tour.steps
  for i=1,n do
    local f=tour.f
    local fits=onScreen(f)
    if fits==nil then wrong[#wrong+1]=i.." not placed" elseif not fits then wrong[#wrong+1]=i.." off the screen" end
    if (f.body:GetBottom() or 0)<(f.next:GetTop() or 0) then wrong[#wrong+1]=i.." text over the buttons" end
    if i<n then UI.TourStep(1) end
  end
  UI.TourStop()
  add(#wrong==0 and "OK" or "!!","guide "..name,"%d steps%s",n,#wrong>0 and ", step "..table.concat(wrong,", step ") or "")
end
-- Поиск по названию: название из первой строки списка её и находит; потом список прежний.
local function look(name)
  local box,word=S.search,nil
  if not box:IsVisible() then return end
  local function rows()
    local n,first=0,nil
    S.listBox:ForEachFrame(function(row)
      local str=row.elem and row.elem.values and not row.elem.fold and row.elem.values.mount
      if str then n,first=n+1,first or str:gsub("|c%x%x%x%x%x%x%x%x",""):gsub("|r","") end
    end)
    return n,first
  end
  local before
  before,word=rows()
  if not word then return add("--","search "..name,"no rows to look for") end
  local t=debugprofilestop and debugprofilestop()
  box:SetText(word)
  box.tell()
  local spent=t and debugprofilestop()-t or 0
  local n,found=rows()
  box.empty()
  add(found==word and rows()==before and "OK" or "!!","search "..name,"%s: %d rows, %.1f ms; %d before, %d after",word,n,spent,before,(rows()))
end
local function view(v)
  local t=debugprofilestop and debugprofilestop()
  if v[1]=="plan" then UI.Refresh() else show(v) end   -- the plan is open already and ready, opening it again would start it anew
  local spent=t and debugprofilestop()-t or 0
  local found,text=count(S.frame)
  add(found.n>0 and "OK" or "!!","view "..v[1],"%.0f ms, %s",spent,text)
  tips(v[1],S.frame)
  menu(v[1])
  look(v[1])
end

---------------------------------------------------------------------------
-- Остальные окна, картинки, карты и время
---------------------------------------------------------------------------
-- open() открывает окно или говорит, почему нечего; закрываем то, что открыли сами.
local function window(name,global,open)
  local was=_G[global] and _G[global]:IsShown()
  if was and name=="attempts" then return add("--","window "..name,"open already") end   -- в нём число, которое игрок ещё не сохранил
  local why=open()
  local f=_G[global]
  if not (f and f:IsShown()) then return add(why and "--" or "!!","window "..name,"%s",why or "did not open") end
  local ok,err=pcall(function()
    local found,text=count(f)
    local fits=onScreen(f)
    add(found.n>0 and fits and "OK" or "!!","window "..name,"%s%s",text,fits and "" or ", off the screen")
    tips(name,f)
  end)
  if not was then f:Hide() end   -- и после ошибки: своё окно не оставляем
  if not ok then error(err,0) end
end
local WINDOWS={
  {"characters","MountSheetSyncRoster",function() UI.ShowRoster(0) end},
  {"attempts","MountSheetSyncAttemptsFrame",function()
    local m=ns.GetAttemptsList()[1]
    if not m then return "no mount left to edit" end
    UI.EditAttempts(m)
  end},
  {"last week","MountSheetSyncWeekly",function()
    local h=ns.GetDB().history
    local shown=h and h.shown
    UI.Weekly()
    if h then h.shown=shown end   -- сами итоги игрок ещё не видел
    return "no week behind yet"
  end},
  {"door","MountSheetSyncDoorFrame",function()
    if _G.MountSheetSyncDoorFrame and _G.MountSheetSyncDoorFrame:IsShown() then return "a real one is on the screen" end
    ns.DoorDemo()
  end},
  {"drop","MountSheetSyncAlertFrame",function()
    if _G.MountSheetSyncAlertFrame and _G.MountSheetSyncAlertFrame:IsShown() then return "a real one is on the screen" end
    local long=""
    for _,m in ipairs(ns.GetAttemptsList()) do if #m.name>#long then long=m.name end end
    ns.ShowDrop({name=long~="" and long or L.alert_test_name,n=1234,p=.0125,left=123,test=true,quiet=true})
  end},
}
local function settingsBack(st)
  st.f.ShowPage(st.page or 1)
  if not st.open then st.f:Hide() end
end
local function settings()   -- страница за вызов; true — ещё не все
  local st=run.settings
  if not st then
    local name="MountSheetSyncSettingsFrame"
    st={n=0,page=S.settingsPage,open=_G[name] and _G[name]:IsShown()}
    if not st.open then UI.ToggleSettings() end
    st.f=_G[name]
    if not (st.f and st.f:IsShown()) then return add("!!","settings","did not open") end
    run.settings=st
  end
  st.n=st.n+1
  st.f.ShowPage(st.n)
  local found,text=count(st.f)
  add(found.n>0 and onScreen(st.f) and "OK" or "!!","settings "..st.n,"%s",text)
  tips("settings "..st.n,st.f)
  if st.n<#st.f.pages then return true end
  run.settings=nil
  settingsBack(st)
end
local probe
local function data()
  probe=probe or S.frame:CreateTexture()
  probe:Hide()
  local lost={}
  for _,name in ipairs(MEDIA) do
    if probe:SetTexture("Interface\\AddOns\\"..addon.."\\Media\\"..name..".tga")==false then lost[#lost+1]=name end
  end
  add(#lost==0 and "OK" or "!!","pictures",#lost==0 and "all "..#MEDIA or "%s missing: close the game and start it again",table.concat(lost,", "))
  if C_Map and C_Map.GetMapInfo then
    local maps={}   -- [map] = anything there is in the game already; what comes with a later patch brings its map along
    local function one(id,here) if id then maps[id]=maps[id] or here or false end end
    for inst,p in pairs(ns.ENTRANCES) do one(p.map,not EJ_GetInstanceInfo or EJ_GetInstanceInfo(inst)~=nil) end
    for id,p in pairs(ns.RARE_SPOTS) do one(p.map,C_MountJournal.GetMountInfoByID(id)~=nil) end
    for id in pairs(ns.RARE_ROUTES) do one(id,true) end
    local n,bad,later=0,{},{}
    for id,here in pairs(maps) do
      n=n+1
      if not C_Map.GetMapInfo(id) then
        local list=here and bad or later
        list[#list+1]=tostring(id)
      end
    end
    add(#bad==0 and "OK" or "!!","maps","%d, unknown to the game: %s%s",n,#bad>0 and table.concat(bad,", ") or "none",
      #later>0 and "; of a later patch: "..table.concat(later,", ") or "")
  end
  local n,unknown=0,{}
  for _,m in ipairs(ns.CATALOG.mounts) do
    if m.id then
      n=n+1
      local name=C_MountJournal.GetMountInfoByID(m.id)
      if not (issecretvalue and issecretvalue(name)) and not name then unknown[#unknown+1]=(m.soon and "" or "!")..m.id end
    end
  end
  local text=table.concat(unknown,", ")
  add(text:find("!") and "!!" or "OK","catalog","%d mounts, not in the game: %s",n,text~="" and text or "none")
  -- Галочки «Какие маунты собираю»: вид — по типу из журнала маунтов; с незнакомым типом маунт виден всегда.
  local moves,odd,met={fly=0,ground=0,water=0},{},{}
  for _,list in ipairs({ns.CATALOG.items,ns.CATALOG.rewards}) do
    for _,m in ipairs(list) do
      local kind=m.id and not met[m.id] and public((select(5,C_MountJournal.GetMountInfoExtraByID(m.id))))
      for move in pairs(kind and ns.MountMoves(m.id) or {}) do moves[move]=moves[move]+1 end
      if kind and not ns.MountMoves(m.id) then odd[#odd+1]=m.id.." (type "..tostring(kind)..")" end
      met[m.id or 0]=true
    end
  end
  add(#odd==0 and moves.fly>0 and "OK" or "!!","mount kinds","flying %d, ground %d, aquatic %d; unknown to the addon: %s",moves.fly,moves.ground,moves.water,
    #odd>0 and table.concat(odd,", ") or "none")
end
-- Всё посчитать заново: столько стоит убийство, когда окно открыто; пока оно закрыто, списки считает фон, по персонажу за кадр.
local function speed()
  local now=debugprofilestop
  if not now then return end
  local worst,n,build=0,0,ns.BuildRemaining
  ns.BuildRemaining=function(...)
    local from=now()
    local r=build(...)
    worst,n=math.max(worst,now()-from),n+1
    return r
  end
  ns.rev=ns.rev+1
  local out={}
  local ok,why=pcall(function()
    for _,v in ipairs({{"lists","GetAllRemaining"},{"grid","GetSummary"},{"attempts","GetAttemptsList"},{"drops","GetDrops"}}) do
      local from=now()
      ns[v[2]]()
      out[#out+1]=string.format("%s %.1f ms",v[1],now()-from)
    end
  end)
  ns.BuildRemaining=build
  if not ok then error(why,0) end
  add("OK","speed","%s; %d characters, the longest %.1f ms; %d kill records",table.concat(out,", "),n,worst,#ns.GetDB().kills)
end

---------------------------------------------------------------------------
-- По шагам: игра успевает перерисовать окно и ответить на поиск
---------------------------------------------------------------------------
local function finish()
  local r=run
  step("finder end",finderEnd)
  if r.marks then ns.GetDB().plan=r.marks.was end
  if r.settings then settingsBack(r.settings) end
  watch:UnregisterAllEvents()
  ns.Count=r.count
  if S.demo then UI.TourStop() end
  S.selectedChar,S.showHistory=r.char,r.history
  UI.GroupProbe.show(r.guild,r.every,r.help)
  ns.GetDB().tab=r.tab
  for i,key in ipairs(P.TAB_KEYS) do if key==r.tab or i==1 and not r.tab then r.id=i end end
  local wasOpen=r.open
  pcall(function()
    local count=ns.Count
    ns.Count=function() end
    UI.SelectTab(r.id or 1)
    ns.Count=count
    ns.GetDB().tab=r.tab
  end)
  ns.Count=r.count
  if wasOpen and S.frame:IsShown() then
    S.search:SetText(r.look)
    S.search.tell()
  end
  if not wasOpen then S.frame:Hide() end
  table.insert(r.out,1,"Mount Sheet Sync "..tostring(ns.BUILD).." live test (/mss test)")
  table.insert(r.out,2,string.format("Problems: %d; screen %dx%d, scale %.2f",r.bad,UIParent:GetWidth(),UIParent:GetHeight(),S.frame:GetEffectiveScale()))
  run,S.testing=nil,nil
  ns.ShowCheck(table.concat(r.out,"\n").."\n\n"..ns.SelfCheck(r.load))
end
-- The plan is made in slices after the tab opens: wait for it, then measure the tab with its rows. true - not yet.
local function planReady()
  if not run.planAt then run.planAt=GetTime() show({"plan"}) end
  if S.planView then
    local stops,text=0,nil
    for _,e in ipairs(S.planView.list or {}) do
      if e.plan then stops=stops+1 elseif not text then text=e.text end
    end
    add("OK","plan","%d stops in %.1f s; %s",stops,GetTime()-run.planAt,tostring(text and text:gsub("|c%x%x%x%x%x%x%x%x",""):gsub("|r","") or "no summary"))
  elseif GetTime()-run.planAt>10 then
    add("!!","plan","not ready in 10 seconds")
  else
    return true
  end
end
local function copy(t)
  local out={}
  for k,v in pairs(t or {}) do out[k]=type(v)=="table" and copy(v) or v end
  return out
end
-- "Pin" and "Skip today" of the last stop, on a copy of the player's marks: pinned it stays in the new plan, skipped it is gone.
local function planMarks()
  local db,m=ns.GetDB(),run.marks
  local function stop(key)
    for _,e in ipairs(S.planView and S.planView.list or {}) do
      if e.stop and not e.out and (not key or e.stop.key==key) then return e.stop end
    end
  end
  if not m then
    local t=stop()
    if not t then return add("--","plan marks","no stop to try them on") end
    m={key=t.key,at=GetTime(),was=db.plan,view=S.planView}
    run.marks=m
    db.plan=copy(m.was)
    UI.PlanMark("pin",m.key,not t.pin)
    m.want=not t.pin
    return true
  end
  if not S.planView or S.planView==m.view then
    if GetTime()-m.at<=10 then return true end
    add("!!","plan marks","not ready in 10 seconds")
  elseif m.pinned==nil then
    local t=stop(m.key)
    m.pinned=(t and t.pin and true or false)==m.want and (t~=nil or not m.want)
    m.view=S.planView
    UI.PlanMark("skip",m.key,true)
    return true
  else
    local gone=not stop(m.key)
    add(m.pinned and gone and "OK" or "!!","plan marks","pin %s, skip %s",m.pinned and "works" or "is lost",gone and "works" or "is lost")
  end
  db.plan=m.was
  run.marks=nil
  UI.StartPlan()
end
-- The evening's clock: started, paused and gone on with, on a copy as well; the minutes on the button at the minimap follow.
local function planClock()
  local db=ns.GetDB()
  local was,seen=db.plan,{}
  db.plan=copy(was)
  db.plan.finish,db.plan.rest,db.plan.paused=nil,nil,nil
  local ok,why=pcall(function()
    for i,press in ipairs({UI.PlanGo,UI.PlanPause,UI.PlanPause}) do
      press()
      local left,at=ns.PlanClock()
      local box=S.planBadge
      seen[i]=left and string.format("%s%s",box and box:IsShown() and public(box.text:GetText()) or "no number",at and "" or " paused") or "no clock"
    end
  end)
  db.plan=was
  UI.PlanBadge()
  UI.StartPlan(true)
  if not ok then error(why,0) end
  if seen[1]=="no clock" then return add("--","plan clock","no limit is chosen, nothing to count") end
  add(seen[1]==seen[3] and seen[2]==seen[1].." paused" and not seen[1]:find("number") and "OK" or "!!","plan clock","%s",table.concat(seen,", "))
end
-- The tick "Track" on "Achievements": one the player does not follow is put into the game's list and taken out again within the same moment.
local function track()
  local id,ticks=nil,0
  for _,e in ipairs(ns.UI.private.AchievementsView(ns.GetAchievementRows()).list) do
    if e.track then
      ticks=ticks+1
      if not id and not P.IsTracked(e.track) then id=e.track end
    end
  end
  if not id then return add("--","track",ticks==0 and "no achievement left to track" or "all of them are tracked already") end
  local kind=Enum.ContentTrackingType.Achievement
  local err=C_ContentTracking.StartTracking(kind,id)
  local on=P.IsTracked(id)
  C_ContentTracking.StopTracking(kind,id,Enum.ContentTrackingStopType.Manual)
  add(on and not P.IsTracked(id) and "OK" or err~=nil and "--" or "!!","track","%d rows with a tick; achievement %d: %s",ticks,id,
    err~=nil and "the game refused, error "..tostring(err) or on and "tracked and taken off again" or "the game did not take it")
end
local function next_()
  if not run then return end
  if not S.frame:IsShown() then
    add("--","stopped","the window was closed")
    return finish()
  end
  local q=run.queue[run.i+1]
  if not q and (not run.asked or run.answer or GetTime()-run.at>5) then return finish() end
  local again   -- an error is reported once and does not hold the rest
  if q then step(q[1],function() again=q[2]() end) end
  if not again then run.i=run.i+1 end
  C_Timer.After(q and .1 or .5,function() next_() end)
end
local function queue()
  local q={}
  local function todo(name,fn) q[#q+1]={name,fn} end
  for _,v in ipairs(VIEWS) do
    if v[1]=="plan" then todo("plan",planReady) end
    todo("view "..v[1],function() view(v) end)
    if v[1]=="plan" then
      todo("plan marks",planMarks)
      todo("plan clock",planClock)
    end
    if v[1]=="ach" then todo("track",track) end
    todo("guide "..v[1],function() guide(v[1]) end)
  end
  todo("settings",settings)
  for _,w in ipairs(WINDOWS) do todo("window "..w[1],function() window(w[1],w[2],w[3]) end) end
  todo("data",data)
  todo("speed",speed)
  return q
end

function ns.SelfTest()
  if run then return end
  if InCombatLockdown and InCombatLockdown() then return ns.Print(L.gr_combat) end
  local open=S.frame and S.frame:IsShown()
  S.testing=true   -- окно откроется без итогов недели и приветствия, страница гильдии не шлёт запрос
  local count=ns.Count
  ns.Count=function() end   -- проверка — не использование окна и вкладок
  if not open then ns.ToggleWindow() end
  if not (S.frame and S.frame:IsShown()) then S.testing,ns.Count=nil,count return end
  if S.demo then UI.TourStop() end
  local guild,every,help=UI.GroupProbe.state()
  run={out={},bad=0,blocked={},i=0,at=GetTime(),open=open,tab=ns.GetDB().tab,char=S.selectedChar,history=S.showHistory,
    guild=guild,every=every,help=help,count=count,look=S.search:GetText() or "",finderWas=PVEFrame and PVEFrame:IsShown(),load=ns.LoadText(),queue=queue()}
  S.search.empty()   -- вид вкладок проверяем без поиска игрока, в finish он вернётся
  watch=watch or CreateFrame("Frame")
  watch:SetScript("OnEvent",onEvent)
  ns.Listen(watch,unpack(EVENTS))
  ns.Print(L.test_start)
  step("finder",finder)
  next_()
end
