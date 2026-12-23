-- Data-stage helpers for graphics: tier paint, icons, generated files.

local graphics = {}

-- Paint colour of each building tier (tier 1 keeps the vanilla look). The
-- same colours are in tools/make-graphics.py (TIER_COLORS).
graphics.tier_colors = {
  [2] = {r = 1.00, g = 0.32, b = 0.25, a = 1},  -- red
  [3] = {r = 0.30, g = 0.60, b = 1.00, a = 1},  -- blue
  [4] = {r = 0.40, g = 0.90, b = 0.40, a = 1},  -- green
  [5] = {r = 0.75, g = 0.40, b = 1.00, a = 1},  -- purple
  [6] = {r = 0.16, g = 0.17, b = 0.21, a = 1},  -- obsidian
}

-- Shadows, lights and glows keep their own colours: tinting them looks wrong.
local function is_untinted_layer(t)
  return t.draw_as_shadow or t.draw_as_light or t.draw_as_glow
end

--- Recursively tints every sprite definition found in `t`.
function graphics.tint_sprites(t, tint)
  if type(t) ~= "table" or not tint then return end
  if (t.filename or t.filenames or t.stripes) and not is_untinted_layer(t) then
    t.tint = tint
  end
  for key, value in pairs(t) do
    if type(value) == "table" and key ~= "tint" then
      graphics.tint_sprites(value, tint)
    end
  end
end

--- Returns the prototype's icon layers as an `icons` array.
function graphics.base_icons(proto)
  if proto.icons then return table.deepcopy(proto.icons) end
  return {{icon = proto.icon, icon_size = proto.icon_size or 64}}
end

-- Where tools/make-graphics.py writes the derived copy of a game or mod file:
-- "__base__/graphics/entity/x.png" -> "__duo-stars__/graphics/<folder>/base/entity/x.png".
-- Engine files (__core__) are left alone.
local function derived(path, folder)
  local mod, rest = string.match(path or "", "^__([%w%-_]+)__/graphics/(.+)$")
  if not mod or mod == "core" then return nil end
  return graphics.path(folder .. "/" .. mod .. "/" .. rest)
end

--- Icon layers repainted in the tier colour (only the painted parts change,
--- the metal keeps its look), with the tier number in the bottom-right corner.
--- `size` is the icon size the badge is drawn for (64 for items, 256 for research).
function graphics.tier_icons(proto, tier, size)
  local icons = graphics.base_icons(proto)
  if graphics.tier_colors[tier] then
    for _, layer in pairs(icons) do
      layer.icon = derived(layer.icon, "tiers/" .. tier) or layer.icon
    end
  end
  return graphics.tier_badge(icons, tier, size)
end

--- Adds the tier number in the top-left corner of `icons` (and returns them):
--- the game writes the item count bottom right and the quality bottom left.
function graphics.tier_badge(icons, tier, size)
  local badge = (size or 64) / 64
  table.insert(icons, {
    icon = "__base__/graphics/icons/signal/signal_" .. tier .. ".png",
    icon_size = 64,
    scale = 0.1875 * badge,
    shift = {-10 * badge, -10 * badge},
  })
  return icons
end

-- Files that never get paint: shadows, lights, masks, glowing heat.
local function paintable(filename)
  return not (string.find(filename, "shadow") or string.find(filename, "light")
    or string.find(filename, "mask") or string.find(filename, "glow") or string.find(filename, "reflection")
    or string.find(filename, "heated"))
end

-- Paint layer of one sprite: the same frames from the file made by
-- tools/make-graphics.py, which keeps only the painted pixels as grey shades,
-- tinted here. Nil when the sprite has nothing to paint.
local function paint_layer(sprite, tint)
  if is_untinted_layer(sprite) or (sprite.blend_mode and sprite.blend_mode ~= "normal") then return nil end
  local layer = table.deepcopy(sprite)
  layer.tint = tint
  layer.apply_runtime_tint = nil
  layer.tint_as_overlay = nil
  if layer.filename then
    if not paintable(layer.filename) then return nil end
    layer.filename = derived(layer.filename, "paint")
    if not layer.filename then return nil end
  end
  for i, filename in pairs(layer.filenames or {}) do
    if not paintable(filename) then return nil end
    layer.filenames[i] = derived(filename, "paint")
    if not layer.filenames[i] then return nil end
  end
  for _, stripe in pairs(layer.stripes or {}) do
    if not paintable(stripe.filename) then return nil end
    stripe.filename = derived(stripe.filename, "paint")
    if not stripe.filename then return nil end
  end
  return layer
end

local function is_sprite(t)
  return type(t) == "table" and (t.filename or t.filenames or t.stripes) ~= nil
end

-- Keys whose sprites are not drawn on the building itself.
local unpainted_keys = {icons = true, water_reflection = true, circuit_connector = true, circuit_connector_sprites = true,
  collision_mask = true}

--- Repaints a building in the tier colour: a paint layer is drawn over every
--- sprite. The vanilla files are untouched, and the paint files only hold the
--- painted pixels, so the mod stays light.
function graphics.paint_tier(t, tier)
  local tint = graphics.tier_colors[tier]
  if not tint then return end
  -- Prototypes share some tables (pipe pictures): each is painted once.
  local seen = {}
  local function walk(node, node_key)
    if seen[node] then return end
    seen[node] = true
    -- Keys are replaced after the loop: adding keys while iterating is undefined.
    local replaced = {}
    for key, value in pairs(node) do
      if type(value) == "table" and not unpainted_keys[key] then
        if (key == "layers" or key == "sheets") and type(value[1]) == "table" then
          local painted = {}
          for _, layer in ipairs(value) do
            table.insert(painted, layer)
            if is_sprite(layer) then
              local paint = paint_layer(layer, tint)
              if paint then table.insert(painted, paint) end
            else
              walk(layer, key)
            end
          end
          replaced[key] = painted
        elseif is_sprite(value) then
          local paint = paint_layer(value, tint)
          if paint then
            if key == "sheet" then
              -- Only the 4-way sprites of belts and loaders take several
              -- sheets; other sheets (variations) stay unpainted.
              if string.find(tostring(node_key), "^direction_") then
                replaced.sheet = false
                replaced.sheets = {value, paint}
              end
            else
              replaced[key] = {layers = {value, paint}}
            end
          end
        else
          walk(value, key)
        end
      end
    end
    for key, value in pairs(replaced) do
      node[key] = value or nil
    end
  end
  walk(t)
end

-- Tier tint for graphics that have no paint files (the buildings of planet
-- add-ons): the tier colour mixed with white, multiplied over the sprite.
local SOFT_TINT = 0.45
-- Obsidian mixed with white is only a dull grey, and some add-on buildings are
-- dark at tier 1 already: a cold dark tint that also puts out their copper.
local OWN_SOFT_TINT = {[6] = {r = 0.30, g = 0.42, b = 0.54, a = 1}}

function graphics.soft_tint(tier)
  if OWN_SOFT_TINT[tier] then return table.deepcopy(OWN_SOFT_TINT[tier]) end
  local color = graphics.tier_colors[tier]
  if not color then return nil end
  local function mix(c) return 1 - (1 - c) * SOFT_TINT end
  return {r = mix(color.r), g = mix(color.g), b = mix(color.b), a = 1}
end

-- `tint` multiplied by an existing tint (either {r, g, b, a} or {1, 2, 3, 4} form).
local function multiply_tint(existing, tint)
  if not existing then return table.deepcopy(tint) end
  local r = existing.r or existing[1] or 1
  local g = existing.g or existing[2] or 1
  local b = existing.b or existing[3] or 1
  local a = existing.a or existing[4] or 1
  return {r = r * tint.r, g = g * tint.g, b = b * tint.b, a = a}
end

--- Tints every sprite of a building in its soft tier colour (shadows, lights
--- and glows keep theirs). For buildings whose paint files Duo Stars cannot
--- make, as it only makes them for the game and its own graphics.
function graphics.tint_tier(t, tier)
  local tint = graphics.soft_tint(tier)
  if not tint then return end
  local seen = {}
  local function walk(node)
    if seen[node] then return end
    seen[node] = true
    if (node.filename or node.filenames or node.stripes) and not is_untinted_layer(node)
        and not (node.blend_mode and node.blend_mode ~= "normal") then
      node.tint = multiply_tint(node.tint, tint)
    end
    for key, value in pairs(node) do
      if type(value) == "table" and key ~= "tint" and not unpainted_keys[key] then walk(value) end
    end
  end
  walk(t)
end

--- Icon layers in the soft tier colour, with the tier number in the corner
--- (the tinted counterpart of graphics.tier_icons).
function graphics.tint_icons(proto, tier, size)
  local icons = graphics.base_icons(proto)
  local tint = graphics.soft_tint(tier)
  if tint then
    for _, layer in pairs(icons) do layer.tint = multiply_tint(layer.tint, tint) end
  end
  return graphics.tier_badge(icons, tier, size)
end

local PACKS = require("lib.graphics-packs")

--- Mod that ships the file graphics/<rel> in a release (lib/graphics-packs.lua):
--- a graphics pack, or duo-stars.
function graphics.pack(rel)
  local folder = string.match(rel, "^(.*)/[^/]*$")
  while folder do
    if PACKS[folder] then return PACKS[folder] end
    folder = string.match(folder, "^(.*)/[^/]*$")
  end
  return "duo-stars"
end

--- Path of a file generated by tools/make-graphics.py. Points into its graphics
--- pack when that mod is installed (a release), else into duo-stars (a
--- development checkout, which has every file).
function graphics.path(rel)
  local pack = graphics.pack(rel)
  if pack ~= "duo-stars" and mods and mods[pack] then return "__" .. pack .. "__/graphics/" .. rel end
  return "__duo-stars__/graphics/" .. rel
end

--- Same as graphics.path for a full "__duo-stars__/graphics/..." path (paths
--- written by generators); other paths are returned unchanged.
function graphics.resolve(path)
  local rel = string.match(path, "^__duo%-stars__/graphics/(.+)$")
  return rel and graphics.path(rel) or path
end

--- Icon generated by tools/make-graphics.py (64 px with mipmaps).
function graphics.icon(name, size)
  return {{icon = graphics.path("icons/" .. name .. ".png"), icon_size = size or 64}}
end

--- Points every sprite of `t` that uses `from_dir .. file .. ".png"` (for each
--- file of `files`) to the recoloured copy in `to_dir`. Files left out of the
--- list (shadows, masks, lights) keep the vanilla graphics.
function graphics.redirect(t, from_dir, to_dir, files)
  local map = {}
  for _, file in pairs(files) do map[from_dir .. file .. ".png"] = to_dir .. file .. ".png" end
  local function walk(node)
    if map[node.filename] then node.filename = map[node.filename] end
    if node.filenames then
      for i, filename in pairs(node.filenames) do node.filenames[i] = map[filename] or filename end
    end
    for _, value in pairs(node) do
      if type(value) == "table" then walk(value) end
    end
  end
  walk(t)
end

--- Sprites rendered from a 3D model by tools/creatures (prototypes/creatures/<name>.lua),
--- or nil when that creature has not been rendered.
function graphics.creature(name)
  local ok, sprites = pcall(require, "prototypes.creatures." .. name)
  if ok then return sprites end
end

--- RotatedAnimation of one rendered animation: colour, glow and shadow layers.
function graphics.creature_animation(sprites, animation, extra)
  local layers = {}
  local settings = {
    color = {},
    glow = {draw_as_glow = true, blend_mode = "additive"},
    shadow = {draw_as_shadow = true},
  }
  for _, pass in pairs({"color", "glow", "shadow"}) do
    local sheet = sprites[animation][pass]
    if sheet then
      local layer = table.deepcopy(sheet)
      if layer.filenames then
        for i, file in pairs(layer.filenames) do layer.filenames[i] = graphics.resolve(file) end
      end
      if layer.filename then layer.filename = graphics.resolve(layer.filename) end
      layer.scale = layer.scale or 0.5
      layer.usage = "enemy"
      for key, value in pairs(settings[pass]) do layer[key] = value end
      for key, value in pairs(extra or {}) do layer[key] = value end
      table.insert(layers, layer)
    end
  end
  return {layers = layers}
end

-- Turrets rendered from 3D models by tools/models/make.py: frame size and
-- shift of each sheet (TURRET in tools/models/render.py).
local turret_frames = {
  base = {width = 160, height = 176, shift = {0, -0.3}},
  base_shadow = {width = 224, height = 160, shift = {0.45, 0.1}},
  head = {width = 176, height = 224, shift = {0, -0.75}},
  head_shadow = {width = 288, height = 224, shift = {0.8, 0.1}},
}
-- Frames of a turret that differ (TURRET_FRAMES in render.py).
local turret_frames_of = {["twin-turret"] = {head = {width = 208, height = 224, shift = {0, -0.75}}}}
local TURRET_RAISING = 8  -- raising frames, in 4 directions
local TURRET_STRIPES = 2  -- shooting sheets: 64 directions in 2 files of 32 rows

-- Colour, shadow and additive glow layers of one sheet ("base", "head" or
-- "raising") of the turret `name`. `extra` goes in every layer; `color`
-- replaces the colour layer's file (the shooting stripes).
local function turret_layers(name, sheet, extra, color)
  local prefix = graphics.path("entity/" .. name .. "/" .. name .. "-")
  local frame = sheet == "base" and "base" or "head"
  local layers = {}
  for _, kind in ipairs({"", "-shadow", "-glow"}) do
    local frame_key = frame .. (kind == "-shadow" and "_shadow" or "")
    local size = (turret_frames_of[name] or {})[frame_key] or turret_frames[frame_key]
    local layer = {
      filename = prefix .. sheet .. kind .. ".png",
      width = size.width, height = size.height, shift = size.shift, scale = 0.5,
      draw_as_shadow = kind == "-shadow" or nil,
      draw_as_glow = kind == "-glow" or nil,
      blend_mode = kind == "-glow" and "additive" or nil,
    }
    for key, value in pairs(extra or {}) do layer[key] = value end
    if kind == "" and color then
      for key, value in pairs(color) do layer[key] = value end
      if color.stripes then  -- the stripes give the layout; the other layers' repeat is not needed
        layer.filename, layer.line_length, layer.repeat_count = nil, nil, nil
      end
    end
    table.insert(layers, layer)
  end
  return {layers = layers}
end

--- Gives the turret `proto` the sheets of the 3D model `name` (fixed base,
--- head in 64 directions, rising out of the base in 4). `barrels`: number of
--- barrels firing in turn (shooting sheets: each direction at rest, then each
--- barrel recoiling); without, the head does not move when it fires.
function graphics.model_turret(proto, name, barrels)
  local function raising(extra)
    local layers = {direction_count = 4, frame_count = TURRET_RAISING, line_length = TURRET_RAISING}
    for key, value in pairs(extra or {}) do layers[key] = value end
    return turret_layers(name, "raising", layers)
  end
  proto.graphics_set = {base_visualisation = {animation = turret_layers(name, "base")}}
  proto.folded_animation = raising({frame_count = 1, line_length = 1})
  proto.preparing_animation = raising()
  proto.folding_animation = raising({run_mode = "backward"})
  local head = {direction_count = 64, line_length = 8}
  if barrels then
    local function stripes(frames)
      local list = {}
      for k = 1, TURRET_STRIPES do
        table.insert(list, {
          filename = graphics.path("entity/" .. name .. "/" .. name .. "-shooting-" .. k .. ".png"),
          width_in_frames = frames, height_in_frames = 64 / TURRET_STRIPES,
        })
      end
      return list
    end
    -- At rest, then each barrel in turn: 1, 2, 1, 3, ...
    local sequence = {}
    for k = 1, barrels do
      table.insert(sequence, 1)
      table.insert(sequence, k + 1)
    end
    proto.prepared_animation = turret_layers(name, "head", head, {stripes = stripes(1)})
    local lit = {direction_count = 64, line_length = 8, repeat_count = #sequence}  -- shadow and lights stay put
    proto.attacking_animation = turret_layers(name, "head", lit, {
      stripes = stripes(barrels + 1), frame_count = barrels + 1, frame_sequence = sequence,
    })
  else
    proto.prepared_animation = turret_layers(name, "head", head)
    proto.attacking_animation = nil
  end
  -- The lights shine in every animation: no separate energy glow.
  proto.energy_glow_animation = nil
  proto.glow_light_intensity = nil
end

return graphics
