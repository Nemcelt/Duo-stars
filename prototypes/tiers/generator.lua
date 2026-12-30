-- Generates the missing tiers of building lines: entity, item, recipe,
-- upgrade chain and one technology per group and tier: a technology never
-- unlocks two tiers of a building (owner's rule), it only changes its packs.
--
-- generator.generate(lines) is called twice with the same rules: in data.lua
-- for Duo Stars' own lines (prototypes/tiers/lines.lua), and in
-- data-final-fixes for the lines that planet add-ons declare (lib/worlds.lua).
--
-- Optional line fields used by add-on lines:
--   label  localised name of the line (default {"duo-stars-line.<id>"})
--   paint  "tint": a soft tier tint on the sprites and icons, for graphics
--          whose paint files Duo Stars does not make (default: paint files)
--   trade  trade part of each tier (config.trade_parts): "mechanics",
--          "fluids", "electric", "heat" or "defense"; nil for none
--   generic  "frame" or "board": the only generic part a line without a trade
--          takes (default: both)
--   min_science  science tier whose packs its researches cost at least (a tier
--          never costs lower packs than the vanilla building it starts from);
--          science_tier(tier) gives them tier by tier instead
--   generic_amount  frames or boards of one building (default: by size)
--   materials  own materials, {[tier] = {{name, amount, "fluid" or nil}...}}, in
--          place of the frame, board and trade part; not scaled by size. A
--          tier left out takes the usual ones
--   follows  function(tier) -> recipe whose research must come first (loaders:
--          the belt of their tier)
--   tiers  highest tier of the line (default 6); 1 keeps only the vanilla
--          building, which still gets its remodelled look

local config = require("prototypes.tiers.config")
local graphics = require("lib.graphics")
local looks = require("prototypes.looks.init")

local generator = {}

local function tier_name(line, tier)
  return line.chain[tier] or ("duo-stars-" .. line.id .. "-" .. tier)
end

local function line_label(line)
  return line.label or {"duo-stars-line." .. line.id}
end

local function find_item(name)
  for _, item_type in pairs({"item", "item-with-entity-data", "rail-planner", "armor"}) do
    if data.raw[item_type] and data.raw[item_type][name] then return data.raw[item_type][name] end
  end
end

-- Rocket capacity of the line's items: a rocket lifts 1000 kg.
local function set_weight(item, line, tier)
  if item and line.rocket_capacity then item.weight = 1000000 / line.rocket_capacity[tier] end
end

-- Generic parts a line takes: {"frame"}, {"board"}, both or none (config.lua).
local function generic_parts(line)
  if line.generic then return {line.generic} end
  if not line.trade then return {"frame", "board"} end
  if line.size == "small" then return {} end
  return {config.trade_generic[line.trade]}
end

local function make_recipe(line, tier, name)
  local size = config.size_class[line.size]
  local ingredients = {}
  local fluid = false
  local function add(item, amount, kind)
    table.insert(ingredients, {type = kind or "item", name = item, amount = amount})
    fluid = fluid or kind == "fluid"
  end
  if tier > 1 then add(tier_name(line, tier - 1), 1) end
  local own = line.materials and line.materials[tier]
  if own then
    for _, material in ipairs(own) do add(material[1], material[2], material[3]) end
  elseif tier >= 2 then
    if line.trade and not config.trade_parts[line.trade] then
      error("Duo Stars: line '" .. line.id .. "' has an unknown trade '" .. tostring(line.trade) .. "'")
    end
    for _, kind in ipairs(generic_parts(line)) do
      local material = config.materials[tier][kind]
      add(material[1], line.generic_amount or math.ceil(material[2] * size.amount))
    end
    local part = line.trade and config.trade_parts[line.trade][tier]
    if part then add(part[1], math.ceil(part[2] * size.amount)) end
  end
  return {
    type = "recipe",
    name = name,
    enabled = false,
    energy_required = size.time,
    categories = fluid and {"crafting-with-fluid"} or nil,
    ingredients = ingredients,
    results = {{type = "item", name = name, amount = 1}},
  }
end

local function make_item(line, tier, name, source_entity, icons)
  local source_item = find_item(line.chain[#line.chain] or "")
  return {
    type = (source_item and source_item.type == "item-with-entity-data") and "item-with-entity-data" or "item",
    name = name,
    localised_name = {"duo-stars.tier-name", line_label(line), tostring(tier)},
    icons = icons,
    subgroup = source_item and source_item.subgroup or "belt",
    order = (source_item and source_item.order or "z") .. "-ds" .. tier,
    place_result = name,
    stack_size = source_item and source_item.stack_size or 50,
    weight = source_item and source_item.weight,
  }
end

--- Generates the tiers of `lines` and their technologies. Returns the names
--- of the recipes it created.
function generator.generate(lines)
  -- Technology effects collected while generating: techs[group][tier].
  local techs = {}
  -- Extra prerequisites per technology: extra[group][tier] = {tech = true}.
  local extra = {}
  -- Science tier of the packs of each technology: packs_tier[group][tier].
  local packs_tier = {}
  -- Line that gives each technology its icon: icon_line[group][tier].
  local icon_line = {}
  local created = {}

  -- Which technology unlocks each recipe.
  local unlocked_by = {}
  for tech_name, technology in pairs(data.raw.technology) do
    for _, effect in pairs(technology.effects or {}) do
      if effect.type == "unlock-recipe" then unlocked_by[effect.recipe] = tech_name end
    end
  end

  -- Registers the recipe in its technology, which also requires the
  -- technologies that unlock each ingredient.
  local function add_unlock(group, science_tier, recipe, tier, line)
    for _, by_group in pairs({techs, extra, packs_tier, icon_line}) do by_group[group] = by_group[group] or {} end
    icon_line[group][tier] = icon_line[group][tier] or line
    packs_tier[group][tier] = math.max(packs_tier[group][tier] or 1, science_tier)
    techs[group][tier] = techs[group][tier] or {}
    table.insert(techs[group][tier], {type = "unlock-recipe", recipe = recipe.name})
    table.insert(created, recipe.name)

    extra[group][tier] = extra[group][tier] or {}
    for _, ingredient in pairs(recipe.ingredients) do
      local required_tech = unlocked_by[ingredient.name]
      if required_tech then extra[group][tier][required_tech] = true end
    end
    local followed = line.follows and unlocked_by[line.follows(tier)]
    if followed then extra[group][tier][followed] = true end
  end

  for _, line in pairs(lines) do
    local entities = data.raw[line.type]
    local base = entities and entities[line.chain[1] or line.source]
    if not base then
      log("Duo Stars: line '" .. line.id .. "' skipped, base prototype missing")
      goto continue
    end

    for tier = 1, 6 do
      if tier > (line.tiers or 6) then break end
      if line.chain[tier] then
        -- Some lines also change their vanilla tiers (belt speed).
        if line.chain_stats and entities[line.chain[tier]] then
          line.chain_stats(entities[line.chain[tier]], tier)
        end
        set_weight(find_item(line.chain[tier]), line, tier)
        -- Every tier is named like tier 1 with its number ("Transport belt 2"),
        -- the vanilla ones too (fast, express, turbo...).
        if tier >= 2 and entities[line.chain[tier]] then
          local name = {"duo-stars.tier-name", line_label(line), tostring(tier)}
          entities[line.chain[tier]].localised_name = name
          local item = find_item(line.chain[tier])
          if item then item.localised_name = name end
        end
        -- A remodelled family (prototypes/looks) also redraws the vanilla tiers.
        if entities[line.chain[tier]] and looks.apply(line.id, entities[line.chain[tier]], tier) then
          local item = find_item(line.chain[tier])
          if item then
            item.icon = nil
            item.icons = looks.icons(line.id, tier)
          end
        end
        goto next_tier
      end

      do
        -- A tier is never unlocked before the vanilla building it is crafted from.
        local science_tier = line.science_tier and line.science_tier(tier) or math.max(tier, line.min_science or 1)
        if science_tier > config.max_tier then break end

        local name = tier_name(line, tier)
        local source = entities[line.source or line.chain[#line.chain]]
        local proto = table.deepcopy(source)
        local localised_name = {"duo-stars.tier-name", line_label(line), tostring(tier)}
        local kind = line.kind or "entity"
        -- Equipment has no icon of its own: its item carries it.
        local icon_source = kind == "equipment" and find_item(source.name) or source
        if not icon_source then error("Duo Stars: no icon source for " .. line.id .. " tier " .. tier .. " (" .. tostring(line.source or line.chain[#line.chain]) .. ")") end
        local icons
        if line.icons then
          icons = line.icons(tier)
        elseif line.pictured then
          icons = looks.pictured_icons(line.id, tier)
        elseif line.paint == "tint" then
          icons = graphics.tint_icons(icon_source, tier)
        else
          icons = graphics.tier_icons(icon_source, tier)
        end

        proto.name = name
        proto.localised_name = localised_name
        proto.localised_description = nil
        line.stats(proto, base, tier, source)
        local deep_category = config.deep_mining.lines[line.id]
        if deep_category and tier >= config.deep_mining.min_tier then
          proto.resource_categories = table.deepcopy(proto.resource_categories or {"basic-solid"})
          table.insert(proto.resource_categories, deep_category)
        end
        if looks.apply(line.id, proto, tier) then
          icons = looks.icons(line.id, tier)
        elseif line.paint == "tint" then
          graphics.tint_tier(proto, tier)
        elseif not line.painted then
          graphics.paint_tier(proto, tier)
        end

        local recipe = make_recipe(line, tier, name)
        if kind == "armor" then
          -- Armor is an item: the prototype itself is what gets crafted.
          proto.icon = nil
          proto.icons = icons
          proto.order = (source.order or "z") .. "-ds" .. tier
          data:extend({proto, recipe})
        elseif kind == "equipment" then
          proto.take_result = name
          local item = make_item(line, tier, name, proto, icons)
          item.place_result = nil
          item.place_as_equipment_result = name
          local source_item = find_item(source.name)
          item.subgroup = source_item and source_item.subgroup or "equipment"
          item.order = (source_item and source_item.order or "z") .. "-ds" .. tier
          data:extend({proto, item, recipe})
        else
          proto.icon = nil
          proto.icons = icons
          proto.minable = proto.minable or {mining_time = 0.1}
          proto.minable.result = name
          proto.minable.results = nil
          proto.placeable_by = nil
          proto.next_upgrade = nil
          data:extend({proto})

          -- Upgrade planner: tier N-1 upgrades into tier N (only for buildings
          -- that can be replaced in place; robots, for example, cannot).
          local previous = tier > 1 and entities[tier_name(line, tier - 1)]
          if previous and previous.fast_replaceable_group and previous.fast_replaceable_group == proto.fast_replaceable_group then
            previous.next_upgrade = name
          end
          local item = make_item(line, tier, name, proto, icons)
          set_weight(item, line, tier)
          data:extend({item, recipe})
        end
        add_unlock(line.group, science_tier, recipe, tier, line)
      end

      ::next_tier::
    end

    ::continue::
  end

  -- One crafting-menu row per line: tier 1 always in the first column, so
  -- lines that share a vanilla subgroup (belts, undergrounds, splitters...)
  -- no longer run into each other. Items without tiers keep the vanilla
  -- subgroup, which sorts before the rows of its lines.
  for _, line in pairs(lines) do
    local items = {}
    for tier = 1, line.tiers or 6 do
      local item = find_item(tier_name(line, tier))
      if item then table.insert(items, item) end
    end
    local vanilla = items[1] and data.raw["item-subgroup"][items[1].subgroup or ""]
    if #items >= 2 and vanilla then
      local row = "duo-stars-row-" .. line.id
      data:extend({{type = "item-subgroup", name = row, group = vanilla.group,
        order = (vanilla.order or "") .. "-" .. (items[1].order or line.id)}})
      for _, item in pairs(items) do item.subgroup = row end
    end
  end

  -- A group made of a single line is named after the line; shared groups
  -- (belts and loaders, steam power, green power) have their own name.
  local labels = {}
  for _, line in pairs(lines) do labels[line.id] = line_label(line) end
  local function group_label(group)
    return labels[group] or {"duo-stars-group." .. group}
  end

  -- Research icon: the vanilla research of the line's building (the big
  -- picture), repainted in the tier colour; the item icon when there is none.
  local function technology_icons(line, tier, fallback_item)
    local remodelled = looks.technology_icons(line.id, tier)
    if remodelled then return remodelled end
    if line.pictured then return looks.pictured_technology(line.id, tier) end
    local candidates = {line.technology_icon}
    for i = #line.chain, 1, -1 do table.insert(candidates, unlocked_by[line.chain[i]]) end
    for _, candidate in ipairs(candidates) do
      local technology = data.raw.technology[candidate]
      if technology then
        local icons = technology.icons and table.deepcopy(technology.icons)
          or {{icon = technology.icon, icon_size = technology.icon_size or 256}}
        if line.paint == "tint" then return graphics.tint_icons({icons = icons}, tier, 256) end
        return graphics.tier_icons({icons = icons}, tier, 256)
      end
    end
    return table.deepcopy(find_item(fallback_item).icons)
  end

  -- Technology names do not end with a number: Factorio would read
  -- "duo-stars-plasma-turret-4" as level 4 of the "duo-stars-plasma-turret" research.
  local tech_name = generator.technology_name

  -- One technology per group and tier: the count is the tier's own, the packs
  -- those of its science tier.
  for group, by_tier in pairs(techs) do
    for tier, effects in pairs(by_tier) do
      local science = config.science[packs_tier[group][tier]]
      local prerequisites = table.deepcopy(config.prerequisites[packs_tier[group][tier]])
      for lower = tier - 1, 1, -1 do
        if by_tier[lower] then
          table.insert(prerequisites, tech_name(group, lower))
          break
        end
      end
      for required in pairs(extra[group][tier]) do
        table.insert(prerequisites, required)
      end

      local ingredients = {}
      for _, pack in pairs(science.packs) do table.insert(ingredients, {pack, 1}) end

      local first_recipe = data.raw.recipe[effects[1].recipe]
      data:extend({{
        type = "technology",
        name = tech_name(group, tier),
        localised_name = {"duo-stars.tier-technology", group_label(group), tostring(tier)},
        localised_description = {"duo-stars.tier-technology-description"},
        icons = technology_icons(icon_line[group][tier], tier, first_recipe.name),
        effects = effects,
        prerequisites = prerequisites,
        unit = {count = config.science[tier].count, time = science.time, ingredients = ingredients},
      }})
    end
  end

  return created
end

--- Name of the technology that unlocks a tier of a group.
function generator.technology_name(group, tier)
  return "duo-stars-tier-" .. tier .. "-" .. group
end

return generator
