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

--- Rows of the next game patch come with the addon in advance (soon) and wait until the game itself has the mount.
function ns.InGame(row)
  if row.soon and C_MountJournal and C_MountJournal.GetMountInfoByID(row.id) then row.soon = nil end
  return not row.soon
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
  -- Counted this week but no longer in the log (Journal.lua): a lockout scan may bring them back.
  for _, kill in pairs(db.week and db.week.ids or {}) do seen[kill.id] = true end
  for _, m in ipairs(data.mounts) do
    m.n = ns.CountNow(m, data, db.kills, ns.Match.KnownIds(data))
    state.attempts[Counter(m)] = m.n
  end
  state.seen, data.seen = seen, seen
end

-- Like the companion (CollectionSync.ImportAttempts): never below the game's kill statistics of all characters.
-- Wait for the first lockout scan of the session: a kill made before login is in both, and counting it first keeps it one.
-- The scan normally comes within seconds; after a minute do not wait for it any longer.
local started
local function Seed(m, collected)
  local now = state.attempts[Counter(m)] or 0
  if state.hadProgram or (state.edited and state.edited[Counter(m)]) or (collected and now > 0) or not m.stats then return end
  if not ns.scanned and GetTime() - started < 60 then return end
  local total = 0
  for _, c in pairs(db.chars or {}) do
    for _, id in ipairs(m.stats) do
      total = total + (c.stats and tonumber(c.stats[id]) or 0)
    end
  end
  if total > now then state.attempts[Counter(m)] = total end
end

-- OnLoginCollection remembers the player before StartMode selects the source.
local pendingCharacter
function ns.OnNewCharacter(key)
  if not state then
    pendingCharacter = key
  elseif ns.standalone and state.autoAdd == false then
    state.skipped[key] = state.skipped[key] or "auto"   -- not the player's own choice: the program's list does not follow it
  end
end

-- Who is in the lists: the last change wins, wherever it was made (3.2.4). Here it is the tick (c.listed, c.listedAt) and the
-- first login (c.since), in the companion its window of characters (source.roster = { { name, at, listed } }, program 2.10.7).
-- Those the companion's list does not have get their rows from the addon (ch.extra); outside - the ones nobody has asked for.
local outside, pool = {}, nil

-- Is the character in the lists? With the program only what the player has unticked is left out.
function ns.IsListed(key)
  if not ns.standalone and outside[key] then return false end
  local v = state and state.skipped and state.skipped[key]
  return not v or v == "auto" and not ns.standalone
end

-- All rows of the companion's list, without the marks of the characters: its own words, so that the grid has one row for a boss.
local function Pool()
  if pool then return pool end
  local met = {}
  pool = {}
  for _, ch in ipairs(source.chars) do
    for _, list in ipairs(type(ch) == "table" and { ch.items or {}, ch.off or {} } or {}) do
      for _, item in ipairs(list) do
        local key = type(item) == "table" and tostring(item.kind) .. "|" .. ns.AttemptKey(item) .. "|" .. ns.Norm(item.diff)
        if key and not met[key] then
          met[key] = true
          local row = Copy(item)
          row.y, row.k = nil, nil
          pool[#pool+1] = row
        end
      end
    end
  end
  if #pool == 0 then
    for _, item in ipairs(catalog.items) do
      if ns.InGame(item) then pool[#pool+1] = item end
    end
  end
  return pool
end

-- Is the row switched off? The sheet may name the boss in words the marks were not made with: then by the mount, as ImportOff has it.
local known
local function IsOff(off, item)
  local row = ns.AttemptKey(item)
  if off[row] or not next(off) then return off[row] or false end
  if not known then
    known = {}
    for _, own in ipairs(catalog.items) do known[ns.AttemptKey(own)] = true end
  end
  if known[row] or not item.id then return false end
  for _, own in ipairs(catalog.items) do
    if own.id == item.id and own.kind == item.kind and off[ns.AttemptKey(own)] then return true end
  end
  return false
end

local function AddExtra(key)
  local c = db.chars[key]
  if not c or ns.Match.FindCharacter(source, c) then return end
  local off, name = state.off[c.guid or key] or {}, c.name
  for _, ch in ipairs(source.chars) do
    if type(ch) == "table" and ch.name == name then name = key end   -- a namesake
  end
  local ch = { name = name, listKey = key, keys = { ns.Norm(key) }, items = {}, off = {}, extra = true }
  for _, item in ipairs(Pool()) do
    local dest = IsOff(off, item) and ch.off or ch.items
    dest[#dest+1] = item
  end
  source.chars[#source.chars+1] = ch
end

-- The companion's changes of the list, when they are newer than the ones made here.
local function ImportRoster()
  local marked = {}
  for _, rec in ipairs(db.kills) do
    if rec.kind == "plan" and rec.charKey then marked[rec.charKey] = math.max(marked[rec.charKey] or 0, tonumber(rec.time) or 0) end
  end
  for key, c in pairs(db.chars or {}) do
    if c.askFarm and not c.since then c.since = c.seen end   -- first seen by 3.2.3
    if state.skipped[key] == true and not c.listedAt then c.listed, c.listedAt = false, 1 end   -- unticked before 3.2.4
    local names, ch, full = { [ns.Norm(key)] = true }, ns.Match.FindCharacter(source, c), nil
    -- Match.FindCharacter accepts realm names with or without spaces.
    if c.name and c.realm then names[ns.Norm(c.name .. "-" .. c.realm:gsub(" ", ""))] = true end
    for _, k in ipairs(ch and type(ch.keys) == "table" and ch.keys or {}) do full = full or names[k] end
    if not full then names[ns.Norm(c.name)] = true end   -- else the short name there is a namesake
    for _, r in ipairs(type(source.roster) == "table" and source.roster or {}) do
      if type(r) == "table" and names[ns.Norm(r.name)] then
        local at, mine = tonumber(r.at) or 0, math.max(c.listedAt or 0, c.since or 0)
        -- Removed by a program that kept no dates: whoever has got marks here since is played.
        if at == 0 and not c.listedAt then mine = math.max(mine, marked[c.guid or key] or 0) end
        -- Roster.Wanted requires a strictly later tick to undo a removal.
        if at > mine or at == mine and (at == 0 or not r.listed) then
          c.listed, c.listedAt = r.listed and true or false, math.max(at, 1)
          state.skipped[key] = not c.listed or nil
        elseif not r.listed and c.listed == nil then
          c.listed, c.listedAt = true, mine   -- newer here: the program takes it back by this date
        end
      end
    end
  end
  for _, r in ipairs(type(source.roster) == "table" and source.roster or {}) do   -- characters of another account
    local key = type(r) == "table" and "sheet:" .. tostring(r.name)
    if key and r.listed and state.skipped[key] and (tonumber(r.at) or 0) > (state.sheetAt and state.sheetAt[key] or 0) then
      state.skipped[key] = nil
    end
  end
end

local function AddExtras()
  outside = {}
  for key, c in pairs(db.chars or {}) do
    if not ns.Match.FindCharacter(source, c) then
      state.extra = state.extra or {}
      state.extra[key] = source.born or 0
      if c.listed or c.listed == nil and c.since and source.autoAdd ~= false and state.skipped[key] ~= true then   -- "auto": left out without the program, not by the player
        if not ns.standalone then AddExtra(key) end
      else
        outside[key] = true
      end
    end
  end
end

function ns.SetListed(key, listed)
  if not key or ns.standalone and not db.chars[key] then return end
  state.skipped[key] = not listed or nil
  local c = db.chars[key]
  if c then
    c.listed, c.listedAt = listed and true or false, time()
  else
    state.sheetAt = state.sheetAt or {}
    state.sheetAt[key] = time()
  end
  outside[key] = nil
  ns.ListTouched()
  if listed and c and not ns.standalone and type(source) == "table" and type(source.chars) == "table" then AddExtra(key) end
  ns.rev = (ns.rev or 0) + 1   -- the program's list stays as it is, Remaining.lua leaves the character out
  ns.BuildStandalone()
  ns.UI.RosterChanged()
  ns.UI.Refresh()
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
  local chars = {}
  for _, c in ipairs(ns.ListCharacters()) do
    names[c.name] = (names[c.name] or 0) + 1
    if not state.skipped[c.key] then chars[#chars+1] = c end
  end
  for _, c in ipairs(chars) do
    local saved = db.chars[c.key]
    local key = saved.guid or c.key
    local ch = {name=names[c.name] > 1 and c.key or c.name, listKey=c.key,
                keys={ns.Norm(c.key), names[c.name] == 1 and ns.Norm(c.name) or nil}, items={}, off={}}
    local off = state.off[key] or {}
    for _, item in ipairs(catalog.items) do
      if ns.InGame(item) and not got[item.id] and (not item.faction or not saved.faction or saved.faction == item.faction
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
    if m.id then Seed(m, got[m.id]) end
    m.n = state.attempts[Counter(m)] or 0
    if ns.InGame(m) and not got[m.id] then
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
  ns.ListsAhead()
end

function ns.LocalPlan(key, rec, defer)
  if not state then return end
  state.off[key] = state.off[key] or {}
  for _, list in ipairs({ catalog.items, pool ~= catalog.items and pool or nil }) do   -- the sheet may name a boss in other words
    for _, item in ipairs(list) do
      if ns.IsNotFarmed({rec}, item) then
        local row = ns.AttemptKey(item)
        state.off[key][row] = not rec.farm or nil
        if list == pool then   -- and under the catalog's name, for the day the sheet has that one
          for _, own in ipairs(catalog.items) do
            if own.id == item.id and own.kind == item.kind and item.id then state.off[key][ns.AttemptKey(own)] = not rec.farm or nil end
          end
        end
        if ns.standalone then
          state.plans = state.plans or {}
          state.plans[key] = state.plans[key] or {}
          state.plans[key][row] = {time=rec.time, id=rec.id}
        end
      end
    end
  end
  if not defer then ns.BuildStandalone() end
end

function ns.LocalEdit(m, n, batch)
  if not m.id then return false end
  Fold(MountSheetSyncSheet)
  state.edited = state.edited or {}
  state.edited[Counter(m)] = time()   -- до 3.3.0 — просто true
  state.attempts[Counter(m)] = n
  for _, row in ipairs(MountSheetSyncSheet.mounts) do   -- a batch folds before every edit: from the old number it would take this one back
    if Counter(row) == Counter(m) then row.n = n end
  end
  if not batch then
    ns.BuildStandalone()
    ns.Changed()
  end
  return true
end

-- Our own count of a record that is already folded: by = 1 - one more mob in it (ns.AnotherMob), nil - the record is taken back, a manual
-- mark (Journal.Forget): the attempts it added go with it, unless the number was corrected later. In program mode our count lives on
-- while the question about the two numbers is open (Compare).
local updateComparison, onEdit, resolving
function ns.LocalShift(rec, by)
  if not ns.standalone and not (state and state.active and updateComparison and state.seen[rec.id]) then return end
  local alone, done = {seen={}, standalone=true}, {}
  local one = Copy(rec)
  if by then one.count = nil end
  local known = ns.Match.KnownIds(MountSheetSyncSheet)
  for _, m in ipairs(MountSheetSyncSheet.had or {}) do done[Counter(m)] = true end   -- a collected one never had it added (Theirs)
  for _, list in ipairs({ MountSheetSyncSheet.mounts or {}, not ns.standalone and catalog.mounts or nil }) do
    for _, m in ipairs(list) do
      local key = Counter(m)
      if not done[key] and state.attempts[key] then
        done[key] = true
        local edit = db.attemptEdits and db.attemptEdits[ns.AttemptKey(m)]
        local own = state.edited and tonumber(state.edited[key])
        if by or math.max(edit and tonumber(edit.time) or 0, own or 0) < rec.time then
          local n = ns.CountNow(setmetatable({n=0}, {__index=m}), alone, {one}, known)
          if n > 0 then
            state.attempts[key] = math.max(0, state.attempts[key] + (by and n or -n))
            if ns.standalone then m.n = state.attempts[key] end
          end
        end
      end
    end
  end
  if by and not ns.standalone then updateComparison() end   -- the numbers of the open question
end

function ns.CountSet(m, n)
  if resolving or not (state and state.active) or not m.id then return end
  state.attempts[Counter(m)] = n
  if onEdit then onEdit(m) end
end
function ns.FoldLocal(rec)
  if ns.standalone then
    Fold(MountSheetSyncSheet)
  elseif state and state.active and updateComparison and rec.kind ~= "attempts" then
    updateComparison()
  end
end

-- Has the companion counted this record (or a mark made by it)?
local function Counted(rec)
  if source.seen then return rec.id ~= nil and source.seen[rec.id] end
  return (rec.time or 0) <= (source.generated or 0)
end

-- SyncEngine ignores records older than 60 days, and "Clear log" may have taken the record away. Reissue only a
-- still-different plan for a character and row actually present in the returning sheet.
local function RestorePlans()
  local logged = {}
  for _, rec in ipairs(db.kills) do if rec.id then logged[rec.id] = true end end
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
              local expired = time() - plan.time > 60 * 86400 or plan.id and not logged[plan.id] and not Counted(plan)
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

-- Our own numbers with the kills of the log they do not have yet: also those made in program mode while its list was not there.
-- outsideOnly - of the mounts the sheet does not have, nobody else counts them.
local function FoldOurs(outsideOnly)
  local data = {standalone=true, seen=state.seen, mounts={}, known=source.known}
  for _, m in ipairs(not outsideOnly and source.mounts or {}) do
    local n = state.attempts[Counter(m)]
    if n then
      local row = Copy(m)
      row.n = n
      data.mounts[#data.mounts+1] = row
    end
  end
  -- A mount the sheet does not have: its kill becomes "seen" here too, so it has to be counted here.
  local listed = {}
  Each(source, function(m) listed[Counter(m)] = true end)
  for _, m in ipairs(catalog.mounts) do
    if m.id and ns.InGame(m) and not listed[Counter(m)] then
      local row = Copy(m)
      row.n = state.attempts[Counter(m)] or 0
      data.mounts[#data.mounts+1] = row
    end
  end
  Fold(data)
end

-- The program's numbers with the kills it has not counted yet become ours. What the sheet does not have goes on from our own number.
-- Of a collected mount the number stays - it is the attempt that gave it - unless the player has corrected it and the sheet does not know yet.
local function Theirs(m)
  local kills = db.kills
  for _, had in ipairs(source.had or {}) do
    if had == m then kills = {} end
  end
  return ns.CountNow(m, source, kills, ns.Match.KnownIds(source))
end

local function Baseline()
  FoldOurs(true)   -- the whole log is "seen" after it
  Each(source, function(m) state.attempts[Counter(m)] = Theirs(m) end)
end

local function Compare()
  FoldOurs()
  local diff = {}
  Each(source, function(m)
    local ours = state.attempts[Counter(m)]
    local theirs = Theirs(m)
    if ours and ours ~= theirs then
      diff[#diff+1] = {row=m, ours=ours, theirs=theirs}
    end
  end)
  ns.differences = diff
  if #diff == 0 then state.active = false return end
  local skin, L = ns.Skin, ns.L
  local frame = skin.Panel(UIParent)
  frame:SetFrameStrata("DIALOG")
  frame:SetPoint("CENTER")
  frame:EnableMouse(true)
  local function Label(font, y, height)
    local label = frame:CreateFontString(nil, "OVERLAY", font)
    label:SetPoint("TOP", 0, y)
    label:SetSize(650, height)
    return label
  end
  Label("GameFontNormalLarge", -12, 24):SetText(L.compare_title)
  Label("MSSFontBody", -38, 40):SetText(L.compare_help)
  local more = frame:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  more:SetPoint("BOTTOM", 0, 52)
  local rows = {}
  local function Refresh()
    if #diff == 0 then
      state.active = false
      frame:Hide()
      return
    end
    frame:SetSize(680, 155 + math.min(#diff, 8) * 55)
    more:SetText(#diff > 8 and string.format(L.compare_more, #diff - 8) or "")
    for i, row in ipairs(rows) do
      local d = diff[i]
      row:SetShown(d ~= nil)
      if d then
        row.label:SetText(string.format(ns.L.compare_counts, #diff,
          ns.Shown(d.row, "mount") or d.row.mount, d.ours, d.theirs))
      end
    end
  end
  -- Keep both counts current if the player postpones the decision and keeps playing.
  updateComparison = function()
    FoldOurs()
    for _, d in ipairs(diff) do
      d.ours = state.attempts[Counter(d.row)]
      d.theirs = Theirs(d.row)
    end
    Refresh()
  end
  function ns.ResolveCount(localValue, index)
    index = index or 1
    local d = diff[index]
    resolving = true
    local sent = d and (not localValue or ns.SetAttempts(d.row, d.ours))
    resolving = false
    if not sent then return end
    state.attempts[Counter(d.row)] = localValue and d.ours or d.theirs
    table.remove(diff, index)
    Refresh()
  end
  -- The number was set in the game (the "Attempts" tab, Rarity) while the question is open: that is the answer.
  onEdit = function(m)
    for i = #diff, 1, -1 do
      if Counter(diff[i].row) == Counter(m) then table.remove(diff, i) end
    end
    Refresh()
  end
  function ns.ResolveAll(localValue)
    for i = #diff, 1, -1 do ns.ResolveCount(localValue, i) end
  end
  function ns.DeferCounts() frame:Hide() end
  for i, title in ipairs({L.compare_addon, L.compare_sheet, L.compare_later}) do
    local button = skin.Button(frame, 210, 30)
    button:SetPoint("BOTTOM", (i-2)*220, 14)
    button:SetText(title)
    button:SetScript("OnClick", function()
      if i == 3 then ns.DeferCounts() else ns.ResolveAll(i == 1) end
    end)
  end
  for i = 1, math.min(8, #diff) do
    local row = CreateFrame("Frame", nil, frame)
    rows[i] = row
    row:SetSize(650, 54)
    row:SetPoint("TOPLEFT", 15, -80 - (i-1)*55)
    row.label = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    row.label:SetSize(340, 52)
    row.label:SetPoint("LEFT")
    for j, title in ipairs({ns.L.mode_local, ns.L.mode_program}) do
      local button = skin.Button(row, 150, 26)
      button:SetPoint("RIGHT", (j-2)*155, 0)
      button:SetText(title)
      button:SetScript("OnClick", function() ns.ResolveCount(j == 1, i) end)
    end
  end
  Refresh()
  frame:Show()
end

-- Whose list each character of the sheet is. Namesakes of two realms may share one short name there: the list belongs to the
-- one named with the realm, else to the character that is played, else to the first realm - as the window has it.
local function Owners()
  local order, player, owned, out = {}, ns.GetPlayer(), {}, {}
  for key, c in pairs(db.chars or {}) do
    local ch = type(c) == "table" and ns.Match.FindCharacter(source, c)
    if ch then
      local id, realm, rank = c.guid or key, tostring(c.realm or ""), 3
      if id == player.key then rank = 2 end
      for _, k in ipairs(type(ch.keys) == "table" and ch.keys or {}) do
        if k == ns.Norm(c.name .. "-" .. realm) or k == ns.Norm(c.name .. "-" .. realm:gsub(" ", "")) then rank = 1 end
      end
      order[#order + 1] = { ch = ch, id = id, rank = rank, realm = realm }
    end
  end
  table.sort(order, function(a, b)
    if a.rank ~= b.rank then return a.rank < b.rank end
    if a.realm ~= b.realm then return a.realm < b.realm end
    return tostring(a.id) < tostring(b.id)
  end)
  for _, o in ipairs(order) do
    if not owned[o.ch] then owned[o.ch], out[o.id] = true, o.ch end
  end
  return out
end

-- "Not farming" as the companion's list has it, then the marks of the log it has not seen yet. Kept in program mode too: an
-- update of the addon empties SheetData.lua, and without the companion running nothing else knows these marks (3.2.3).
local function ImportOff(valid)
  if valid then
    if not known then
      known = {}
      for _, item in ipairs(catalog.items) do known[ns.AttemptKey(item)] = true end
    end
    local owners = Owners()
    for key, c in pairs(db.chars or {}) do
      local ch = owners[c.guid or key]
      if ch then
        local off = {}
        for _, item in ipairs(ch.off or {}) do
          local row = ns.AttemptKey(item)
          off[row] = true
          if not known[row] and item.id then   -- an old sheet may name the boss in other words
            for _, own in ipairs(catalog.items) do
              if own.id == item.id and own.kind == item.kind then off[ns.AttemptKey(own)] = true end
            end
          end
        end
        state.off[c.guid or key] = off
      end
    end
  end
  for _, rec in ipairs(db.kills) do
    if rec.kind == "plan" and rec.charKey then
      local counted
      if valid then counted = Counted(rec) else counted = state.offKept and state.seen[rec.id] end
      if not counted then
        ns.LocalPlan(rec.charKey, rec, true)
        -- The list may be newer than the mark and still not have it: the companion was started while the game was running and
        -- had not written the mark to the disk yet. Without this the old marks were shown until the second /reload.
        if valid and not ns.standalone then
          ns.MarkPlan(rec.charKey, rec, math.max(tonumber(rec.time) or 0, tonumber(source.generated) or 0))
        end
      end
    end
  end
  if valid then state.offKept = true end
end

-- The companion was removed together with its data and installed again: its table is made anew (born, program 2.10.6), and
-- every row is farmed there. An empty list alone does not say so - all the marks may have been taken off in the table by hand.
-- So a table made after the last list the addon has seen gets the marks from the addon, each character once it is in there.
local function NewTable()
  return state.listTime ~= nil and (tonumber(source.born) or 0) > state.listTime
end
local function SendOff()
  if NewTable() then
    state.sendOff, state.sendTo = {}, source.born
    for id, off in pairs(state.off) do
      if next(off) then state.sendOff[id] = true end
    end
  end
  state.listTime = math.max(tonumber(source.generated) or 0, state.listTime or 0)
  if state.sendTo ~= source.born then state.sendOff = nil end   -- another table is open now: its own ticks are right
  local owners, sent = Owners(), 0
  for key, born in pairs(state.extra or {}) do   -- was not in this table, now it is, with every row farmed
    local c = db.chars[key]
    local id = c and (c.guid or key)
    if not c then
      state.extra[key] = nil
    elseif owners[id] then
      state.extra[key] = nil
      if born == (source.born or 0) and next(state.off[id] or {}) then
        state.sendOff, state.sendTo = state.sendOff or {}, source.born
        state.sendOff[id] = true
      end
    end
  end
  if not state.sendOff then return end
  for key, c in pairs(db.chars or {}) do
    local id = c.guid or key
    local ch = state.sendOff[id] and owners[id]
    if ch then
      local off = Copy(state.off[id] or {})
      for _, item in ipairs(ch.items or {}) do
        local row = ns.AttemptKey(item)
        if IsOff(off, item) and ns.AddPlan(item, "row", false, {name=c.name, realm=c.realm, key=id}, true) then
          off[row], sent = nil, sent + 1
          if state.plans and state.plans[id] then state.plans[id][row] = nil end
        end
      end
      state.sendOff[id] = nil
    end
  end
  if not next(state.sendOff) then state.sendOff = nil end
  if sent > 0 then ns.Print(string.format(ns.L.plan_sent, sent)) end
end

function ns.StartMode()
  ns.ListTouched()
  updateComparison, onEdit = nil, nil
  started = started or GetTime()
  db = ns.GetDB()
  db.mode = db.mode or "auto"
  source = MountSheetSyncSheet
  if type(source) == "table" and source.standalone then source = ns.programSheet end
  ns.programSheet = source
  state = db.standalone or {attempts={}, off={}, seen={}}
  db.standalone = state
  state.skipped = state.skipped or {}
  for key, at in pairs(state.edited or {}) do
    if at == true then state.edited[key] = time() end   -- up to 3.2.4 without the time: corrected after all that is in the log
  end
  local valid = type(source) == "table" and type(source.chars) == "table"
  pool, outside = nil, {}
  if valid then
    for i = #source.chars, 1, -1 do
      if type(source.chars[i]) == "table" and source.chars[i].extra then table.remove(source.chars, i) end
    end
    ImportRoster()
  end
  if valid then state.hadProgram = true end
  local fresh = valid and (ns.ProgramState() == "online" or
    (tonumber(source.generated) or 0) >= (ns.WeekEnd() or time()) - WEEK)
  ns.standalone = db.mode == "local" or (db.mode == "auto" and not fresh)
  if ns.standalone then
    if pendingCharacter then ns.OnNewCharacter(pendingCharacter) end
  end
  pendingCharacter = nil
  if not ns.standalone then
    if valid then SendOff() end
    if valid and state.active then
      RestorePlans()
      Compare()
    end
    if valid and not state.active then
      -- Keep the baseline even when removing the companion also removes SheetData.lua.
      Baseline()
    end
    if valid then
      ImportOff(true)
      AddExtras()
    end
    return
  end
  if valid and not state.active then
    Baseline()
  end
  local entering = not state.active
  state.importEdits = entering and not valid or nil
  state.active = true
  if entering or valid and not state.offKept then ImportOff(valid and not NewTable()) end
  if valid then AddExtras() end
  ns.BuildStandalone()
end

function ns.ModeText()
  return ns.standalone and ns.L.mode_local or ns.L.mode_program
end

function ns.ModeDetails()
  local folded = 0
  for _, rec in ipairs(db.kills) do
    if state.seen[rec.id] then folded = folded + 1 end
  end
  local text = string.format(ns.L.mode_folded, folded)
  if db.mode == "auto" then text = ns.L.mode_reason .. " " .. text end
  return text
end
