-- Nauvis projects (docs/NAUVIS.md, part D): big buildings placed once, on
-- Nauvis only, and fed stage by stage. Balance: lib/projects.lua. Runtime:
-- scripts/projects.lua.
--
-- Per project <p> (rail-network, planetary-rampart, orbital-springboard,
-- computing-center, duo-lighthouse):
--   item, recipe and building duo-stars-<p>    a 7x7 assembling machine with
--       its own crafting category, no modules, no beacons
--   recipes duo-stars-<p>-stage-<k>            one per stage; each craft makes
--       a hidden work item that the script takes (crafts per stage in the table)
--   research duo-stars-<p>                     unlocks the building and its stages;
--       tells the bonus beforehand (description, and a line among its effects)
--   research duo-stars-<p>-bonus               "scripted": completed by the script
--       when the last stage is done; its effects are the project's bonus
--   sprites duo-stars-<p>-stage-<k>            what the building looks like at
--       each stage (k = 1..4, drawn over the building by the script; stage 0,
--       the empty site, is the building's own sprite)
-- Graphics: tools/models/projects.py (python tools/models/make.py).

local graphics = require("lib.graphics")
local projects = require("lib.projects")

local SIZE = 7
-- Sprite frames, as frame() in tools/models/projects.py: the 7x7 ground,
-- the height above its back edge, and 3 tiles of shadow on the right.
local HEIGHT = {["duo-lighthouse"] = 6.5}
local DEFAULT_HEIGHT = 4.5

local function frame(name)
  local height = HEIGHT[name] or DEFAULT_HEIGHT
  local top, bottom = -SIZE / 2 - height, SIZE / 2 + 0.25
  local left, right = -SIZE / 2 - 0.25, SIZE / 2 + 2.75
  return {width = math.floor((right - left) * 64 + 0.5), height = math.floor((bottom - top) * 64 + 0.5),
    shift = {(left + right) / 2, (top + bottom) / 2}}
end

-- Placed on Nauvis only: its pressure (1000) and no satellite, as the survey
-- probes (prototypes/survey-probes.lua).
local ON_NAUVIS = {
  {property = "pressure", min = 1000, max = 1000},
  {property = "duo-stars-satellite", min = 0, max = 0},
}

local function stage_layers(name, stage)
  local key = name .. "-stage-" .. stage
  local f = frame(name)
  local function layer(suffix, extra)
    local l = {filename = graphics.path("entity/" .. key .. "/" .. key .. suffix .. ".png"),
      width = f.width, height = f.height, shift = f.shift, scale = 0.5}
    for k, v in pairs(extra or {}) do l[k] = v end
    return l
  end
  return {layers = {
    layer("-shadow", {draw_as_shadow = true}),
    layer(""),
    layer("-glow", {draw_as_glow = true, blend_mode = "additive"}),
  }}
end

local function ingredients(list)
  local out = {}
  for _, entry in pairs(list) do table.insert(out, {type = "item", name = entry[1], amount = entry[2]}) end
  return out
end

data:extend({
  {type = "item-subgroup", name = "duo-stars-projects", group = "production", order = "z-ds"},
  {
    type = "item",
    name = projects.WORK,
    icons = graphics.icon("duo-stars-rail-network"),
    hidden = true,
    hidden_in_factoriopedia = true,
    subgroup = "duo-stars-projects",
    order = "z",
    stack_size = 1000,
  },
})

for index, name in pairs(projects.ORDER) do
  local project = projects.LIST[name]
  local entity_name = projects.entity(name)
  local category = projects.category(name)
  local stage_count = #project.stages

  local machine = table.deepcopy(data.raw["assembling-machine"]["assembling-machine-2"])
  local half = SIZE / 2
  machine.name = entity_name
  machine.icon = nil
  machine.icons = graphics.icon(entity_name)
  machine.localised_name = {"entity-name." .. entity_name}  -- not the copied machine's
  local bonus_text = {"duo-stars-project.bonus-" .. name}
  machine.localised_description = {"entity-description.duo-stars-project", {"entity-description." .. entity_name}, tostring(stage_count), bonus_text}
  machine.minable = {mining_time = 2, result = entity_name}
  machine.placeable_by = nil
  machine.fast_replaceable_group = nil
  machine.next_upgrade = nil
  machine.collision_box = {{-half + 0.3, -half + 0.3}, {half - 0.3, half - 0.3}}
  machine.selection_box = {{-half, -half}, {half, half}}
  machine.max_health = 5000
  machine.heating_energy = nil
  machine.crafting_categories = {category}
  machine.crafting_speed = 1
  machine.energy_source = {type = "electric", usage_priority = "secondary-input", emissions_per_minute = {pollution = 2}}
  machine.energy_usage = "500kW"
  machine.module_slots = 0
  machine.allowed_effects = {}
  machine.effect_receiver = {uses_module_effects = false, uses_beacon_effects = false, uses_surface_effects = false}
  machine.fluid_boxes = nil
  machine.fluid_boxes_off_when_no_fluid_recipe = nil
  machine.circuit_connector = nil
  machine.circuit_wire_max_distance = nil
  machine.surface_conditions = ON_NAUVIS
  machine.corpse = "big-remnants"
  machine.show_recipe_icon = false
  machine.graphics_set = {animation = stage_layers(name, 0)}
  machine.graphics_set_flipped = nil
  machine.working_sound = nil
  machine.icon_draw_specification = {scale = 2}
  machine.flags = {"placeable-player", "player-creation", "not-upgradable"}

  local unlock_effects = {
    {type = "unlock-recipe", recipe = entity_name},
    -- Does nothing by itself: shows what the finished project will give.
    {type = "nothing", use_icon_overlay_constant = false,
      icons = {{icon = graphics.path("icons/families/" .. project.preview .. ".png"), icon_size = 64}},
      effect_description = {"duo-stars-effect.project-preview", bonus_text}},
  }
  local prototypes_out = {
    machine,
    {type = "recipe-category", name = category},
    {
      type = "item",
      name = entity_name,
      icons = graphics.icon(entity_name),
      localised_description = table.deepcopy(machine.localised_description),
      subgroup = "duo-stars-projects",
      order = string.format("a-%02d", index),
      place_result = entity_name,
      stack_size = 1,
      weight = 1000000, -- one per rocket (it only goes on Nauvis anyway)
    },
    {
      type = "recipe",
      name = entity_name,
      enabled = false,
      energy_required = 30,
      ingredients = ingredients(project.building),
      results = {{type = "item", name = entity_name, amount = 1}},
    },
  }

  for stage, spec in ipairs(project.stages) do
    local recipe = projects.stage_recipe(name, stage)
    table.insert(prototypes_out, {
      type = "recipe",
      name = recipe,
      localised_name = {"recipe-name.duo-stars-project-stage", {"entity-name." .. entity_name}, tostring(stage), tostring(stage_count)},
      localised_description = {"recipe-description.duo-stars-project-stage", tostring(spec.crafts)},
      icons = graphics.icon(entity_name .. "-stage-" .. stage),
      categories = {category},
      subgroup = "duo-stars-projects",
      order = string.format("b-%02d-%d", index, stage),
      enabled = false,
      hide_from_player_crafting = true,
      allow_decomposition = false,
      allow_productivity = false,
      auto_recycle = false,
      energy_required = spec.time,
      ingredients = ingredients(spec.ingredients),
      results = {{type = "item", name = projects.WORK, amount = 1}},
    })
    table.insert(unlock_effects, {type = "unlock-recipe", recipe = recipe})
    -- What the building looks like once this stage is done.
    local sprite = stage_layers(name, stage)
    sprite.type = "sprite"
    sprite.name = entity_name .. "-stage-" .. stage
    table.insert(prototypes_out, sprite)
  end

  local unit_ingredients = {}
  for _, pack in pairs(project.unlock.packs) do table.insert(unit_ingredients, {pack, 1}) end
  local picture = {{icon = graphics.path("technology/" .. entity_name .. ".png"), icon_size = 256}}
  table.insert(prototypes_out, {
    type = "technology",
    name = projects.unlock(name),
    localised_name = {"technology-name.duo-stars-project", {"entity-name." .. entity_name}},
    localised_description = {"technology-description.duo-stars-project", {"entity-description." .. entity_name}, tostring(stage_count), bonus_text},
    icons = picture,
    prerequisites = project.unlock.prerequisites,
    unit = {count = project.unlock.count, time = project.unlock.time, ingredients = unit_ingredients},
    effects = unlock_effects,
  })
  table.insert(prototypes_out, {
    type = "technology",
    name = projects.bonus(name),
    localised_name = {"technology-name.duo-stars-project-bonus", {"entity-name." .. entity_name}},
    localised_description = {"technology-description.duo-stars-project-bonus", {"entity-name." .. entity_name}},
    icons = picture,
    prerequisites = {projects.unlock(name)},
    research_trigger = {type = "scripted",
      trigger_description = {"technology-description.duo-stars-project-trigger", {"entity-name." .. entity_name}, tostring(stage_count)}},
    effects = table.deepcopy(project.bonus),
  })
  data:extend(prototypes_out)
end
