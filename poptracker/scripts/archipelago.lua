local last_index = -1
local known = {}       -- checks that were already made when we connected
local live = false     -- the client tells which room the game is in
local shown = nil

local function key(name)
  return string.format(name, Archipelago.TeamNumber or 0, Archipelago.PlayerNumber)
end

local function set_section(code, available)
  local section = Tracker:FindObjectForCode(code)
  if section then
    section.AvailableChestCount = available and section.ChestCount or 0
    if Highlight and section.Highlight ~= nil then section.Highlight = Highlight.None end
  end
end

-- Switches only when the place changes, so you can look at another map until you move on.
local function show_tabs(tabs)
  if not tabs or tabs[#tabs] == shown then return end
  shown = tabs[#tabs]
  if Tracker:FindObjectForCode("follow").Active then
    for _, tab in ipairs(tabs) do Tracker:UiHint("ActivateTab", tab) end
  end
end

local function on_clear(slot_data)
  last_index, known, live, shown = -1, {}, false, nil
  for _, code in pairs(ITEM_CODES) do
    local item = Tracker:FindObjectForCode(code)
    if item.Type == "consumable" then item.AcquiredCount = 0 else item.Active = false end
  end
  Tracker:FindObjectForCode("worlds").CurrentStage = 0
  for _, code in pairs(LOCATION_CODES) do set_section(code, true) end
  for _, id in ipairs(Archipelago.CheckedLocations or {}) do known[id] = true end

  slot_data = slot_data or {}
  Tracker:FindObjectForCode("goal").CurrentStage = (slot_data["goal"] or 7) - 3
  Tracker:FindObjectForCode("opt_each").Active = (slot_data["crystal_checks"] or 1) == 1
  local shop = slot_data["shop_checks"]
  Tracker:FindObjectForCode("opt_shop").Active = shop == nil or shop == true or shop == 1

  if Archipelago.PlayerNumber and Archipelago.PlayerNumber > -1 then
    local keys = { key("goblin_sword_room_%d_%d"), key("_read_hints_%d_%d") }
    Archipelago:SetNotify(keys)
    Archipelago:Get(keys)
  end
end

local function on_item(index, item_id)
  if index <= last_index then return end
  last_index = index
  if item_id == 1 then
    local worlds = Tracker:FindObjectForCode("worlds")
    worlds.CurrentStage = math.min(worlds.CurrentStage + 1, 5)
    return
  end
  local item = ITEM_CODES[item_id] and Tracker:FindObjectForCode(ITEM_CODES[item_id])
  if not item then return end
  if item.Type == "consumable" then item.AcquiredCount = item.AcquiredCount + 1 else item.Active = true end
end

local function on_location(id)
  if LOCATION_CODES[id] then set_section(LOCATION_CODES[id], false) end
  if live or known[id] then return end
  -- Without a client that tells the room, a new check still shows where the game is.
  local world, stage = id // 1000, id % 1000 // 10
  if id >= 10000 then show_tabs({ "Shop" })
  elseif stage <= 16 then show_tabs({ "World " .. world, world .. "-" .. stage })
  elseif id % 1000 ~= 999 then show_tabs({ "Overview" }) end
end

local function show_hints(hints)
  if not Highlight or type(hints) ~= "table" then return end
  local looks = { [0] = Highlight.Unspecified, [10] = Highlight.NoPriority, [20] = Highlight.Avoid,
                  [30] = Highlight.Priority, [40] = Highlight.None }
  for _, hint in ipairs(hints) do
    if hint.finding_player == Archipelago.PlayerNumber and LOCATION_CODES[hint.location] then
      local section = Tracker:FindObjectForCode(LOCATION_CODES[hint.location])
      if section then section.Highlight = hint.found and Highlight.None or looks[hint.status] or Highlight.Unspecified end
    end
  end
end

local function on_storage(name, value)
  if name == key("goblin_sword_room_%d_%d") then
    if type(value) == "number" then
      live = value >= 0
      show_tabs(ROOM_TABS[math.floor(value)])
    end
  elseif name == key("_read_hints_%d_%d") then
    show_hints(value)
  end
end

Archipelago:AddClearHandler("goblin sword clear", on_clear)
Archipelago:AddItemHandler("goblin sword item", on_item)
Archipelago:AddLocationHandler("goblin sword location", on_location)
Archipelago:AddRetrievedHandler("goblin sword retrieved", on_storage)
Archipelago:AddSetReplyHandler("goblin sword set reply", on_storage)
