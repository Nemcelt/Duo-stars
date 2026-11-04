-- Data-stage helpers for graphics: tier paint, icons, generated files.

local graphics = {}

-- Paint colour of each building tier (tier 1 keeps the vanilla look). The
-- same colours are in tools/make-graphics.py (TIER_COLORS).
graphics.tier_colors = {
  [2] = {r = 1.00, g = 0.32, b = 0.25, a = 1},  -- red
  [3] = {r = 0.30, g = 0.60, b = 1.00, a = 1},  -- blue
  [4] = {r = 0.40, g = 0.90, b = 0.40, a = 1},  -- green
  [5] = {r = 0.75, g = 0.40, b = 1.00, a = 1},  -- purple
  [6] = {r = 1.00, g = 0.82, b = 0.35, a = 1},  -- gold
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

--- Adds the tier number in the bottom-right corner of `icons`, and the mark
--- of the tier's material in the top-left one (and returns them).
function graphics.tier_badge(icons, tier, size)
  local badge = (size or 64) / 64
  if graphics.material_glow[tier] ~= nil then
    table.insert(icons, {
      icon = graphics.path("icons/tier-material-" .. tier .. ".png"),
      icon_size = 64,
      scale = 0.15 * badge,
      shift = {-11 * badge, -11 * badge},
    })
  end
  table.insert(icons, {
    icon = "__base__/graphics/icons/signal/signal_" .. tier .. ".png",
    icon_size = 64,
    scale = 0.25 * badge,
    shift = {8 * badge, 8 * badge},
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

-- Tier materials: on top of the paint, small parts drawn over the building
-- show what its tier is made of (bronze rivets and straps, glass portholes and
-- blue lights, brushed titanium plates, gold trims, glowing cryonite). One kit
-- per footprint class, shared by every family, made by tools/make-graphics.py
-- (MATERIAL_KITS there, same values): a sheet of three cells (front-left
-- corner, front-right corner, top), plus an additive light for some tiers.
-- `corner` and `top` are the parts' footprints in sprite pixels (64 per tile).
graphics.material_kits = {
  small  = {cell = 48, corner = {21, 33}, top = {33, 16}},
  medium = {cell = 64, corner = {28, 44}, top = {44, 22}},
  large  = {cell = 88, corner = {38, 60}, top = {60, 30}},
}
-- Tiers that have a material, and whether its parts shine.
graphics.material_glow = {[2] = false, [3] = false, [4] = false, [5] = true, [6] = true}

-- Where the parts sit on each sprite, measured on the sprites themselves by
-- tools/make-graphics.py. Sprites it has not seen use the selection box.
local has_anchors, material_anchors = pcall(require, "prototypes.tiers.material-anchors")
if not has_anchors then material_anchors = {} end

local MATERIAL_SLOTS = {"left", "right", "top"}

-- Graphics of the building body, per prototype type: paths from the prototype,
-- "*" standing for each direction. Rotating sprites (radar dish, poles) and
-- turret heads are left out: a part would turn with them.
local material_targets = {
  ["assembling-machine"] = {{"graphics_set", "animation"}, {"graphics_set", "idle_animation"}},
  furnace = {{"graphics_set", "animation"}, {"graphics_set", "idle_animation"}},
  ["mining-drill"] = {{"graphics_set", "animation"}, {"wet_mining_graphics_set", "animation"}},
  lab = {{"on_animation"}, {"off_animation"}},
  roboport = {{"base"}},
  ["ammo-turret"] = {{"graphics_set", "base_visualisation", "animation"}},
  ["electric-turret"] = {{"graphics_set", "base_visualisation", "animation"}},
  ["fluid-turret"] = {{"graphics_set", "base_visualisation", "animation"}},
  reactor = {{"picture"}},
  ["solar-panel"] = {{"picture"}},
  accumulator = {{"chargable_graphics", "picture"}, {"chargable_graphics", "charge_animation"},
    {"chargable_graphics", "discharge_animation"}},
  boiler = {{"pictures", "*", "structure"}},
  generator = {{"pictures", "*", "animation"}, {"horizontal_animation"}, {"vertical_animation"}},
}

local DIRECTIONS = {"north", "east", "south", "west"}

-- First sprite of a node that is the building itself: it names the node in
-- the anchor table (first_body_leaf in tools/make-graphics.py).
local function first_body_leaf(node)
  if type(node) ~= "table" then return nil end
  if node.filename and not is_untinted_layer(node) then return node end
  for _, layer in ipairs(node.layers or {}) do
    local leaf = first_body_leaf(layer)
    if leaf then return leaf end
  end
end

local function rotates(node)
  if type(node) ~= "table" then return false end
  if (node.direction_count or 1) > 1 then return true end
  for _, layer in ipairs(node.layers or {}) do
    if rotates(layer) then return true end
  end
  return false
end

-- Number written as tools/make-graphics.py writes it in the anchor keys.
local function key_number(v)
  local s = string.format("%.3f", v or 0)
  s = string.gsub(string.gsub(s, "0+$", ""), "%.$", "")
  if s == "-0" then s = "0" end
  return s
end

-- Part positions when the sprite was not measured: the front corners and the
-- top of the selection box (box = {x1, y1, x2, y2} in tiles).
local function fallback_anchors(kit, box, leaf)
  local spec = graphics.material_kits[kit]
  local fw, fh = spec.corner[1] / 64, spec.corner[2] / 64
  local th = spec.top[2] / 64
  local y = box[4] - 0.2 - fh / 2
  local anchors = {left = {box[1] + 0.2 + fw / 2, y}, right = {box[3] - 0.2 - fw / 2, y}}
  local shift = leaf.shift or {0, 0}
  local height = leaf.height or (type(leaf.size) == "table" and leaf.size[2]) or leaf.size or 0
  local sprite_top = (shift[2] or shift.y or 0) - height * (leaf.scale or 1) / 64
  local top_y = math.max(box[2], sprite_top + 0.3) + th / 2
  if top_y + th / 2 < y - fh / 2 then anchors.top = {0, top_y} end
  return anchors
end

-- Wraps the body node parent[key] with the parts of `tier`.
local function add_material(parent, key, tier, kit, box)
  local node = parent[key]
  local leaf = first_body_leaf(node)
  if not leaf or rotates(node) then return end
  -- Layers of an animation have the same number of frames: the parts repeat theirs.
  local frames = (leaf.frame_sequence and #leaf.frame_sequence or leaf.frame_count or 1) * (leaf.repeat_count or 1)
  local id = leaf.filename .. "|" .. key_number(leaf.x) .. "|" .. key_number(leaf.y) .. "|" .. kit
  local anchors = material_anchors[id] or fallback_anchors(kit, box, leaf)
  local spec = graphics.material_kits[kit]
  local file = graphics.path("tiers/materials/" .. kit .. "-" .. tier)
  local layers = {node}
  for index, slot in ipairs(MATERIAL_SLOTS) do
    local at = anchors[slot]
    if at then
      for _, glow in ipairs(graphics.material_glow[tier] and {false, true} or {false}) do
        local layer = {
          filename = file .. (glow and "-glow" or "") .. ".png",
          width = spec.cell, height = spec.cell, x = (index - 1) * spec.cell, y = 0,
          shift = {at[1], at[2]}, scale = 0.5,
          draw_as_glow = glow or nil, blend_mode = glow and "additive" or nil,
        }
        if frames > 1 then
          layer.frame_count = 1
          layer.repeat_count = frames
        end
        table.insert(layers, layer)
      end
    end
  end
  if #layers > 1 then parent[key] = {layers = layers} end
end

--- Draws the material parts of `tier` on the building `proto` with the kit
--- `kit` ("small", "medium" or "large"): front corners and top of each body
--- sprite. Shared tables are wrapped, never changed.
function graphics.material_tier(proto, tier, kit)
  if graphics.material_glow[tier] == nil or not graphics.material_kits[kit] then return end
  local paths = material_targets[proto.type]
  local sel = proto.selection_box
  if not paths or not sel then return end
  local x1, y1 = sel[1][1] or sel[1].x, sel[1][2] or sel[1].y
  local x2, y2 = sel[2][1] or sel[2].x, sel[2][2] or sel[2].y
  local function box_of(direction)
    if direction == "east" or direction == "west" then return {y1, x1, y2, x2} end
    return {x1, y1, x2, y2}
  end
  -- Each node is decorated once, even when reached by two paths.
  local done = {}
  local function decorate(parent, key, direction)
    local node = parent[key]
    if type(node) ~= "table" or done[node] then return end
    -- Animation4Way: one sprite per direction.
    if not (node.filename or node.layers) and (node.north or node.east) then
      for _, dir in ipairs(DIRECTIONS) do decorate(node, dir, dir) end
      return
    end
    add_material(parent, key, tier, kit, box_of(direction))
    done[parent[key]] = true
  end
  local function walk(node, path, i, direction)
    if type(node) ~= "table" then return end
    local key = path[i]
    if node[1] ~= nil and node[key] == nil and key ~= "*" then
      for _, element in ipairs(node) do walk(element, path, i, direction) end
      return
    end
    local keys = key == "*" and DIRECTIONS or {key}
    for _, k in ipairs(keys) do
      local dir = key == "*" and k or direction
      if k == "horizontal_animation" then dir = "east" end
      if type(node[k]) == "table" then
        if i == #path then decorate(node, k, dir) else walk(node[k], path, i + 1, dir) end
      end
    end
  end
  for _, path in ipairs(paths) do walk(proto, path, 1, "north") end
end

-- Tier tint for graphics that have no paint files (the buildings of planet
-- add-ons): the tier colour mixed with white, multiplied over the sprite.
local SOFT_TINT = 0.45

function graphics.soft_tint(tier)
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

--- Path of a file generated by tools/make-graphics.py.
function graphics.path(rel)
  return "__duo-stars__/graphics/" .. rel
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
