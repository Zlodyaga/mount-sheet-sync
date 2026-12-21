local _, ns = ...
local catalog = ns.CATALOG
local source, state, db
local WEEK = 604800

-- A second source for the same mount (e.g. The Oculus) has its own sheet counter.
local primary = {}
for _, row in ipairs(catalog.mounts) do
  primary[row.id] = primary[row.id] or row.kind
end
local function Counter(m)
  if primary[m.id] and primary[m.id] ~= m.kind then
    return tostring(m.id) .. "/" .. m.kind
  end
  return m.id
end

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
  for _, m in ipairs(data.mounts) do
    m.n = ns.CountNow(m, data, db.kills, ns.Match.KnownIds(data))
    state.attempts[Counter(m)] = m.n
  end
  state.seen, data.seen = seen, seen
end

local function Seed(m)
  if (state.edited and state.edited[Counter(m)]) or (state.attempts[Counter(m)] or 0) > 0 or not m.stats then return end
  local total = 0
  for _, c in pairs(db.chars or {}) do
    for _, id in ipairs(m.stats) do
      total = total + (c.stats and tonumber(c.stats[id]) or 0)
    end
  end
  if total > 0 then state.attempts[Counter(m)] = total end
end

function ns.BuildStandalone()
  if not ns.standalone then return end
  local finish = ns.WeekEnd()
  local week = finish and finish - WEEK or time() - WEEK
  local data = {generated=week, resetAt=week, known=catalog.known, names=catalog.names, seen=state.seen,
                chars={}, mounts={}, had={}, rewards={}, standalone=true}
  local got, byIndex = {}, {}
  for _, id in ipairs(db.collection and db.collection.ids or {}) do
    got[id] = true
    if ns.SIDE_TWINS[id] then got[ns.SIDE_TWINS[id]] = true end
  end
  local names = {}
  local chars = ns.ListCharacters()
  for _, c in ipairs(chars) do names[c.name] = (names[c.name] or 0) + 1 end
  for _, c in ipairs(chars) do
    local saved = db.chars[c.key]
    local key = saved.guid or c.key
    local ch = {name=names[c.name] > 1 and c.key or c.name, keys={ns.Norm(c.key), ns.Norm(c.name)}, items={}, off={},
                unknown=(c.seen or 0) < week}
    local off = state.off[key] or {}
    for _, item in ipairs(catalog.items) do
      if not got[item.id] and (not item.faction or not saved.faction or saved.faction == item.faction
          or ns.SIDE_TWINS[item.id]) then
        local dest = next(off) and off[ns.AttemptKey(item)] and ch.off or ch.items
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
  for index, row in ipairs(catalog.mounts) do
    local m = Copy(row)
    byIndex[index] = m
    if m.id then Seed(m) end
    m.n = state.attempts[Counter(m)] or 0
    if not got[m.id] then
      data.mounts[#data.mounts+1] = m
    end
  end
  for _, index in ipairs(catalog.had) do
    local m = byIndex[index]
    if got[m.id] then
      data.had[#data.had+1] = m
    end
  end
  MountSheetSyncSheet = data
  data.importEdits = state.importEdits
  Fold(data)
  data.importEdits, state.importEdits = nil, nil
end

function ns.LocalPlan(key, rec, defer)
  if not state then return end
  state.off[key] = state.off[key] or {}
  for _, item in ipairs(catalog.items) do
    if ns.IsNotFarmed({rec}, item) then
      local row = ns.AttemptKey(item)
      state.off[key][row] = not rec.farm or nil
      if ns.standalone then
        state.plans = state.plans or {}
        state.plans[key] = state.plans[key] or {}
        state.plans[key][row] = {time=rec.time, id=rec.id}
      end
    end
  end
  if not defer then ns.BuildStandalone() end
end

function ns.LocalEdit(m, n)
  if not m.id then return false end
  Fold(MountSheetSyncSheet)
  state.edited = state.edited or {}
  state.edited[Counter(m)] = true
  state.attempts[Counter(m)] = n
  ns.BuildStandalone()
  ns.Changed()
  return true
end

function ns.FoldLocal()
  if ns.standalone then Fold(MountSheetSyncSheet) end
end

-- SyncEngine ignores records older than 60 days. Reissue only a still-different
-- plan for a character and row actually present in the returning sheet.
local function RestorePlans()
  for key, c in pairs(db.chars or {}) do
    local id = c.guid or key
    local plans = state.plans and state.plans[id]
    if plans then
      local player = {name=c.name, realm=c.realm, key=id}
      local ch = ns.Match.FindCharacter(source, player)
      if ch then
        for _, rows in ipairs({ch.items or {}, ch.off or {}}) do
          for _, item in ipairs(rows) do
            local row = ns.AttemptKey(item)
            local plan = plans[row]
            if plan and plan.time then
              local expired = time() - plan.time > 60 * 86400
              local off = (state.off[id] or {})[row] == true
              if off == (rows == ch.off) then
                plans[row] = nil
              elseif expired and ns.AddPlan(item, "row", not off, player) then
                plans[row] = nil
              end
            end
          end
        end
      end
    end
  end
end

local function Compare()
  local diff = {}
  Each(source, function(m)
    local ours = state.attempts[Counter(m)]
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
    state.attempts[Counter(d.row)] = localValue and d.ours or d.theirs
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
    if valid and state.active then
      RestorePlans()
      Compare()
    end
    if valid and not state.active then
      -- Keep the baseline even when removing the companion also removes SheetData.lua.
      Each(source, function(m) state.attempts[Counter(m)] = tonumber(m.n) or 0 end)
      state.seen = {}
      for _, rec in ipairs(db.kills) do
        if rec.id and ((source.seen and source.seen[rec.id]) or
            (not source.seen and (rec.time or 0) <= (source.generated or 0))) then
          state.seen[rec.id] = true
        end
      end
    end
    return
  end
  if valid and not state.active then
    Each(source, function(m)
      state.attempts[Counter(m)] = ns.CountNow(m, source, db.kills, ns.Match.KnownIds(source))
    end)
    state.seen = {}
    for _, rec in ipairs(db.kills) do
      if rec.id then state.seen[rec.id] = true end
    end
  end
  local entering = not state.active
  state.importEdits = entering and not valid or nil
  state.active = true
  if valid and entering then
    for _, ch in ipairs(source.chars) do
      for key, c in pairs(db.chars or {}) do
        if c.name == ch.name or key == ch.name then
          local id = c.guid or key
          state.off[id] = {}
          for _, item in ipairs(ch.off or {}) do state.off[id][ns.AttemptKey(item)] = true end
        end
      end
    end
  end

  if entering then
    for _, rec in ipairs(db.kills) do
      if rec.kind == "plan" and rec.charKey and not (valid and source.seen and source.seen[rec.id]) then
        ns.LocalPlan(rec.charKey, rec, true)
      end
    end
  end
  ns.BuildStandalone()
end

function ns.ModeText()
  return ns.standalone and ns.L.mode_local or ns.L.mode_program
end
