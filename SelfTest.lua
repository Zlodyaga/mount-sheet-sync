--[[
Mount Sheet Sync — проверка в игре: /mss test (3.2.0)
=====================================================
/mss check смотрит, есть ли в игре всё нужное; /mss test ещё и нажимает: открывает форму группы и поиск по названию,
проходит все вкладки и всю инструкцию «?», меряет окошки и обрезанные тексты настоящими шрифтами игры.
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
local EVENTS={"ADDON_ACTION_BLOCKED","ADDON_ACTION_FORBIDDEN","LFG_LIST_SEARCH_RESULTS_RECEIVED","LFG_LIST_SEARCH_FAILED"}
local run,watch

local function public(v)
  if issecretvalue and issecretvalue(v) then return end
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
  if e:find("^ADDON_") then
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
  local scale=tour.f:GetEffectiveScale()/UIParent:GetEffectiveScale()
  local w,h=UIParent:GetWidth(),UIParent:GetHeight()
  local n=#tour.steps
  for i=1,n do
    local f=tour.f
    local left,right,top,bottom=f:GetLeft(),f:GetRight(),f:GetTop(),f:GetBottom()
    if not (left and top) then wrong[#wrong+1]=i.." not placed"
    elseif left*scale<-1 or right*scale>w+1 or bottom*scale<-1 or top*scale>h+1 then wrong[#wrong+1]=i.." off the screen" end
    if (f.body:GetBottom() or 0)<(f.next:GetTop() or 0) then wrong[#wrong+1]=i.." text over the buttons" end
    if i<n then UI.TourStep(1) end
  end
  UI.TourStop()
  add(#wrong==0 and "OK" or "!!","guide "..name,"%d steps%s",n,#wrong>0 and ", step "..table.concat(wrong,", step ") or "")
end
local function view(v)
  local t=debugprofilestop and debugprofilestop()
  if v[1]=="plan" then UI.Refresh() else show(v) end   -- the plan is open already and ready, opening it again would start it anew
  local spent=t and debugprofilestop()-t or 0
  local found=texts(S.frame,{n=0,cut=0})
  add(found.n>0 and "OK" or "!!","view "..v[1],"%.0f ms, %d texts, %d cut%s",spent,found.n,found.cut,#found>0 and ": "..table.concat(found," | ") or "")
end

---------------------------------------------------------------------------
-- По шагам: игра успевает перерисовать окно и ответить на поиск
---------------------------------------------------------------------------
local function finish()
  local r=run
  step("finder end",finderEnd)
  for _,e in ipairs(EVENTS) do watch:UnregisterEvent(e) end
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
  if not wasOpen then S.frame:Hide() end
  table.insert(r.out,1,"Mount Sheet Sync live test (/mss test)")
  table.insert(r.out,2,string.format("Problems: %d; screen %dx%d, scale %.2f",r.bad,UIParent:GetWidth(),UIParent:GetHeight(),S.frame:GetEffectiveScale()))
  run,S.testing=nil,nil
  ns.ShowCheck(table.concat(r.out,"\n").."\n\n"..ns.SelfCheck())
end
-- The plan is made in slices after the tab opens: wait for it, then measure the tab with its rows.
local function planReady()
  if S.planView then
    local stops,text=0,nil
    for _,e in ipairs(S.planView.list or {}) do
      if e.plan then stops=stops+1 elseif not text then text=e.text end
    end
    add("OK","plan","%d stops in %.1f s; %s",stops,GetTime()-run.planAt,tostring(text and text:gsub("|c%x%x%x%x%x%x%x%x",""):gsub("|r","") or "no summary"))
    return true
  elseif GetTime()-run.planAt>10 then
    add("!!","plan","not ready in 10 seconds")
    return true
  end
end
local function next_()
  if not run then return end
  if not S.frame:IsShown() then
    add("--","stopped","the window was closed")
    return finish()
  end
  local v=VIEWS[run.i+1]
  if v and v[1]=="plan" then
    if not run.planAt then run.planAt=GetTime() step("view plan",function() show(v) end) end
    local ready=true   -- an error is reported once and does not hold the rest
    step("plan",function() ready=planReady() end)
    if not ready and GetTime()-run.planAt<=10 then return C_Timer.After(.1,function() next_() end) end
  end
  run.i=run.i+1
  if v then
    step("view "..v[1],function() view(v) end)
    step("guide "..v[1],function() guide(v[1]) end)
  elseif not run.asked or run.answer or GetTime()-run.at>5 then return finish() end
  C_Timer.After(v and .1 or .5,function() next_() end)
end

function ns.SelfTest()
  if run then return end
  if InCombatLockdown and InCombatLockdown() then return ns.Print(L.gr_combat) end
  local open=S.frame and S.frame:IsShown()
  if not open then ns.ToggleWindow() end
  if not (S.frame and S.frame:IsShown()) then return end
  if S.demo then UI.TourStop() end
  local guild,every,help=UI.GroupProbe.state()
  run={out={},bad=0,blocked={},i=0,at=GetTime(),open=open,tab=ns.GetDB().tab,char=S.selectedChar,history=S.showHistory,
    guild=guild,every=every,help=help,count=ns.Count,finderWas=PVEFrame and PVEFrame:IsShown()}
  S.testing=true   -- страница гильдии не шлёт запрос
  ns.Count=function() end   -- проверка — не использование вкладок
  watch=watch or CreateFrame("Frame")
  watch:SetScript("OnEvent",onEvent)
  for _,e in ipairs(EVENTS) do watch:RegisterEvent(e) end
  ns.Print(L.test_start)
  step("finder",finder)
  next_()
end
