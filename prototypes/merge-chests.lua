-- Merged chests (lib/merge-chests.lua): a rectangle of identical chests
-- becomes one chest with all their slots, made and split with the merge tool
-- (shortcut bar, scripts/merge-chests.lua). The idea and its mechanics follow
-- the Merging Chests mod by Atria (MIT, see CREDITS.md).
--
-- The picture is laid tile by tile from the pieces rendered for each chest by
-- tools/models/families/merged_chest.py (corners, edges and middles, some with
-- variants): a long chest (1 x N), a warehouse (up to 4 x 4) or a depot
-- (larger). Without those pieces, every tile shows the base chest.

local merge = require("lib.merge-chests")
local looks = require("prototypes.looks.kit")
local graphics = require("lib.graphics")

-- The merge tool and shortcut: a merged steel warehouse (tools/models/families/merged).
local graphics_icon = graphics.path("icons/families/merged-steel-chest-1.png")

local function base_chest(name)
  return data.raw["logistic-container"][name] or data.raw.container[name]
end

local function shifted(layer, dx, dy)
  local copy = table.deepcopy(layer)
  local shift = copy.shift or {0, 0}
  copy.shift = {(shift[1] or shift.x or 0) + dx, (shift[2] or shift.y or 0) + dy}
  return copy
end

-- Same pick for the same tile of the same size: a fixed look per prototype.
local function pick(count, ...)
  if count <= 1 then return 0 end
  local h = 7
  for _, v in ipairs({...}) do h = (h * 31 + v * 17 + 11) % 9973 end
  return h % count
end

-- The piece of tile (i, j) of a `width` x `height` picture, or nil.
local function piece_name(shape, width, height, i, j)
  if shape == "long" then
    if height == 1 then
      return "long-h-" .. (i == 0 and "w" or i == width - 1 and "e" or "m")
    end
    return "long-v-" .. (j == 0 and "n" or j == height - 1 and "s" or "m")
  end
  local row = j == 0 and "n" or j == height - 1 and "s" or "m"
  local column = i == 0 and "w" or i == width - 1 and "e" or "m"
  return shape .. "-" .. row .. column
end

local function piece_layers(key, sheet, name, variant, dx, dy, glow)
  local part = sheet.parts[name]
  local shadow = sheet.parts[name .. "-sh"]
  if not part then return nil end
  local function frame(part_name, p, pass, index, extra)
    local layer = {
      filename = looks.file(key, 1, "-" .. part_name .. (pass and ("-" .. pass) or "")),
      width = p.width, height = p.height, scale = 0.5,
      x = (index % p.line_length) * p.width, y = math.floor(index / p.line_length) * p.height,
      shift = {p.shift[1] + dx, p.shift[2] + dy},
    }
    for k, v in pairs(extra or {}) do layer[k] = v end
    return layer
  end
  local index = variant % part.frame_count
  local out = {color = frame(name, part, nil, index)}
  if glow then out.glow = frame(name, part, "glow", index, {draw_as_glow = true, blend_mode = "additive"}) end
  if shadow then out.shadow = frame(name .. "-sh", shadow, "shadow", index % shadow.frame_count, {draw_as_shadow = true}) end
  return out
end

-- Sprite of the chest `chest` drawn `width` tiles across and `height` down.
local function picture(chest, base, width, height, shape, sheet, key)
  local shadows, colors, glows = {}, {}, {}
  local glow = base.type == "logistic-container"
  for j = 0, height - 1 do
    for i = 0, width - 1 do
      local dx, dy = i - (width - 1) / 2, j - (height - 1) / 2
      local layers = sheet and piece_layers(key, sheet, piece_name(shape, width, height, i, j),
        pick(8, width, height, i, j), dx, dy, glow)
      if layers then
        table.insert(colors, layers.color)
        if layers.glow then table.insert(glows, layers.glow) end
        if layers.shadow then table.insert(shadows, layers.shadow) end
      else
        for _, layer in ipairs((base.picture and base.picture.layers) or {base.picture}) do
          local copy = shifted(layer, dx, dy)
          if copy.draw_as_shadow then table.insert(shadows, copy)
          elseif copy.draw_as_glow then table.insert(glows, copy)
          else table.insert(colors, copy) end
        end
      end
    end
  end
  local layers = {}
  for _, list in ipairs({shadows, colors, glows}) do
    for _, layer in ipairs(list) do table.insert(layers, layer) end
  end
  return {layers = layers}
end

local function connector(width, height)
  return circuit_connector_definitions.create_single(universal_connector_template, {
    variation = 26, main_offset = {0, height / 2 - 0.5}, shadow_offset = {0.1, height / 2 - 0.4}, show_shadow = false,
  })
end

local tool = {
  type = "selection-tool",
  name = merge.TOOL,
  icon = graphics_icon,
  subgroup = "tool",
  order = "c[automated-construction]-z[merge-chests]",
  stack_size = 1,
  flags = {"only-in-cursor", "spawnable", "not-stackable"},
  hidden_in_factoriopedia = true,
  draw_label_for_cursor_render = true,
  select = {border_color = {0.3, 0.65, 1}, cursor_box_type = "entity", mode = {"any-entity", "same-force"},
    entity_filters = {}},
  alt_select = {border_color = {1, 0.45, 0.2}, cursor_box_type = "entity", mode = {"any-entity", "same-force"},
    entity_filters = {}},
}

for _, chest in ipairs(merge.CHESTS) do
  local base = base_chest(chest)
  if base then
    table.insert(tool.select.entity_filters, chest)
    local key = "merged-" .. chest
    local ok, sheets = pcall(require, "prototypes.looks.sheets.merged_" .. string.gsub(chest, "-", "_"))
    local sheet = ok and type(sheets) == "table" and sheets[1] or nil
    for _, size in ipairs(merge.sizes()) do
      local a, b = size[1], size[2]
      local shape = merge.shape(a, b)
      local name = merge.name(chest, a, b)
      local proto = {
        type = base.type,
        name = name,
        localised_name = {"duo-stars-merge." .. shape, {"entity-name." .. chest}, tostring(a), tostring(b)},
        localised_description = {"entity-description.duo-stars-merged-chest", tostring(a * b), {"entity-name." .. chest}},
        icons = sheet and {{icon = graphics.path("icons/families/" .. key .. "-1.png"), icon_size = 64}}
          or base.icons or {{icon = base.icon, icon_size = base.icon_size or 64}},
        flags = {"placeable-player", "player-creation"},
        minable = {mining_time = 1, result = chest, count = a * b},
        placeable_by = {item = chest, count = a * b},
        max_health = base.max_health * math.min(a * b, 10),
        resistances = table.deepcopy(base.resistances),
        corpse = "medium-remnants",
        dying_explosion = "medium-explosion",
        open_sound = base.open_sound,
        close_sound = base.close_sound,
        impact_category = base.impact_category,
        inventory_size = base.inventory_size * a * b,
        inventory_type = base.inventory_type,
        quality_affects_inventory_size = base.quality_affects_inventory_size,
        collision_box = {{-a / 2 + 0.15, -b / 2 + 0.15}, {a / 2 - 0.15, b / 2 - 0.15}},
        selection_box = {{-a / 2, -b / 2}, {a / 2, b / 2}},
        circuit_wire_max_distance = (base.circuit_wire_max_distance or default_circuit_wire_max_distance) + b - 1,
        -- a turned size (east) has its own connector; a square one turns the same
        direction_count = a == b and 1 or 2,
        circuit_connector = a == b and {connector(a, b)} or {connector(a, b), connector(b, a)},
        picture = {
          north = picture(chest, base, a, b, shape, sheet, key),
          east = picture(chest, base, b, a, shape, sheet, key),
          south = util.empty_sprite(),
          west = util.empty_sprite(),
        },
        surface_conditions = base.surface_conditions,
        hidden_in_factoriopedia = true,
        subgroup = "storage",
        order = "z[merged]-" .. chest .. "-" .. a .. "x" .. b,
      }
      if base.type == "logistic-container" then
        proto.logistic_mode = base.logistic_mode
        proto.trash_inventory_size = base.trash_inventory_size
        proto.max_logistic_slots = base.max_logistic_slots
        proto.render_not_in_network_icon = base.render_not_in_network_icon
        proto.opened_duration = base.opened_duration
      end
      table.insert(tool.alt_select.entity_filters, name)
      data:extend({proto})
    end
  end
end

data:extend({
  tool,
  {
    type = "shortcut",
    name = merge.TOOL,
    order = "b[blueprints]-z[merge-chests]",
    action = "spawn-item",
    item_to_spawn = merge.TOOL,
    icon = graphics_icon,
    icon_size = 64,
    small_icon = graphics_icon,
    small_icon_size = 64,
    associated_control_input = merge.TOOL,
  },
  {
    type = "custom-input",
    name = merge.TOOL,
    key_sequence = "",
    action = "spawn-item",
    item_to_spawn = merge.TOOL,
  },
})
