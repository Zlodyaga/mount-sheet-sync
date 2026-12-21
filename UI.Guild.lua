local _,ns=...
local UI,G=ns.UI,ns.Guild
local P=UI.private
local L=P.L
local draft,editing,scope,reason,offset={},false,nil,1,0
local function update()
  draft,editing,scope={},false,nil
  UI.Refresh()
end
function UI.Guild(t,draw)
  local tag,me,s=G.Info()
  if not tag or not me then
    scope=nil
    draw(295,94,510,L.gg_none)
    return
  end
  local on=s and s.on
  if scope~=tag then draft,editing,scope={},false,tag end
  if not on or editing then
    draw(295,84,520,(on and "" or L.gg_off.."   ")..P.Safe(tag))
    draw(295,108,520,L.gg_identity.."   "..P.Safe(me))
    for i=1,5 do
      draw(295,108+i*24,520,(draft[i] and "[x] " or "[ ] ")..L["gg_"..i],function()
        draft[i]=not draft[i]
        UI.Refresh()
      end,draft[i])
    end
    draw(295,254,520,L.gg_warn)
    draw(295,278,520,L.gg_exp)
    draw(295,304,245,on and L.gg_edit or L.gg_on,function()
      if G.Info()==tag then G.Save(draft) end
      update()
    end)
    draw(550,304,245,L.gg_later,function()
      if not on then UI.SelectTab(1) end
      update()
    end)
    if on then draw(295,334,520,L.gg_stop,function() if G.Info()==tag then G.Save(nil) end update() end) end
    return
  end
  draw(295,3,325,P.Safe(me))
  draw(625,3,180,L.gg_edit,function()
    for i=1,5 do draft[i]=s[i] end
    editing=true
    UI.Refresh()
  end)
  local peers,online=G.People()
  local id=t and t.m.id
  if id and s[1] then
    local n=0
    for _ in pairs(s.goals) do n=n+1 end
    draw(295,88,150,L.gg_goal.." "..n.."/10",function()
      if s.goals[id] then s.goals[id]=nil elseif n<10 then s.goals[id]=true end
      G.Changed()
      UI.Refresh()
    end,s.goals[id])
  end
  if (id or s.search) and s[2] then
    if s.search==id and id then reason=s.reason end
    draw(450,88,170,reason==1 and L.gg_run or L.gg_reason,function()
      reason=3-reason
      if id and s.search==id then s.reason=reason G.Changed() end
      UI.Refresh()
    end)
    draw(625,88,190,s.search and L.gg_cancel or L.gg_find,function()
      if s.search then s.search=nil else s.search,s.untilTime,s.reason=id,time()+7200,reason end
      G.Changed()
      UI.Refresh()
    end,s.search==id)
  end
  local rows={}
  for i,key in ipairs({"gg_seek","gg_need","gg_help","gg_drop"}) do
    rows[#rows+1]={label=L[key]}
    for name,p in pairs(peers) do
      local text
      if i==1 and id and p.search==id then
        text=(p.reason==1 and L.gg_run or L.gg_reason).." "..math.ceil((p.untilTime-time())/60).." "..L.col_min
      elseif i==2 and id and p.goals[id] or i==3 and p.help then text=""
      elseif i==4 then
        for mount,d in pairs(p.drops) do
          rows[#rows+1]={name=name,text=(C_MountJournal.GetMountInfoByID(mount) or tostring(mount))..(d.n and " #"..d.n or "")}
        end
      end
      if text then rows[#rows+1]={name=name,text=text} end
    end
  end
  if #rows==4 then rows[5]={label=L.gr_empty} end
  if offset>=#rows then offset=0 end
  for i=1,9 do
    local r=rows[offset+i]
    local y=90+i*26
    if r and r.label then draw(295,y,510,r.label)
    elseif r then
      draw(295,y,175,P.Safe(r.name))
      draw(472,y,210,P.Safe(r.text))
      local function whisper()
        if ChatFrameUtil and ChatFrameUtil.SendTell then pcall(ChatFrameUtil.SendTell,r.name)
        elseif ChatFrame_SendTell then pcall(ChatFrame_SendTell,r.name) end
      end
      draw(685,y,130,online[r.name] and L.gg_msg or L.gg_offline,online[r.name] and whisper or nil)
    end
  end
  if offset>0 then draw(295,354,100,"- 9",function() offset=offset-9 UI.Refresh() end) end
  if offset+9<#rows then draw(690,354,100,"+ 9",function() offset=offset+9 UI.Refresh() end) end
end
