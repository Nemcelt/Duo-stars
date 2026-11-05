-- Tier badges: in Alt mode, every building of tier 2 and above shows its tier
-- number in its top-left corner (a dark plate ringed with the tier colour).
-- The buildings and their tiers come from the mod-data "duo-stars-tiers"
-- (prototypes/tiers/generator.lua).
--
-- storage.tier_badges: unit_number -> render object id

local badges = {}

local tiers_cache

local function tiers()
  if not tiers_cache then
    local list = prototypes.mod_data["duo-stars-tiers"]
    tiers_cache = list and list.data or {}
  end
  return tiers_cache
end

-- Rolling stock turns with the track: its badge sits on its centre.
local CENTRED = {locomotive = true, ["cargo-wagon"] = true, ["fluid-wagon"] = true, ["artillery-wagon"] = true}

local function add(entity)
  if not (entity and entity.valid and entity.unit_number) then return end
  local tier = tiers()[entity.name]
  if not tier then return end
  storage.tier_badges = storage.tier_badges or {}
  local known = storage.tier_badges[entity.unit_number]
  if known then
    local object = rendering.get_object_by_id(known)
    if object and object.valid then return end
  end
  local box = entity.selection_box
  local side = math.min(box.right_bottom.x - box.left_top.x, box.right_bottom.y - box.left_top.y)
  local scale = math.min(0.45, 0.12 * side + 0.06)  -- the sprite is 2 tiles wide at scale 1
  local offset = {0, 0}
  if not CENTRED[entity.type] then
    local inset = scale + 0.15
    offset = {box.left_top.x - entity.position.x + inset, box.left_top.y - entity.position.y + inset}
  end
  local object = rendering.draw_sprite{
    sprite = "duo-stars-tier-badge-" .. tier,
    target = {entity = entity, offset = offset},
    surface = entity.surface,
    x_scale = scale, y_scale = scale,
    only_in_alt_mode = true,
    render_layer = "entity-info-icon-above",
  }
  storage.tier_badges[entity.unit_number] = object.id
end

local function on_built(event)
  add(event.entity or event.destination)
end

badges.events = {
  [defines.events.on_built_entity] = on_built,
  [defines.events.on_robot_built_entity] = on_built,
  [defines.events.on_space_platform_built_entity] = on_built,
  [defines.events.script_raised_built] = on_built,
  [defines.events.script_raised_revive] = on_built,
  [defines.events.on_entity_cloned] = on_built,
}

-- Draws the missing badges on every surface, and forgets the badges of
-- buildings that are gone (their render objects went with them).
function badges.rescan()
  local known = storage.tier_badges or {}
  for unit_number, id in pairs(known) do
    local object = rendering.get_object_by_id(id)
    if not (object and object.valid) then known[unit_number] = nil end
  end
  storage.tier_badges = known
  local names = {}
  for name in pairs(tiers()) do
    if prototypes.entity[name] then table.insert(names, name) end
  end
  if #names == 0 then return end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered{name = names}) do add(entity) end
  end
end

function badges.on_init() badges.rescan() end
function badges.on_configuration_changed() badges.rescan() end

return badges
