local _,ns=...
local UI,G=ns.UI,ns.Guild
local P=UI.private
local L=P.L
local draft,editing,scope,reason,errorText={},false,nil,1
local function update()
  draft,editing,scope,errorText={},false,nil,nil
  UI.Refresh()
end
local function short(name)
  local nick,realm=name:match("^([^-]+)%-(.+)$")
  return P.Safe(realm==GetNormalizedRealmName() and nick or name)
end
local function consent(f,D,tag,me,on)
  D.text(f,322,52,480,on and L.gg_edit or L.gg_off,"Title")
  D.text(f,322,80,480,P.Safe(tag).." - "..L.gg_identity..": "..short(me))
  for i=1,5 do
    local function toggle()
      draft[i]=not draft[i]
      if not draft[4] then draft[5]=false end
      errorText=nil
      UI.Refresh()
    end
    D.check(f,i==5 and 346 or 322,85+i*27,L["gg_"..i],draft[i],(i~=5 or draft[4]) and toggle or nil)
  end
  D.text(f,322,250,493,L.gg_warn,"Small")
  D.text(f,322,269,493,L.gg_exp,"Small")
  if errorText then D.text(f,322,291,480,errorText,"Warn") end
  D.button(f,322,317,148,on and L.gg_edit or L.gg_on,function()
    if G.Info()==tag and G.Save(draft)==false then
      errorText=L.gg_choose
      return UI.Refresh()
    end
    update()
  end,"main")
  D.button(f,480,317,134,L.gg_later,function()
    if not on then UI.SelectTab(1) end
    update()
  end)
  if on then D.button(f,322,365,372,L.gg_stop,function()
    if G.Info()==tag then G.Save(nil) end
    update()
  end) end
end
local function person(row,D,name,online,class,detail,remaining)
  local c=(RAID_CLASS_COLORS or {})[class]
  local color=c and c.colorStr
  local label=short(name)
  if color then label="|c"..color..label.."|r" end
  D.fill(row,5,11,9,9,nil,P.Skin.DOT):SetVertexColor(unpack(online and D.green or P.Skin.COLOR.control))
  if not online then D.fill(row,7,13,5,5,nil,P.Skin.DOT):SetVertexColor(unpack(P.Skin.COLOR.panel)) end
  D.text(row,20,6,150,label)
  D.text(row,174,6,143,detail or "")
  D.text(row,320,6,96,remaining or (online and L.gg_online or L.gg_offline),"Small",nil,"RIGHT")
  if online then
    D.button(row,424,3,92,L.gg_msg,function()
      if ChatFrameUtil and ChatFrameUtil.SendTell then pcall(ChatFrameUtil.SendTell,name)
      elseif ChatFrame_SendTell then pcall(ChatFrame_SendTell,name) end
    end)
  end
end
function UI.Guild(t,D,peers,online,classes)
  local f=UI.state.group
  local tag,me,s=G.Info()
  P.GroupFooter("")
  if not tag or not me then scope=nil D.empty(f,L.gg_none) return end
  local on=s and s.on
  if scope~=tag then draft,editing,scope,errorText={},false,tag,nil end
  if not on or editing then consent(f,D,tag,me,on) return end
  P.GroupFooter(string.format(L.gg_visible,short(me)).." |cffffd24a"..L.gg_edit.."|r",function()
    for i=1,5 do draft[i]=s[i] end
    editing=true
    UI.Refresh()
  end)
  local id=t and t.m.id
  if id and s[1] then
    local n=0
    for _ in pairs(s.goals) do n=n+1 end
    D.check(f,300,104,L.gg_goal.." "..n.."/10",s.goals[id],function()
      if s.goals[id] then s.goals[id]=nil elseif n<10 then s.goals[id]=true end
      G.Changed()
      UI.Refresh()
    end):SetHitRectInsets(0,-130,0,0)
  end
  if (id or s.search) and s[2] then
    if s.search and s.search==id then reason=s.reason end
    D.button(f,459,100,168,reason==1 and L.gg_run or L.gg_reason,function()
      reason=3-reason
      if id and s.search==id then s.reason=reason G.Changed() end
      UI.Refresh()
    end)
    D.button(f,666,54,160,s.search and L.gg_cancel or L.gg_find,function()
      if s.search then s.search=nil else s.search,s.untilTime,s.reason=id,time()+7200,reason end
      G.Changed()
      UI.Refresh()
    end,"main")
  end
  local rows,drops,names={},{},{}
  for name in pairs(peers) do names[#names+1]=name end
  table.sort(names)
  for i,key in ipairs({"gg_seek","gg_need","gg_help"}) do
    local first=true
    for _,name in ipairs(names) do
      local p=peers[name]
      local seeking=id and p.search==id
      if i==1 and seeking or i==2 and id and p.goals[id] and not seeking or i==3 and p.help then
        if first then
          rows[#rows+1]=function(row) D.text(row,0,7,510,L[key],"Strong",D.gold) end
          first=false
        end
        local detail=i==1 and (p.reason==1 and L.gg_run or L.gg_reason)
        local remaining=i==1 and math.ceil((p.untilTime-time())/60).." "..L.unit_min
        rows[#rows+1]=function(row) person(row,D,name,online[name],classes[name],detail,remaining) end
      end
    end
  end
  for _,name in ipairs(names) do
    for mount,d in pairs(peers[name].drops) do
      local label=C_MountJournal.GetMountInfoByID(mount) or tostring(mount)
      drops[#drops+1]=function(row)
        D.text(row,0,5,82,L.gg_drop..":","Strong",D.gold)
        D.text(row,83,5,111,short(name))
        D.text(row,197,5,214,P.Safe(label),"Name",D.purple)
        D.text(row,413,5,103,date("!%d.%m",d.day*86400)..(d.n and "  #"..d.n or ""),"Small",nil,"RIGHT")
      end
    end
  end
  if #rows>0 then D.list(f,"people",298,130,518,#drops>0 and 275 or 310,30,rows)
  else D.empty(f,L.gg_empty) end
  if #drops>0 then
    D.fill(f,298,412,528,1)
    D.list(f,"drops",298,418,518,29,28,drops)
  end
  return true
end
