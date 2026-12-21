local _, ns = ...
local catalog = ns.CATALOG
local source, state, db
local WEEK = 604800

local function Copy(row)
  local out = {}
  for k, v in pairs(row) do out[k] = v end
  return out
end

local function Each(data, fn)
  for _, rows in ipairs({data.mounts or {}, data.had or {}}) do
    for _, m in ipairs(rows) do
      if m.id then fn(m) end
    end
  end
end

local function Fold(data)
  local seen = {}
  for _, rec in ipairs(db.kills) do
    if rec.id then seen[rec.id] = true end
  end
  Each(data, function(m)
    m.n = ns.CountNow(m, data, db.kills, ns.Match.KnownIds(data))
    state.attempts[m.id] = m.n
  end)
  state.seen, data.seen = seen, seen
end

local function Seed(m)
  if (state.edited and state.edited[m.id]) or (state.attempts[m.id] or 0) > 0 or not m.stats then return end
  local total = 0
  for _, c in pairs(db.chars or {}) do
    for _, id in ipairs(m.stats) do
      total = total + (c.stats and tonumber(c.stats[id]) or 0)
    end
  end
  if total > 0 then state.attempts[m.id] = total end
end

function ns.BuildStandalone()
  if not ns.standalone then return end
  local finish = ns.WeekEnd()
  local week = finish and finish - WEEK or time() - WEEK
  local data = {generated=week, resetAt=week, known=catalog.known, names=catalog.names, seen=state.seen,
                chars={}, mounts={}, had={}, rewards={}, standalone=true}
  local got = {}
  for _, id in ipairs(db.collection and db.collection.ids or {}) do
    got[id] = true
    if ns.SIDE_TWINS[id] then got[ns.SIDE_TWINS[id]] = true end
  end
  for _, c in ipairs(ns.ListCharacters()) do
    local saved = db.chars[c.key]
    local key = saved.guid or c.key
    local ch = {name=c.name, keys={ns.Norm(c.key), ns.Norm(c.name)}, items={}, off={},
                unknown=(c.seen or 0) < week}
    for _, item in ipairs(catalog.items) do
      if not got[item.id] and (not item.faction or not saved.faction or saved.faction == item.faction
          or ns.SIDE_TWINS[item.id]) then
        local dest = (state.off[key] or {})[ns.AttemptKey(item)] and ch.off or ch.items
        dest[#dest+1] = item
      end
    end
    data.chars[#data.chars+1] = ch
  end
  for _, row in ipairs(catalog.rewards) do
    local m = Copy(row)
    m.got = got[m.id] or false
    data.rewards[#data.rewards+1] = m
  end
  for _, row in ipairs(catalog.mounts) do
    local m = Copy(row)
    if m.id then Seed(m) end
    m.n = state.attempts[m.id] or 0
    if not got[m.id] then
      data.mounts[#data.mounts+1] = m
    elseif m.p and m.p < 1 then
      data.had[#data.had+1] = m
    end
  end
  MountSheetSyncSheet = data
  Fold(data)
end

function ns.LocalPlan(key, rec)
  if not state then return end
  state.off[key] = state.off[key] or {}
  for _, item in ipairs(catalog.items) do
    if ns.IsNotFarmed({rec}, item) then
      state.off[key][ns.AttemptKey(item)] = not rec.farm or nil
    end
  end
  ns.BuildStandalone()
end

function ns.LocalEdit(m, n)
  if not m.id then return false end
  Fold(MountSheetSyncSheet)
  state.edited = state.edited or {}
  state.edited[m.id] = true
  state.attempts[m.id] = n
  ns.BuildStandalone()
  ns.Changed()
  return true
end

function ns.FoldLocal()
  if ns.standalone then Fold(MountSheetSyncSheet) end
end

local function Compare()
  local diff = {}
  Each(source, function(m)
    local ours = state.attempts[m.id]
    local theirs = ns.CountNow(m, source, db.kills, ns.Match.KnownIds(source))
    if ours and ours ~= theirs then
      diff[#diff+1] = {row=m, ours=ours, theirs=theirs}
    end
  end)
  ns.differences = diff
  if #diff == 0 then state.active = false return end
  local frame = CreateFrame("Frame", nil, UIParent, "BackdropTemplate")
  frame:SetFrameStrata("DIALOG")
  frame:SetPoint("CENTER")
  frame:EnableMouse(true)
  local bg = frame:CreateTexture(nil, "BACKGROUND")
  bg:SetAllPoints()
  bg:SetColorTexture(0.04, 0.05, 0.07, 0.98)
  local rows = {}
  local function Refresh()
    if #diff == 0 then
      state.active = false
      frame:Hide()
      return
    end
    frame:SetSize(610, 30 + math.min(#diff, 8) * 55)
    for i, row in ipairs(rows) do
      local d = diff[i]
      row:SetShown(d ~= nil)
      if d then
        row.label:SetText(string.format(ns.L.compare_counts, #diff,
          ns.Shown(d.row, "mount") or d.row.mount, d.ours, d.theirs))
      end
    end
  end
  function ns.ResolveCount(localValue, index)
    index = index or 1
    local d = diff[index]
    if not d or (localValue and not ns.SetAttempts(d.row, d.ours)) then return end
    state.attempts[d.row.id] = localValue and d.ours or d.theirs
    table.remove(diff, index)
    Refresh()
  end
  for i = 1, math.min(8, #diff) do
    local row = CreateFrame("Frame", nil, frame)
    rows[i] = row
    row:SetSize(580, 54)
    row:SetPoint("TOPLEFT", 15, -15 - (i-1)*55)
    row.label = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    row.label:SetSize(300, 52)
    row.label:SetPoint("LEFT")
    for j, title in ipairs({ns.L.mode_local, ns.L.mode_program}) do
      local button = CreateFrame("Button", nil, row, "UIPanelButtonTemplate")
      button:SetSize(135, 26)
      button:SetPoint("RIGHT", (j-2)*140, 0)
      button:SetText(title)
      button:SetScript("OnClick", function() ns.ResolveCount(j == 1, i) end)
    end
  end
  Refresh()
  frame:Show()
end

function ns.StartMode()
  db = ns.GetDB()
  db.mode = db.mode or "auto"
  source = MountSheetSyncSheet
  if type(source) == "table" and source.standalone then source = ns.programSheet end
  ns.programSheet = source
  state = db.standalone or {attempts={}, off={}, seen={}}
  db.standalone = state
  local valid = type(source) == "table" and type(source.chars) == "table"
  local fresh = valid and (ns.ProgramState() == "online" or
    (tonumber(source.generated) or 0) >= (ns.WeekEnd() or time()) - WEEK)
  ns.standalone = db.mode == "local" or (db.mode == "auto" and not fresh)
  if not ns.standalone then
    if valid and state.active then Compare() end
    return
  end
  if valid and not state.active then
    Each(source, function(m)
      state.attempts[m.id] = ns.CountNow(m, source, db.kills, ns.Match.KnownIds(source))
    end)
    state.seen = {}
    for _, rec in ipairs(db.kills) do
      if rec.id then state.seen[rec.id] = true end
    end
  end
  state.active = true
  if valid and not source.standalone then
    for _, ch in ipairs(source.chars) do
      for key, c in pairs(db.chars or {}) do
        if c.name == ch.name and ch.off then
          local id = c.guid or key
          if not state.off[id] then
            state.off[id] = {}
            for _, item in ipairs(ch.off) do state.off[id][ns.AttemptKey(item)] = true end
          end
        end
      end
    end
  end

  ns.BuildStandalone()
end

function ns.ModeText()
  return ns.standalone and ns.L.mode_local or ns.L.mode_program
end
