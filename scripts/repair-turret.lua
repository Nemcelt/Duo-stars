-- Repair turret: every second, repairs damaged buildings of its force in its
-- construction area, the most damaged first, using repair packs: its own
-- first, then those of any turret or roboport it is linked to.
-- Higher tiers heal more and reach more buildings at once.

local repair_turret = {}

local PREFIX = "duo-stars-repair-turret-"
local HEAL_PER_TIER = 15 -- health per second and per target

local function register(entity)
  if entity and entity.valid and string.sub(entity.name, 1, #PREFIX) == PREFIX then
    storage.repair_turrets = storage.repair_turrets or {}
    storage.repair_turrets[entity.unit_number] = entity
  end
end

local function pack_in(entity)
  local inventory = entity.get_inventory(defines.inventory.roboport_material)
  if not inventory then return nil end
  for i = 1, #inventory do
    local stack = inventory[i]
    if stack.valid_for_read and stack.type == "repair-tool" then return stack end
  end
end

--- A repair pack for the turret: its own, else one of its network, starting
--- with the turret or roboport that gave the last one.
local function find_pack(turret, scan)
  local own = pack_in(turret)
  if own then return own end
  local cell = turret.logistic_cell
  local network = cell and cell.valid and cell.logistic_network
  if not (network and network.valid) then return nil end
  local donor = scan.donor
  if donor and donor.valid then
    local donor_cell = donor.logistic_cell
    local donor_network = donor_cell and donor_cell.logistic_network
    local pack = donor_network and donor_network.network_id == network.network_id and pack_in(donor)
    if pack then return pack end
  end
  scan.donor = nil
  for _, other in pairs(network.cells) do
    local owner = other.owner
    if owner and owner.valid and owner.type == "roboport" and owner ~= turret then
      local pack = pack_in(owner)
      if pack then
        scan.donor = owner
        return pack
      end
    end
  end
end

-- The area is a square, as the game draws it. It is far too large to read whole
-- every second, so it is swept cell by cell: a full sweep takes 5 to 7 seconds.
-- The damaged buildings found are kept in a list until they are whole again,
-- and the last cell where one was found is read again every second.
local CELL = 20
local FOUND_MAX = 60

local function cells_per_step(tier)
  return 3 + 2 * tier
end

local function scan_cell(turret, scan, index, radius)
  local side = math.ceil(2 * radius / CELL)
  local left = turret.position.x - radius + (index % side) * CELL
  local top = turret.position.y - radius + math.floor(index / side) * CELL
  local right = math.min(left + CELL, turret.position.x + radius)
  local bottom = math.min(top + CELL, turret.position.y + radius)
  local hurt = false
  for _, entity in pairs(turret.surface.find_entities_filtered{area = {{left, top}, {right, bottom}}, force = turret.force}) do
    local unit = entity.unit_number
    if unit and entity ~= turret and entity.type ~= "character" and entity.health and entity.health < entity.max_health then
      hurt = true
      if not scan.found[unit] and table_size(scan.found) < FOUND_MAX then scan.found[unit] = entity end
    end
  end
  return hurt
end

local function sweep(turret, scan, tier, radius)
  local side = math.ceil(2 * radius / CELL)
  local count = side * side
  if scan.hot and not (scan.hot < count and scan_cell(turret, scan, scan.hot, radius)) then scan.hot = nil end
  for _ = 1, math.min(cells_per_step(tier), count) do
    scan.cell = (scan.cell + 1) % count
    if scan.cell ~= scan.hot and scan_cell(turret, scan, scan.cell, radius) then scan.hot = scan.cell end
  end
end

--- The most damaged building of the list still in the area, not in `done`.
local function worst(turret, scan, radius, done)
  local best, best_unit, best_share
  for unit, entity in pairs(scan.found) do
    local share = entity.valid and entity.health and entity.surface == turret.surface and entity.health / entity.max_health or 1
    if share >= 1 or math.abs(entity.position.x - turret.position.x) > radius + 1
       or math.abs(entity.position.y - turret.position.y) > radius + 1 then
      scan.found[unit] = nil
    elseif not done[unit] and (not best_share or share < best_share) then
      best, best_unit, best_share = entity, unit, share
    end
  end
  return best, best_unit
end

local function repair(turret)
  if turret.energy <= 0 then return end

  local tier = tonumber(string.sub(turret.name, #PREFIX + 1)) or 1
  local radius = turret.logistic_cell and turret.logistic_cell.construction_radius or 50
  local heal = HEAL_PER_TIER * tier

  storage.repair_scans = storage.repair_scans or {}
  local scan = storage.repair_scans[turret.unit_number]
  if not scan then
    scan = {cell = -1, found = {}}
    storage.repair_scans[turret.unit_number] = scan
  end
  sweep(turret, scan, tier, radius)

  local done = {}
  for _ = 1, tier + 1 do
    local target, unit = worst(turret, scan, radius, done)
    if not target then break end
    local pack = find_pack(turret, scan)
    if not pack then break end
    done[unit] = true
    local amount = math.min(heal, target.max_health - target.health)
    target.health = target.health + amount
    pack.drain_durability(amount)
    -- The beam leaves from the emitter on top of the tower.
    turret.surface.create_entity{name = "duo-stars-repair-beam", position = turret.position,
      source = turret, source_offset = {0, -3.36}, target = target, duration = 40}
  end
end

local function on_built(event)
  register(event.entity or event.destination)
end

repair_turret.events = {
  [defines.events.on_built_entity] = on_built,
  [defines.events.on_robot_built_entity] = on_built,
  [defines.events.on_space_platform_built_entity] = on_built,
  [defines.events.script_raised_built] = on_built,
  [defines.events.script_raised_revive] = on_built,
  [defines.events.on_entity_cloned] = on_built,
}

-- Build events are not raised in every case (map editor, entities created
-- while a game starts), so all surfaces are also scanned once a minute.
function repair_turret.rescan()
  local names = {}
  for name in pairs(prototypes.get_entity_filtered{{filter = "type", type = "roboport"}}) do
    if string.sub(name, 1, #PREFIX) == PREFIX then table.insert(names, name) end
  end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered{name = names}) do register(entity) end
  end
end

-- Each turret works once a second; they take turns, a sixth of them every
-- 10 ticks, so many turrets never work on the same tick.
repair_turret.on_nth_tick = {
  [10] = function(event)
    if event.tick % 3600 == 60 or not storage.repair_turrets then repair_turret.rescan() end
    local turn = event.tick / 10 % 6
    for unit_number, turret in pairs(storage.repair_turrets or {}) do
      if not turret.valid then
        storage.repair_turrets[unit_number] = nil
        if storage.repair_scans then storage.repair_scans[unit_number] = nil end
      elseif unit_number % 6 == turn then
        repair(turret)
      end
    end
  end,
}

return repair_turret
