-- Planet add-ons (docs/ADDONS.md): a planet mod that depends on Duo Stars
-- declares itself with DuoStars.register_world{...} in its data stage, and
-- Duo Stars applies every declaration in data-final-fixes. Duo Stars never
-- names an add-on: everything it knows about one comes from its declaration.
--
-- The registry lives in the global DuoStars table, shared by every mod's
-- data stage.

local worlds = {}

DuoStars = DuoStars or {}
DuoStars.worlds = DuoStars.worlds or {}

-- Journey steps an add-on may name. Each step is the set of technologies that
-- make it; a world visited "after" a step needs them all, and a gate that
-- "opens" a step is added to each of them. Only this table changes when Duo
-- Stars moves a step.
worlds.STEPS = {
  nauvis = {"space-platform-thruster"},
  lumen = {"duo-stars-lumen-survey"},
  ["inner-planets"] = {"planet-discovery-vulcanus", "planet-discovery-fulgora", "planet-discovery-gleba",
    "duo-stars-cendre-discovery", "duo-stars-ion-discovery", "duo-stars-muta-discovery"},
  ["inner-satellites"] = {"duo-stars-cendre-survey", "duo-stars-ion-survey", "duo-stars-muta-survey"},
  aquilo = {"planet-discovery-aquilo", "duo-stars-givre-discovery"},
  edge = {"promethium-science-pack"},
}

local KNOWN_FIELDS = {name = true, start = true, visits = true, keys = true, local_only = true,
                      forbidden = true, variants = true, tiers = true}

-- Fields of one building line in `tiers`.
local KNOWN_LINE_FIELDS = {chain = true, type = true, size = true, stats = true, id = true, group = true,
                           label = true, min_science = true, science = true,
                           trade = true}

--- Declare a planet add-on. See docs/ADDONS.md for the fields.
function DuoStars.register_world(def)
  assert(type(def) == "table" and type(def.name) == "string", "DuoStars.register_world: a name is required")
  for field in pairs(def) do
    assert(KNOWN_FIELDS[field], "DuoStars.register_world(" .. def.name .. "): unknown field '" .. tostring(field) .. "'")
  end
  for _, other in pairs(DuoStars.worlds) do
    assert(other.name ~= def.name, "DuoStars.register_world: " .. def.name .. " is declared twice")
  end
  table.insert(DuoStars.worlds, def)
end

--- Name of the hidden surface property that is 1 on the world, 0 elsewhere.
function worlds.property(name)
  return "duo-stars-world-" .. name
end

local function fail(world, message)
  error("Duo Stars, planet add-on " .. world.name .. ": " .. message)
end

local function technology(world, name)
  local tech = data.raw.technology[name]
  if not tech then fail(world, "technology '" .. name .. "' does not exist") end
  return tech
end

local function step(world, key)
  local techs = worlds.STEPS[key]
  if not techs then fail(world, "unknown journey step '" .. tostring(key) .. "'") end
  local list = {}
  for _, name in pairs(techs) do
    -- a step may name a technology another mod removed; skip it quietly
    if data.raw.technology[name] then table.insert(list, name) end
  end
  return list
end

local function add_prerequisite(tech, name)
  tech.prerequisites = tech.prerequisites or {}
  for _, p in pairs(tech.prerequisites) do if p == name then return end end
  table.insert(tech.prerequisites, name)
end

local function add_condition(prototype, condition)
  prototype.surface_conditions = prototype.surface_conditions or {}
  table.insert(prototype.surface_conditions, condition)
end

local function is_entity(prototype)
  return prototype.collision_box ~= nil or prototype.selection_box ~= nil
end

-- every entity prototype with this name (entities live in one table per type)
local function entities_named(name)
  local found = {}
  for _, prototypes in pairs(data.raw) do
    local p = prototypes[name]
    if p and is_entity(p) then table.insert(found, p) end
  end
  return found
end

-- type of the entity an item places, if any
local function placed_entity_type(item_name)
  for _, kind in pairs({"item", "item-with-entity-data"}) do
    local item = data.raw[kind] and data.raw[kind][item_name]
    if item and item.place_result then
      for _, entity in pairs(entities_named(item.place_result)) do return entity.type end
    end
  end
end

-- Size class of a building from its footprint: 2 tiles or less is small,
-- 3 is medium, 4 and more is large (like Duo Stars' own lines).
local function size_class(entity)
  local box = entity.selection_box or entity.collision_box
  local function corner(c) return c[1] or c.x, c[2] or c.y end
  local x1, y1 = corner(box[1] or box.left_top)
  local x2, y2 = corner(box[2] or box.right_bottom)
  local width = math.floor(math.max(x2 - x1, y2 - y1) + 0.5)
  if width <= 2 then return "small" end
  if width == 3 then return "medium" end
  return "large"
end

-- Building lines of the world (`tiers`): checked and turned into lines that
-- prototypes/tiers/generator.lua generates like Duo Stars' own.
local function world_lines(world)
  local config = require("prototypes.tiers.config")
  local stats = require("prototypes.tiers.stats")
  local generator = require("prototypes.tiers.generator")

  -- names already taken: Duo Stars' own lines and groups, and other worlds' lines
  DuoStars.tier_line_ids = DuoStars.tier_line_ids or {}
  local taken = DuoStars.tier_line_ids
  for _, line in pairs(require("prototypes.tiers.lines")) do
    taken[line.id] = taken[line.id] or "Duo Stars"
    taken[line.group] = taken[line.group] or "Duo Stars"
  end
  for _, line in pairs(DuoStars.added_lines) do
    taken[line.id] = taken[line.id] or "another add-on"
    taken[line.group] = taken[line.group] or "another add-on"
  end

  local lines = {}
  for index, def in pairs(world.tiers or {}) do
    local where = "tiers[" .. tostring(index) .. "]"
    if type(def) ~= "table" then fail(world, where .. " must be a table") end
    for field in pairs(def) do
      if not KNOWN_LINE_FIELDS[field] then fail(world, where .. ": unknown field '" .. tostring(field) .. "'") end
    end
    local chain = def.chain
    if type(chain) ~= "table" or #chain == 0 then fail(world, where .. ": 'chain' must list at least one building") end
    if #chain >= config.max_tier then fail(world, where .. ": the chain already has every tier") end

    -- every building of the chain exists, all of the same type
    local kind = def.type
    local entities = {}
    for _, name in ipairs(chain) do
      local found = entities_named(name)
      if kind then
        local entity = data.raw[kind] and data.raw[kind][name]
        if not entity then fail(world, where .. ": no " .. kind .. " named '" .. tostring(name) .. "'") end
        found = {entity}
      end
      if #found == 0 then fail(world, where .. ": building '" .. tostring(name) .. "' does not exist") end
      if #found > 1 then fail(world, where .. ": several buildings are named '" .. name .. "', give its 'type'") end
      kind = found[1].type
      table.insert(entities, found[1])
    end

    local id = def.id or chain[1]
    local group = def.group or id
    if taken[id] then fail(world, where .. ": line '" .. id .. "' is already declared by " .. taken[id]) end
    if group ~= id and taken[group] and taken[group] ~= world.name then
      fail(world, where .. ": group '" .. group .. "' is already used by " .. taken[group])
    end
    taken[id] = world.name
    taken[group] = world.name
    for tier = #chain + 1, config.max_tier do
      local name = "duo-stars-" .. id .. "-" .. tier
      if data.raw[kind][name] or data.raw.recipe[name] then fail(world, where .. ": '" .. name .. "' already exists") end
    end
    for tier = 1, config.max_tier do
      if data.raw.technology[generator.technology_name(group, tier)] then
        fail(world, where .. ": technology '" .. generator.technology_name(group, tier) .. "' already exists")
      end
    end

    local size = def.size or size_class(entities[#entities])
    if not config.size_class[size] then fail(world, where .. ": unknown size '" .. tostring(size) .. "'") end

    local rule = def.stats or stats.default_rule[kind]
    local apply_stats
    if type(rule) == "function" then
      apply_stats = rule
    elseif stats.rules[rule] then
      local named = stats.rules[rule]
      local length = #chain
      apply_stats = function(proto, base, tier, source) named(proto, source, tier, length) end
    else
      fail(world, where .. ": unknown stats '" .. tostring(rule) .. "' (crafting, mining, research, health or a function)")
    end

    local science_tier
    if def.science ~= nil then
      if type(def.science) ~= "table" then fail(world, where .. ": 'science' must list a science tier per building tier") end
      for tier = #chain + 1, config.max_tier do
        if not config.science[def.science[tier]] then
          fail(world, where .. ": science[" .. tier .. "] must be a science tier from 1 to " .. config.max_tier)
        end
      end
      local science = def.science
      science_tier = function(tier) return science[tier] end
    end
    if def.min_science ~= nil and not config.science[def.min_science] then
      fail(world, where .. ": 'min_science' must be a science tier from 1 to " .. config.max_tier)
    end
    if def.trade ~= nil and not config.trade_parts[def.trade] then
      local names = {}
      for name in pairs(config.trade_parts) do table.insert(names, '"' .. name .. '"') end
      table.sort(names)
      fail(world, where .. ": 'trade' must be one of " .. table.concat(names, ", "))
    end

    -- the upgrade planner replaces buildings of the same fast-replace group
    local footprint = size_class(entities[1])
    local same_size = true
    for _, entity in pairs(entities) do
      if size_class(entity) ~= footprint then same_size = false end
    end
    if same_size then
      for _, entity in pairs(entities) do entity.fast_replaceable_group = entity.fast_replaceable_group or chain[1] end
    end

    local first = entities[1]
    table.insert(lines, {
      id = id, group = group, type = kind, size = size, chain = table.deepcopy(chain),
      label = def.label or first.localised_name or {"entity-name." .. first.name},
      min_science = def.min_science, science_tier = science_tier,
      stats = apply_stats,
      -- add-on graphics have no paint files in Duo Stars: a soft tier tint
      paint = "tint",
      trade = def.trade,
    })
  end
  return lines
end

-- Recycling recipes for prototypes made after the recycler mod made its own
-- (in its data-updates).
local function add_recycling(recipes)
  if not mods["recycler"] then return end
  local ok, recycling = pcall(require, "__recycler__.recycling")
  if not ok or type(recycling) ~= "table" or not recycling.generate_recycling_recipe then return end
  for _, name in pairs(recipes) do
    if data.raw.recipe[name] then recycling.generate_recycling_recipe(data.raw.recipe[name]) end
  end
end

local function apply(world)
  local property = worlds.property(world.name)
  local here = {property = property, min = 1}
  local elsewhere = {property = property, max = 0}

  -- hidden, but recipe and building tooltips still list it: name it after the planet
  data:extend({{type = "surface-property", name = property, default_value = 0, hidden = true,
                localised_name = {"surface-property-name.duo-stars-world", {"space-location-name." .. world.name}},
                localised_unit_key = "surface-property-unit.duo-stars-world"}})
  local planet = data.raw.planet[world.name]
  if not planet then fail(world, "no planet named '" .. world.name .. "'") end
  planet.surface_properties = planet.surface_properties or {}
  planet.surface_properties[property] = 1

  -- planet-only recipes and entities
  local local_recipes = {}
  local only = world.local_only or {}
  for _, name in pairs(only.recipes or {}) do
    local recipe = data.raw.recipe[name]
    if not recipe then fail(world, "local recipe '" .. name .. "' does not exist") end
    add_condition(recipe, here)
    local_recipes[name] = true
  end
  for _, name in pairs(only.entities or {}) do
    local found = entities_named(name)
    if #found == 0 then fail(world, "local entity '" .. name .. "' does not exist") end
    for _, entity in pairs(found) do add_condition(entity, here) end
  end

  -- local variants of shared items: planet-only, unlocked with the original
  for _, variant in pairs(world.variants or {}) do
    local recipe = data.raw.recipe[variant.recipe]
    if not recipe then fail(world, "variant recipe '" .. tostring(variant.recipe) .. "' does not exist") end
    add_condition(recipe, here)
    local_recipes[variant.recipe] = true
    for _, tech in pairs(data.raw.technology) do
      for _, effect in pairs(tech.effects or {}) do
        if effect.type == "unlock-recipe" and effect.recipe == variant.of then
          table.insert(tech.effects, {type = "unlock-recipe", recipe = variant.recipe})
          break
        end
      end
    end
  end

  -- tiers 2 to 6 of the planet's own buildings, after `local_only`: a
  -- generated tier copies its building, surface conditions included, and its
  -- recipe is planet-only when the building's own recipe is
  local lines = world_lines(world)
  if #lines > 0 then
    local created = require("prototypes.tiers.generator").generate(lines)
    for _, line in pairs(lines) do
      local planet_only = false
      for _, name in pairs(line.chain) do
        if local_recipes[name] then planet_only = true end
      end
      for tier = #line.chain + 1, 6 do
        local recipe = data.raw.recipe["duo-stars-" .. line.id .. "-" .. tier]
        if planet_only and recipe then
          add_condition(recipe, here)
          local_recipes[recipe.name] = true
        end
      end
    end
    add_recycling(created)
  end

  -- recipes that cannot be crafted on the planet
  local forbidden = world.forbidden or {}
  local banned = {}
  for _, name in pairs(forbidden.recipes or {}) do banned[name] = true end
  local banned_types = {}
  for _, t in pairs(forbidden.entity_types or {}) do banned_types[t] = true end
  for name, recipe in pairs(data.raw.recipe) do
    if not local_recipes[name] then
      local ban = banned[name]
      if not ban and next(banned_types) and recipe.results then
        for _, result in pairs(recipe.results) do
          if (result.type or "item") == "item" then
            local placed = placed_entity_type(result.name)
            if placed and banned_types[placed] then ban = true break end
          end
        end
      end
      if ban then add_condition(recipe, elsewhere) end
    end
  end

  -- gates: the world comes after a step, and its gate opens the next one
  for _, visit in pairs(world.visits or {}) do
    if visit.after then
      local discovery = technology(world, visit.discovery or ("planet-discovery-" .. world.name))
      for _, name in pairs(step(world, visit.after)) do add_prerequisite(discovery, name) end
    end
    if visit.gate then
      technology(world, visit.gate)
      local opened = step(world, visit.opens)
      if #opened == 0 then fail(world, "step '" .. tostring(visit.opens) .. "' has no technology left") end
      for _, name in pairs(opened) do add_prerequisite(data.raw.technology[name], visit.gate) end
    end
  end

  -- keys: an item made on the planet goes into a Duo Stars recipe
  for _, key in pairs(world.keys or {}) do
    local recipe = data.raw.recipe[key.into]
    if not recipe then fail(world, "key target recipe '" .. tostring(key.into) .. "' does not exist") end
    if not data.raw.item[key.item] then fail(world, "key item '" .. tostring(key.item) .. "' does not exist") end
    recipe.ingredients = recipe.ingredients or {}
    table.insert(recipe.ingredients, {type = "item", name = key.item, amount = key.amount or 1})
  end
end

--- Apply every declaration (Duo Stars' data-final-fixes, before costs are scaled).
--- Several worlds may be starting planets (twin starts, one per player): the
--- add-ons that declare them decide at runtime who lands where.
function worlds.apply_all()
  for _, world in pairs(DuoStars.worlds) do
    local gated = false
    for _, visit in pairs(world.visits or {}) do if visit.gate then gated = true end end
    if not gated and not (world.keys and #world.keys > 0) then
      fail(world, "an installed planet must be required: declare a gate (visits) or a key (keys)")
    end
    if world.start ~= nil and type(world.start) ~= "boolean" then fail(world, "'start' must be true or false") end
    apply(world)
  end
end

--- Names of the declared starting planets, in declaration order.
function worlds.starts()
  local list = {}
  for _, world in pairs(DuoStars.worlds) do
    if world.start then table.insert(list, world.name) end
  end
  return list
end

return worlds
