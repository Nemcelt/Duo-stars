-- Nauvis projects (docs/NAUVIS.md, part D; balance in lib/projects.lua).
--
-- A project building is an assembling machine with its own crafting
-- category. The script sets the recipe of the current stage and locks it;
-- each craft puts a hidden work item in the output, which the script takes
-- (every second) and counts. Once a stage has its crafts, the next stage's
-- recipe is set and the building's sprite shows one more part (a sprite drawn
-- over the building, stage 0 being the building's own sprite). After the
-- last stage, the project's "scripted" bonus research is completed: its
-- effects then work for the whole force on every planet.
--
-- Progress belongs to the force, not to the building: a destroyed or mined
-- building keeps its stages, and only one building per project and force can
-- stand at a time.
--
-- Scripted bonuses: Planetary rampart (walls, gates and turrets heal after
-- a few seconds without damage; an alert when Nauvis is attacked while no
-- player stands on it). Duo lighthouse: scripts/duo/actions.lua and distance.lua.
--
-- storage.projects:
--   progress   force index -> project name -> {stage = k, crafts = n, done = bool}
--   buildings  unit number -> {entity, name, sprite = LuaRenderObject}
--   damaged    unit number -> {entity, tick}   (rampart self-repair)
--   alert      force index -> tick of the last "Nauvis attacked" alert
--   open       player index -> the project building whose window is open

local projects = require("lib.projects")

local module = {}

local PANEL = "duo_stars_project_panel"
local WIDTH = 300

local function root()
  storage.projects = storage.projects or {}
  local r = storage.projects
  r.progress = r.progress or {}
  r.buildings = r.buildings or {}
  r.damaged = r.damaged or {}
  r.alert = r.alert or {}
  r.open = r.open or {}
  return r
end

--- Progress of `name` for `force`.
function module.progress(force, name)
  local r = root()
  r.progress[force.index] = r.progress[force.index] or {}
  local list = r.progress[force.index]
  list[name] = list[name] or {stage = 1, crafts = 0, done = false}
  return list[name]
end

local function researched(force, technology)
  local t = force.technologies[technology]
  return t ~= nil and t.researched
end

--- True when `force` has finished the project `name` (its bonus research is done).
function module.finished(force, name)
  return researched(force, projects.bonus(name))
end

--- True when the building of `name` may stand on `surface` (its surface conditions).
function module.allowed(name, surface)
  local proto = prototypes.entity[projects.entity(name)]
  if not proto then return false end
  for _, condition in pairs(proto.surface_conditions or {}) do
    local value = surface.get_property(condition.property)
    if value < condition.min or value > condition.max then return false end
  end
  return true
end

---------------------------------------------------------------- stages

local function draw(record)
  local entity = record.entity
  if record.sprite and record.sprite.valid then record.sprite.destroy() end
  record.sprite = nil
  local progress = module.progress(entity.force, record.name)
  local shown = progress.done and #projects.LIST[record.name].stages or (progress.stage - 1)
  if shown < 1 then return end
  record.sprite = rendering.draw_sprite{
    sprite = projects.entity(record.name) .. "-stage-" .. shown,
    target = {entity = entity},
    surface = entity.surface,
    render_layer = "object",
  }
end

local function spill(entity, items)
  for _, item in pairs(items or {}) do
    local stack = {name = item.name, count = item.count, quality = item.quality}
    if stack.name and (stack.count or 0) > 0 then
      entity.surface.spill_item_stack{position = entity.position, stack = stack, enable_looted = true, allow_belts = false}
    end
  end
end

-- Sets the recipe of the current stage (none once done) and locks it.
local function set_stage_recipe(record)
  local entity = record.entity
  local progress = module.progress(entity.force, record.name)
  local wanted = not progress.done and projects.stage_recipe(record.name, progress.stage) or nil
  local current = entity.get_recipe()
  if (current and current.name) ~= wanted then
    local ok, returned = pcall(entity.set_recipe, wanted)
    if ok then spill(entity, returned) end
  end
  pcall(function() entity.recipe_locked = true end)
end

local function refresh_building(record)
  set_stage_recipe(record)
  draw(record)
end

local function buildings_of(force, name)
  local list = {}
  for _, record in pairs(root().buildings) do
    if record.entity.valid and record.entity.force == force and (not name or record.name == name) then
      table.insert(list, record)
    end
  end
  return list
end

local function play(force, path)
  if not helpers.is_valid_sound_path(path) then return end
  for _, player in pairs(force.connected_players) do player.play_sound{path = path} end
end

local function complete(force, name)
  local progress = module.progress(force, name)
  progress.done = true
  local technology = force.technologies[projects.bonus(name)]
  if technology and not technology.researched then technology.researched = true end
  force.print({"duo-stars-project.finished", {"entity-name." .. projects.entity(name)},
    {"duo-stars-project.bonus-" .. name}})
  play(force, "utility/research_completed")
end

-- Takes the work items out of a building and moves the stages on.
local function collect(record)
  local entity = record.entity
  local force = entity.force
  local progress = module.progress(force, record.name)
  local output = entity.get_output_inventory()
  local items = output and output.get_item_count(projects.WORK) or 0
  if items > 0 then output.remove{name = projects.WORK, count = items} end
  if progress.done then
    if entity.get_recipe() then set_stage_recipe(record) end
    return
  end
  local stages = projects.LIST[record.name].stages
  progress.crafts = progress.crafts + items
  local changed = false
  while not progress.done and progress.crafts >= stages[progress.stage].crafts do
    progress.crafts = progress.crafts - stages[progress.stage].crafts
    force.print({"duo-stars-project.stage-done", {"entity-name." .. projects.entity(record.name)}, progress.stage, #stages})
    if progress.stage >= #stages then
      progress.crafts = 0
      complete(force, record.name)
    else
      progress.stage = progress.stage + 1
      play(force, "utility/new_objective")
    end
    changed = true
  end
  if changed then
    refresh_building(record)
  else
    -- The player may not change the recipe; put it back if it was changed anyway.
    local recipe = entity.get_recipe()
    if (recipe and recipe.name) ~= projects.stage_recipe(record.name, progress.stage) then set_stage_recipe(record) end
  end
end

---------------------------------------------------------------- building

local function give_back(event, entity)
  local item = {name = entity.name, count = 1}
  local player = event.player_index and game.get_player(event.player_index)
  local robot = event.robot
  if player and player.can_insert(item) then
    player.insert(item)
  elseif robot and robot.valid then
    local cargo = robot.get_inventory(defines.inventory.robot_cargo)
    if not (cargo and cargo.insert(item) > 0) then
      entity.surface.spill_item_stack{position = entity.position, stack = item, enable_looted = true}
    end
  else
    entity.surface.spill_item_stack{position = entity.position, stack = item, enable_looted = true}
  end
end

local function refuse(event, entity, message)
  local player = event.player_index and game.get_player(event.player_index)
  if player then player.create_local_flying_text{text = message, create_at_cursor = true}
  else entity.force.print(message) end
  give_back(event, entity)
  entity.destroy()
end

local function on_built(event)
  local entity = event.entity or event.destination
  if not (entity and entity.valid) then return end
  local name = projects.of_entity(entity.name)
  if not name then return end
  local label = {"entity-name." .. entity.name}
  if not module.allowed(name, entity.surface) then
    refuse(event, entity, {"duo-stars-project.nauvis-only", label})
    return
  end
  for _, other in pairs(buildings_of(entity.force, name)) do
    if other.entity ~= entity then
      refuse(event, entity, {"duo-stars-project.only-one", label})
      return
    end
  end
  local record = {entity = entity, name = name}
  root().buildings[entity.unit_number] = record
  refresh_building(record)
end

---------------------------------------------------------------- panel

local function stage_flow(parent, name, progress)
  local stages = projects.LIST[name].stages
  local row = parent.add{type = "flow", direction = "horizontal"}
  row.style.horizontal_spacing = 4
  for k = 1, #stages do
    local done = progress.done or k < progress.stage
    local button = row.add{type = "sprite-button", sprite = "recipe/" .. projects.stage_recipe(name, k),
      style = done and "slot_button" or (k == progress.stage and "yellow_slot_button" or "slot_button"),
      tooltip = {"duo-stars-project.stage-tooltip", k, #stages, stages[k].crafts}}
    button.enabled = done or k == progress.stage
    button.ignored_by_interaction = false
  end
end

local function build_panel(player, entity)
  local relative = player.gui.relative
  if relative[PANEL] then relative[PANEL].destroy() end
  local name = projects.of_entity(entity.name)
  if not name then return end
  local stages = projects.LIST[name].stages
  local progress = module.progress(entity.force, name)
  local frame = relative.add{
    type = "frame", name = PANEL, direction = "vertical", caption = {"duo-stars-project.title"},
    anchor = {gui = defines.relative_gui_type.assembling_machine_gui, position = defines.relative_gui_position.left,
      names = {entity.name}},
  }
  frame.style.width = WIDTH
  local inside = frame.add{type = "frame", style = "inside_shallow_frame_with_padding", direction = "vertical"}
  inside.style.horizontally_stretchable = true
  inside.style.vertical_spacing = 8
  local title = inside.add{type = "label", style = "duo_stars_mission_goal_label", caption = {"entity-name." .. entity.name}}
  title.style.single_line = false
  stage_flow(inside, name, progress)
  if progress.done then
    inside.add{type = "label", style = "duo_stars_mission_reward_label", caption = {"duo-stars-project.complete"}}
  else
    local spec = stages[progress.stage]
    inside.add{type = "label", style = "caption_label",
      caption = {"duo-stars-project.stage", progress.stage, #stages}}
    local bar_row = inside.add{type = "flow", direction = "horizontal"}
    bar_row.style.vertical_align = "center"
    bar_row.style.horizontal_spacing = 8
    local bar = bar_row.add{type = "progressbar", style = "duo_stars_mission_goal_bar",
      value = math.min(1, progress.crafts / spec.crafts)}
    bar.style.width = WIDTH - 110
    bar_row.add{type = "label", style = "duo_stars_mission_reward_label",
      caption = {"duo-stars-project.orders", progress.crafts, spec.crafts}}
    local hint = inside.add{type = "label", style = "duo_stars_mission_text_label", caption = {"duo-stars-project.hint"}}
    hint.style.maximal_width = WIDTH - 40
  end
  local reward = inside.add{type = "frame", style = "duo_stars_mission_reward_frame", direction = "vertical"}
  reward.style.horizontally_stretchable = true
  reward.add{type = "label", style = "caption_label",
    caption = progress.done and {"duo-stars-project.bonus-active"} or {"duo-stars-project.bonus-title"}}
  local text = reward.add{type = "label", style = "duo_stars_mission_text_label", caption = {"duo-stars-project.bonus-" .. name}}
  text.style.maximal_width = WIDTH - 50
end

local function close_panel(player)
  if player.gui.relative[PANEL] then player.gui.relative[PANEL].destroy() end
  root().open[player.index] = nil
end

local function refresh_panels()
  for index, entity in pairs(root().open) do
    local player = game.get_player(index)
    if player and player.connected and entity.valid and player.opened == entity then
      build_panel(player, entity)
    elseif player then
      close_panel(player)
    else
      root().open[index] = nil
    end
  end
end

---------------------------------------------------------------- rampart

local RAMPART = projects.RAMPART
local REPAIRED = {}
for _, kind in pairs(RAMPART.types) do REPAIRED[kind] = true end

local function someone_on(force, surface)
  for _, player in pairs(force.connected_players) do
    if (player.physical_surface or player.surface) == surface then return true end
  end
  return false
end

local function on_damaged(event)
  local entity = event.entity
  if not (entity and entity.valid and entity.unit_number) then return end
  local force = entity.force
  if not module.finished(force, "planetary-rampart") then return end
  if REPAIRED[entity.type] then
    root().damaged[entity.unit_number] = {entity = entity, tick = game.tick}
  end
  -- Alert: Nauvis attacked by enemies while none of its players stands there.
  local surface = entity.surface
  if surface.name ~= "nauvis" then return end
  if not (event.force and event.force.name == "enemy") then return end
  local r = root()
  if game.tick < (r.alert[force.index] or -math.huge) + RAMPART.alert_seconds * 60 then return end
  if someone_on(force, surface) then return end
  r.alert[force.index] = game.tick
  local p = entity.position
  force.print({"duo-stars-project.alert", string.format("[gps=%d,%d,%s]", math.floor(p.x), math.floor(p.y), surface.name),
    {"entity-name." .. entity.name}})
  play(force, "utility/alert_destroyed")
end

local function repair_tick()
  local damaged = root().damaged
  local delay = RAMPART.delay * 60
  for unit, entry in pairs(damaged) do
    local entity = entry.entity
    if not (entity.valid and entity.health) then
      damaged[unit] = nil
    elseif game.tick >= entry.tick + delay then
      local max = entity.max_health
      entity.health = math.min(max, entity.health + max * RAMPART.heal_share)
      if entity.health >= max then damaged[unit] = nil end
    end
  end
end

---------------------------------------------------------------- events

local function tick()
  local r = root()
  for unit, record in pairs(r.buildings) do
    if record.entity.valid then collect(record) else r.buildings[unit] = nil end
  end
  repair_tick()
  refresh_panels()
end

local built_events = {
  defines.events.on_built_entity, defines.events.on_robot_built_entity, defines.events.on_space_platform_built_entity,
  defines.events.script_raised_built, defines.events.script_raised_revive, defines.events.on_entity_cloned,
}

module.events = {
  [defines.events.on_gui_opened] = function(event)
    local entity = event.entity
    if not (entity and entity.valid and projects.of_entity(entity.name)) then return end
    local player = game.get_player(event.player_index)
    root().open[player.index] = entity
    build_panel(player, entity)
  end,
  [defines.events.on_gui_closed] = function(event)
    if event.entity and event.entity.valid and projects.of_entity(event.entity.name) then
      close_panel(game.get_player(event.player_index))
    end
  end,
  [defines.events.on_entity_damaged] = on_damaged,
  [defines.events.on_research_finished] = function(event)
    -- A bonus research finished another way (editor, console) ends the project too.
    local research = event.research
    for _, name in pairs(projects.ORDER) do
      if research.name == projects.bonus(name) then
        local progress = module.progress(research.force, name)
        if not progress.done then
          progress.done = true
          for _, record in pairs(buildings_of(research.force, name)) do refresh_building(record) end
        end
      end
    end
  end,
}
for _, event in pairs(built_events) do module.events[event] = on_built end

local damage_filters = {}
for _, kind in pairs(RAMPART.types) do table.insert(damage_filters, {filter = "type", type = kind}) end
-- The alert also hears outposts and machines being hit.
for _, kind in pairs({"mining-drill", "train-stop", "electric-pole", "assembling-machine", "furnace", "lab", "radar",
  "roboport", "rocket-silo", "reactor", "boiler", "generator", "solar-panel", "accumulator", "storage-tank"}) do
  table.insert(damage_filters, {filter = "type", type = kind})
end
-- No filters on the build events: they would apply to every module listening
-- to them (lib/events.lua combines filters).
module.event_filters = {[defines.events.on_entity_damaged] = damage_filters}

module.on_nth_tick = {[60] = tick}

-- Buildings placed before the script knew them (an older save): find them again.
function module.on_configuration_changed()
  local r = root()
  local names = {}
  for _, name in pairs(projects.ORDER) do
    if prototypes.entity[projects.entity(name)] then table.insert(names, projects.entity(name)) end
  end
  if #names == 0 then return end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered{name = names}) do
      if not r.buildings[entity.unit_number] then
        r.buildings[entity.unit_number] = {entity = entity, name = projects.of_entity(entity.name)}
      end
    end
  end
  for _, record in pairs(r.buildings) do
    if record.entity.valid then refresh_building(record) end
  end
end

function module.on_init()
  root()
end

---------------------------------------------------------------- tools/selftest

--- Runs the stage collection now (as the once-a-second tick does).
function module.update()
  tick()
end

--- {stage, crafts, needed, done, buildings} of `name` for `force` (a name or index).
function module.state(force, name)
  if type(force) ~= "table" then force = game.forces[force] end
  local progress = module.progress(force, name)
  local stage = projects.LIST[name].stages[progress.stage]
  return {stage = progress.stage, crafts = progress.crafts, done = progress.done,
    needed = not progress.done and stage and stage.crafts or 0, buildings = #buildings_of(force, name)}
end

return module
