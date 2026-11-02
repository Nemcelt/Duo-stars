-- Repair turret: every second, repairs damaged buildings of its force within
-- its construction radius, using the repair packs in its material slot.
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

local function find_pack(turret)
  local inventory = turret.get_inventory(defines.inventory.roboport_material)
  if not inventory then return nil end
  for i = 1, #inventory do
    local stack = inventory[i]
    if stack.valid_for_read and stack.type == "repair-tool" then return stack end
  end
end

local function repair(turret)
  if turret.energy <= 0 then return end
  local pack = find_pack(turret)
  if not pack then return end

  local tier = tonumber(string.sub(turret.name, #PREFIX + 1)) or 1
  local radius = turret.logistic_cell and turret.logistic_cell.construction_radius or 20
  local heal = HEAL_PER_TIER * tier
  local budget = tier + 1

  local candidates = turret.surface.find_entities_filtered{position = turret.position, radius = radius, force = turret.force}
  for _, target in pairs(candidates) do
    if budget <= 0 or not pack.valid_for_read then break end
    if target.valid and target ~= turret and target.health and target.type ~= "character" then
      local missing = target.max_health - target.health
      if missing > 0 then
        local amount = math.min(heal, missing)
        target.health = target.health + amount
        pack.drain_durability(amount)
        -- The beam leaves from the emitter on top of the tower.
        turret.surface.create_entity{name = "duo-stars-repair-beam", position = turret.position,
          source = turret, source_offset = {0, -3.36}, target = target, duration = 40}
        budget = budget - 1
      end
    end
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

repair_turret.on_nth_tick = {
  [60] = function(event)
    if event.tick % 3600 == 60 or not storage.repair_turrets then repair_turret.rescan() end
    for unit_number, turret in pairs(storage.repair_turrets or {}) do
      if turret.valid then repair(turret) else storage.repair_turrets[unit_number] = nil end
    end
  end,
}

return repair_turret
