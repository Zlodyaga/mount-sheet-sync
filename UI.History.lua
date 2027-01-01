local _,ns=...
local UI,H=ns.UI,ns.History
local S,P=UI.state,UI.private
local L,D=P.L,P.Draw

local function panel(key,height)
  local f=S[key]
  if not f then
    f=CreateFrame("Frame",nil,S.groupParent)
    S[key]=f
  end
  D.fit()
  local more=D.A+D.B
  f:SetPoint("TOPLEFT",key=="history" and math.floor(more/2) or 0,0)   -- the numbers stay together, in the middle
  f:SetSize(836+(key=="history" and 0 or more),height)
  D.reset(f)
  f:Show()
  return f
end

-- rows - the list (ns.GetDrops): how many there are stands on the right, where «История» says since when it counts.
function UI.DropTabs(rows)
  local f=panel("dropTabs",32)
  D.tabs(f,{L.hist_list,L.hist_history},S.showHistory and 2 or 1,function(i)
    local on=i==2
    S.showHistory=on
    UI.Refresh(true)
  end)
  if rows and #rows>0 then
    local before,bought=0,0
    for _,d in ipairs(rows) do
      if d.bought then bought=bought+1 elseif UI.DroppedBefore(d) then before=before+1 end
    end
    D.text(f,422,6,398+D.A+D.B,string.format(L.drops_head,#rows-before-bought)..(bought>0 and "   —   "..string.format(L.drops_bought_head,bought) or "")..(before>0 and "   —   "..string.format(L.drops_before,before) or ""),"Dim",nil,"RIGHT")
  end
  return f
end

local function duration(s)
  local m=ns.RunMinutes(s)
  if m<60 then return string.format(L.duration_m,m) end
  return string.format(L.duration_hm,math.floor(m/60),m%60)
end
local function measured(s)
  if ns.CurrentLanguage()=="ruRU" and s.runs%10==1 and s.runs%100~=11 then
    return string.format(L.hist_run,s.runs)
  end
  return string.format(L.hist_runs,s.runs)
end
local function inside(text)   -- the same in brackets, after a number
  return (text:gsub("^П","п"):gsub("^%u",string.lower))
end
local function record(m)
  return m and string.format(L.hist_try,m.n,m.name) or "—"
end
local card=P.Skin.COLOR.raised
function UI.History()
  local f=panel("history",458)
  local tabs=UI.DropTabs()
  local s=H.Summary()
  if H.Last() then
    D.button(tabs,228,4,188,L.hist_last,function() UI.Weekly(false) end)
  end
  D.text(tabs,422,6,398+D.A+D.B,string.format(L.hist_since,H.Date(s.since))..(s.unknown>0 and "   —   "..L.hist_unknown..": "..s.unknown or ""),"Dim",nil,"RIGHT")
  if #s.chars==0 then
    D.text(f,9,215,817,L.hist_empty,"Dim",nil,"CENTER")
    return
  end
  local labels={L.hist_week,L.hist_month,L.hist_time_all,L.hist_avg}
  for i,v in ipairs({s.current,s.recent,s.runs>0 and duration(s.secs) or "—",
      s.avg and duration(s.avg) or "—"}) do
    local x=9+(i-1)*206
    D.fill(f,x,44,199,76,card)
    D.text(f,x,52,199,v,"Number",nil,"CENTER",30)
    D.text(f,x,88,199,labels[i],"Dim",nil,"CENTER")
  end
  if s.runs>0 then D.text(f,421,126,199,measured(s),"Small",nil,"CENTER") end
  if s.nodrops then D.text(f,627,126,199,L.hist_avgnone,"Small",nil,"CENTER") end
  D.fill(f,324,158,1,286)
  -- Luck is the chance over all attempts, not their number: nine attempts at 20% are bad luck.
  local lucky,unlucky=ns.DropLuck(ns.GetDrops())
  local function luck(v,note)
    local d=v and v.d
    return d and "|cffc9a0ff"..P.Safe(d.name).."|r - "..string.format(L.hist_attempt,d.n).."\n|cff8c8c8c"..string.format(L[note],ns.FormatChance(d.n,d.p)).."|r" or "—"
  end
  for i,v in ipairs({{"hist_best",s.day and s.day.." — "..H.Mounts(s.best,L) or "—"},
      {"hist_luck",luck(lucky,"hist_luck_note")},{"hist_bad",luck(unlucky,"hist_bad_note")}}) do
    local y=163+(i-1)*92
    D.text(f,16,y,296,L[v[1]],"Title")
    D.para(f,16,y+26,296,60,v[2],"Name")
  end
  local function line(parent,y,r)
    local cols=r and {P.ClassColored(r.name,r.class),r.kills,r.runs>0 and duration(r.secs) or "—",r.drops}
      or {L.hist_chars,L.hist_kills,L.hist_time,L.hist_drops}
    for i,x in ipairs({0,148,242,369}) do
      D.text(parent,x+(r and 0 or 344),y,({148,94,127,99})[i],cols[i],r and "Name" or "Gold",nil,i==1 and "LEFT" or "RIGHT")
    end
  end
  line(f,163)
  D.fill(f,344,189,468,1)
  local rows={}
  for i,r in ipairs(s.chars) do rows[i]=function(parent) line(parent,6,r) end end
  if #rows>0 then D.list(f,"characters",344,194,472,246,30,rows) end
end

local function reportWindow()
  if S.weekly then return S.weekly end
  local f=P.Skin.Window("MountSheetSyncWeekly",550,354,"DIALOG",S.frame)
  f:SetFrameLevel(S.groupParent:GetFrameLevel()+20)
  f:SetPoint("CENTER",S.groupParent,"CENTER")
  f.body=CreateFrame("Frame",nil,f)
  f.body:SetAllPoints()
  local scroll=CreateFrame("ScrollFrame",nil,f.body,"UIPanelScrollFrameTemplate")
  scroll:SetPoint("TOPLEFT",24,-82)
  scroll:SetSize(470,204)
  f.scroll=scroll
  local box=CreateFrame("EditBox",nil,scroll)
  box:SetWidth(470)
  scroll:SetScrollChild(box)
  box:SetMultiLine(true)
  box:SetFontObject(MSSFontName)
  box:SetAutoFocus(false)
  box:SetScript("OnMouseUp",function(self) self:HighlightText() end)
  box:SetScript("OnEscapePressed",function() f:Hide() end)
  box:SetScript("OnTextChanged",function(self,user)
    if user then self:SetText(f.text) self:HighlightText() end
  end)
  f.box=box
  S.frame:HookScript("OnHide",function() f:Hide() end)
  S.weekly=f
  return f
end

function UI.Weekly(auto)
  local w=H.Last(auto)
  if not w then return end
  local s=H.Summary(w)
  local f=reportWindow()
  local b=f.body
  local dates=H.Date(w-604800).." — "..H.Date(w-1)
  local items={
    {L.hist_drops,H.Mounts(s.drops,L)},
    {L.hist_kills,s.kills},
    {L.hist_chars,#s.chars},
    {L.hist_time,s.runs>0 and duration(s.secs).." ("..inside(measured(s))..")" or "—"}
  }
  -- One drop is a line of its own; the luckiest and the longest are told apart only among several.
  local mounts=s.mounts
  if #mounts==1 then
    items[1][2]=s.fast and record(s.fast) or mounts[1]
    mounts={}
  elseif s.fast and s.fast.n~=s.long.n then
    items[5]={L.hist_fast,record(s.fast)}
    items[6]={L.hist_long,record(s.long)}
  end
  f.titleText:SetText(L.hist_report)
  local function close() f:Hide() end
  local function copy(names)
    D.reset(b)
    f:SetHeight(354)
    local lines={"**"..L.hist_report.."**  "..dates}
    for _,v in ipairs(items) do lines[#lines+1]="- **"..v[1].."**  "..v[2] end
    if #mounts>0 then table.insert(lines,3,table.concat(mounts,", ")) end
    if names then
      local chars={}
      for i,r in ipairs(s.chars) do chars[i]=r.name end
      lines[#lines+1]=table.concat(chars,", ")
    end
    f.text=table.concat(lines,"\n")
    D.text(b,22,44,500,L.hist_copyhint,"Gold")
    D.fill(b,15,70,520,224,{.04,.035,.06,1})
    f.names=D.check(b,20,309,L.hist_names,names,function(self) copy(self:GetChecked()) end)
    D.button(b,399,309,134,L.hist_close,close)
    f.scroll:Show()
    f.box:SetText(f.text)
    f.box:SetFocus()
    f.box:HighlightText()
  end
  D.reset(b)
  f.scroll:Hide()
  D.text(b,20,42,510,dates,"Title",nil,"CENTER")
  for i,v in ipairs(items) do
    local y=73+(i-1)*37
    if i%2==1 then D.fill(b,16,y,518,35,card) end
    D.text(b,26,y+8,174,v[1],"Dim")
    D.text(b,201,y+8,321,v[2],"Strong",i==1 and D.gold or nil,"RIGHT")
  end
  local y=73+#items*37
  if #mounts>0 then
    local rows={}
    for i,name in ipairs(mounts) do
      rows[i]=function(parent) D.text(parent,0,0,504,name,"Gold",nil,"CENTER") end
    end
    local h=math.min(5,#mounts)*21
    D.list(b,"weeklyDrops",20,y+6,510,h,21,rows)
    y=y+h+6
  end
  f:SetHeight(y+56)
  f.copy=D.button(b,16,y+14,245,L.hist_copy,function() copy(false) end,"main")
  D.button(b,399,y+14,134,L.hist_close,close)
  f:Show()
  ns.GetDB().history.shown=w
end
