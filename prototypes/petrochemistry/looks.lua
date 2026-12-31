-- Looks of the Nauvis petrochemistry buildings: the 3D models of
-- tools/models/petrochemistry.py (python tools/models/make.py <building>).
--
-- Everything about how a building looks is in this file: its entry in
-- `looks.buildings` (a `graphics` function returning its graphics_set and
-- icons). Each building has, per direction, a body sprite and its shadow
-- (the colour animated parts, like the cooling fan, as an extra layer), a glow
-- drawn while working (additive, its animated parts: flare flame, arc,
-- sparks), a light, and the vanilla steam or fumes where it has some. The
-- tier paint (tools/make-graphics.py --only tiers) recolours the saturated
-- paint bands of the body sprites.

local graphics = require("lib.graphics")

local looks = {}

local DIRECTIONS = {"north", "east", "south", "west"}

-- Frames of every sheet: frame size in pixels (64 per tile, drawn at scale
-- 0.5), shift in tiles per rendered direction, and screen points (tiles) of
-- the flame, chimney or window a light or smoke comes from. Written by
-- tools/models/petrochemistry_art.py (--lua); its --check compares the two.
local SHEETS = {
  ["gas-plant"] = {
    directions = {"north", "east", "south", "west"},
    body = {width = 336, height = 568, shift = {north = {0, -1.953125}, east = {0, -1.46875}, south = {0, -0.421875}, west = {0, -1.96875}}},
    shadow = {width = 708, height = 408, shift = {north = {2.90625, 0.109375}, east = {2.90625, 0.515625}, south = {2.203125, 0.46875}, west = {1.34375, 0.421875}}},
    anims = {
      flame = {kind = "glow", frames = 16, line_length = 8, width = 52, height = 76,
        shift = {north = {1.5625, -6.328125}, east = {1.546875, -3.203125}, south = {-1.5625, -3.203125}, west = {-1.546875, -6.328125}}},
    },
    points = {
      flame = {north = {1.546875, -6.296875}, east = {1.546875, -3.203125}, south = {-1.546875, -3.203125}, west = {-1.546875, -6.296875}},
    },
  },
  ["steam-cracker"] = {
    directions = {"north", "east", "south", "west"},
    body = {width = 332, height = 408, shift = {north = {0, -0.703125}, east = {0.03125, -0.78125}, south = {0.03125, -0.484375}, west = {0.03125, -0.78125}}},
    shadow = {width = 484, height = 360, shift = {north = {1.34375, 0.109375}, east = {1.171875, 0.140625}, south = {1.34375, 0.109375}, west = {0.9375, 0.21875}}},
    anims = {
    },
    points = {
      fire = {north = {0, -0.09375}, east = {-0.703125, -0.796875}, south = {0, -1.5}, west = {0.703125, -0.796875}},
    },
  },
  ["chlor-alkali-cell"] = {
    directions = {"north", "east"},
    body = {width = 204, height = 228, shift = {north = {0, -0.296875}, east = {0.03125, -0.109375}}},
    shadow = {width = 300, height = 232, shift = {north = {0.734375, 0.109375}, east = {0.421875, 0.109375}}},
    anims = {
    },
    points = {
      sight = {north = {0.59375, -0.0625}, east = {-0.875, -0.34375}},
    },
  },
  ["air-separator"] = {
    directions = {"north", "east"},
    body = {width = 332, height = 356, shift = {north = {0.015625, -0.296875}, east = {0.03125, -0.109375}}},
    shadow = {width = 388, height = 360, shift = {north = {1.265625, 0.109375}, east = {0.421875, 0.328125}}},
    anims = {
    },
    points = {
      cold = {north = {0.859375, -0.34375}, east = {-0.84375, -0.34375}},
    },
  },
  ["arc-furnace"] = {
    directions = {"north", "east"},
    body = {width = 204, height = 228, shift = {north = {0.046875, -0.296875}, east = {0.03125, -0.109375}}},
    shadow = {width = 388, height = 252, shift = {north = {1.421875, 0.21875}, east = {0.421875, 0.359375}}},
    anims = {
      arc = {kind = "glow", frames = 8, line_length = 8, width = 72, height = 76,
        shift = {north = {0.09375, -0.609375}, east = {-0.203125, -0.6875}}},
    },
    points = {
      fumes = {north = {1.125, -1.203125}, east = {-0.125, -0.203125}},
    },
  },
  ["oxygen-converter"] = {
    directions = {"north", "east"},
    body = {width = 204, height = 228, shift = {north = {0.03125, -0.296875}, east = {0.03125, -0.109375}}},
    shadow = {width = 384, height = 252, shift = {north = {1.375, 0.25}, east = {0.421875, 0.359375}}},
    anims = {
      sparks = {kind = "glow", frames = 8, line_length = 8, width = 100, height = 128,
        shift = {north = {0.578125, -0.59375}, east = {-0.609375, -0.609375}}},
    },
    points = {
      mouth = {north = {0.28125, -1.03125}, east = {-0.3125, -1.0625}},
    },
  },
  ["cooling-tower"] = {
    directions = {"north", "east"},
    body = {width = 204, height = 228, shift = {north = {0, -0.296875}, east = {0.03125, -0.109375}}},
    shadow = {width = 272, height = 232, shift = {north = {0.515625, 0.109375}, east = {0.421875, 0.046875}}},
    anims = {
      fan = {kind = "color", frames = 8, line_length = 8, width = 100, height = 104,
        shift = {north = {0.21875, -0.578125}, east = {-0.21875, -0.578125}}},
    },
    points = {
      steam = {north = {0.21875, -0.734375}, east = {-0.21875, -0.734375}},
    },
  },
}

local function merge(t, extra)
  for k, v in pairs(extra or {}) do t[k] = v end
  return t
end

-- Rendered direction and sheet column for game direction i (1 to 4): a
-- building drawn in two directions shows north for south and east for west.
local function rendered(sheet, i)
  local column = (i - 1) % #sheet.directions
  return sheet.directions[column + 1], column
end

local function file(key, suffix)
  return graphics.path("entity/" .. key .. "/" .. key .. suffix .. ".png")
end

-- One frame of a sheet with a frame per rendered direction.
local function still(key, suffix, part, column, dir, extra)
  return merge({
    filename = file(key, suffix), width = part.width, height = part.height, x = column * part.width, y = 0,
    shift = part.shift[dir], scale = 0.5,
  }, extra)
end

-- The frames of an animated part in direction `dir`.
local function moving(key, name, anim, dir, speed, extra)
  return merge({
    filename = file(key, "-" .. name .. "-" .. dir), width = anim.width, height = anim.height,
    frame_count = anim.frames, line_length = anim.line_length, shift = anim.shift[dir], scale = 0.5,
    animation_speed = speed,
  }, extra)
end

-- north_position, east_position... of a working visualisation at `point`.
local function positions(sheet, point, visualisation)
  for i, direction in ipairs(DIRECTIONS) do
    local dir = rendered(sheet, i)
    visualisation[direction .. "_position"] = sheet.points[point][dir]
  end
  return visualisation
end

-- The chemical plant's rising smoke (outer and inner), from `point`, tinted.
local function vanilla_smoke(sheet, point, tint)
  local out = {}
  local plant = data.raw["assembling-machine"]["chemical-plant"]
  for _, visualisation in pairs(plant and plant.graphics_set.working_visualisations or {}) do
    local animation = visualisation.animation
    if animation and animation.filename and string.find(animation.filename, "smoke", 1, true) then
      local copy = table.deepcopy(visualisation)
      copy.apply_recipe_tint = nil
      copy.animation.tint = tint
      table.insert(out, positions(sheet, point, copy))
    end
  end
  return out
end

-- graphics_set and icons of a building from its sheets. `look`: light =
-- {point, color, size, intensity, flicker}, speeds of the animated parts,
-- glow_flicker (the windows flicker like fire), smoke = {point, tint}.
local function model(key, look)
  return function()
    local sheet = SHEETS[key]
    local frames, colour_part = 1, nil
    for name, anim in pairs(sheet.anims) do
      if anim.kind == "color" then frames, colour_part = anim.frames, name end
    end
    local speed = colour_part and look.speeds[colour_part] or nil
    local still_frames = frames > 1 and {frame_count = 1, repeat_count = frames, animation_speed = speed} or {}
    local animation, glow = {}, {fadeout = true, effect = look.glow_flicker and "flicker" or nil}
    local parts = {}
    for name, anim in pairs(sheet.anims) do
      if anim.kind == "glow" then parts[name] = {fadeout = true} end
    end
    for i, direction in ipairs(DIRECTIONS) do
      local dir, column = rendered(sheet, i)
      local layers = {
        still(key, "", sheet.body, column, dir, still_frames),
        still(key, "-shadow", sheet.shadow, column, dir, merge({draw_as_shadow = true}, still_frames)),
      }
      if colour_part then
        table.insert(layers, moving(key, colour_part, sheet.anims[colour_part], dir, speed))
      end
      animation[direction] = {layers = layers}
      glow[direction .. "_animation"] = still(key, "-glow", sheet.body, column, dir,
        {draw_as_glow = true, blend_mode = "additive"})
      for name, visualisation in pairs(parts) do
        visualisation[direction .. "_animation"] = moving(key, name, sheet.anims[name], dir, look.speeds[name],
          {draw_as_glow = true, blend_mode = "additive"})
      end
    end
    local visualisations = {glow}
    for _, name in ipairs({"flame", "arc", "sparks"}) do
      if parts[name] then table.insert(visualisations, parts[name]) end
    end
    local light = look.light
    table.insert(visualisations, positions(sheet, light.point, {
      fadeout = true, effect = light.flicker and "flicker" or nil,
      light = {intensity = light.intensity, size = light.size, color = light.color},
    }))
    if look.smoke then
      for _, smoke in ipairs(vanilla_smoke(sheet, look.smoke.point, look.smoke.tint)) do
        table.insert(visualisations, smoke)
      end
    end
    return {animation = animation, working_visualisations = visualisations}, graphics.icon("duo-stars-" .. key)
  end
end

looks.buildings = {
  ["duo-stars-gas-plant"] = {graphics = model("gas-plant", {
    speeds = {flame = 0.4},
    light = {point = "flame", color = {r = 1, g = 0.55, b = 0.2}, size = 9, intensity = 0.6, flicker = true},
  })},
  ["duo-stars-steam-cracker"] = {graphics = model("steam-cracker", {
    speeds = {}, glow_flicker = true,
    light = {point = "fire", color = {r = 1, g = 0.5, b = 0.2}, size = 7, intensity = 0.45, flicker = true},
  })},
  ["duo-stars-chlor-alkali-cell"] = {graphics = model("chlor-alkali-cell", {
    speeds = {},
    light = {point = "sight", color = {r = 0.75, g = 1, b = 0.3}, size = 4, intensity = 0.3},
  })},
  ["duo-stars-air-separator"] = {graphics = model("air-separator", {
    speeds = {},
    light = {point = "cold", color = {r = 0.4, g = 0.7, b = 1}, size = 6, intensity = 0.4},
  })},
  ["duo-stars-arc-furnace"] = {graphics = model("arc-furnace", {
    speeds = {arc = 0.35},
    light = {point = "fumes", color = {r = 0.7, g = 0.45, b = 1}, size = 7, intensity = 0.6, flicker = true},
    smoke = {point = "fumes", tint = {r = 1, g = 0.55, b = 0.22, a = 0.9}},
  })},
  ["duo-stars-oxygen-converter"] = {graphics = model("oxygen-converter", {
    speeds = {sparks = 0.5},
    light = {point = "mouth", color = {r = 1, g = 0.6, b = 0.25}, size = 8, intensity = 0.6, flicker = true},
  })},
  ["duo-stars-cooling-tower"] = {graphics = model("cooling-tower", {
    speeds = {fan = 0.5},
    light = {point = "steam", color = {r = 0.8, g = 0.95, b = 1}, size = 3, intensity = 0.2},
    smoke = {point = "steam", tint = {r = 1, g = 1, b = 1, a = 1}},
  })},
}

-- Research pictures rendered from the models (tools/models/make.py
-- TECHNOLOGIES): research name -> 256 px picture.
looks.technologies = {}
for _, name in ipairs({"duo-stars-natural-gas", "duo-stars-brine-electrolysis", "duo-stars-steam-cracking",
    "duo-stars-air-separation", "duo-stars-nitric-acid", "duo-stars-oxygen-steelmaking", "duo-stars-glycol"}) do
  looks.technologies[name] = {{icon = graphics.path("technology/" .. name .. ".png"), icon_size = 256}}
end

--- Icons of the research `name` drawn from its building, or nil.
function looks.technology_icons(name)
  return looks.technologies[name] and table.deepcopy(looks.technologies[name])
end

--- Gives `proto` (a crafting machine) its look; returns the icons for its item.
function looks.apply(proto)
  local look = looks.buildings[proto.name]
  local icon_layers
  proto.graphics_set, icon_layers = look.graphics()
  proto.graphics_set_flipped = nil
  proto.water_reflection = nil  -- the vanilla building's reflection
  proto.icon = nil
  proto.icons = icon_layers
  return table.deepcopy(icon_layers)
end

return looks
