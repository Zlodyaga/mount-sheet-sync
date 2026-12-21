local _,ns=...
local UI,H=ns.UI,ns.History
local S,P=UI.state,UI.private
local L,D=P.L,P.Draw

local function panel(key,height)
  local f=S[key]
  if not f then
    f=CreateFrame("Frame",nil,S.groupParent)
    S[key]=f
    f:SetPoint("TOPLEFT",0,0)
    f:SetSize(836,height)
  end
  D.reset(f)
  f:Show()
  return f
end

function UI.DropTabs()
  local f=panel("dropTabs",32)
  D.tabs(f,L.hist_list,L.hist_history,S.showHistory,function(on)
    S.showHistory=on
    UI.Refresh(true)
  end)
  return f
end

local function duration(s)
  return string.format("%d:%02d:%02d",math.floor(s/3600),math.floor(s/60)%60,s%60)
end
local function measured(s)
  if ns.CurrentLanguage()=="ruRU" and s.runs%10==1 and s.runs%100~=11 then
    return string.format(L.hist_run,s.runs)
  end
  return string.format(L.hist_runs,s.runs)
end
local function record(m)
  return m and (m.n.." — "..m.name) or "—"
end
local card={.14,.12,.19,.7}
function UI.History()
  local f=panel("history",458)
  local tabs=UI.DropTabs()
  local s=H.Summary()
  D.text(tabs,260,6,560,string.format(L.hist_since,H.Date(s.since)).."   —   "..L.hist_unknown.."  "..s.unknown,"Dim",nil,"RIGHT")
  if #s.chars==0 then
    D.text(f,344,270,468,L.hist_empty,"Dim",nil,"CENTER")
  end
  local labels={L.hist_week,L.hist_month,L.hist_time,L.hist_avg}
  for i,v in ipairs({s.current,s.recent,s.runs>0 and duration(s.secs) or "—",
      s.runs*s.drops>0 and duration(math.floor(s.secs/s.drops+.5)) or "—"}) do
    local x=9+(i-1)*206
    D.fill(f,x,44,199,76,card)
    D.text(f,x,52,199,v,"Number",nil,"CENTER",30)
    D.text(f,x,88,199,labels[i],"Dim",nil,"CENTER")
  end
  D.text(f,12,128,805,measured(s),"Small",nil,"RIGHT")
  D.fill(f,324,158,1,286)
  for i,k in ipairs({"best","fast","long"}) do
    local y=163+(i-1)*90
    D.text(f,16,y,296,L["hist_"..k],"Title")
    D.text(f,16,y+26,296,k=="best" and (s.day and s.day.." — "..s.best or "—") or record(s[k]),"Strong")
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
