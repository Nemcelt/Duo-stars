-- Launch looks of the satellite silos. Each look repaints a copy of the
-- vanilla silo and rocket (tints only: no extra sprite files for the silo
-- itself) and adds light effects drawn by tools/make-graphics.py
-- (graphics/entity/satellite-silo/). Effects are short explosions created by
-- the silo's state triggers and sprites of the rocket: nothing runs every
-- tick, so many launches at once stay cheap.

local graphics = require("lib.graphics")

local look = {}

local DIR = "entity/satellite-silo/"

local function path(file)
  return graphics.path(DIR .. file .. ".png")
end

-- Tints every non-glow sprite of the given silo fields.
local function tint_fields(proto, fields, tint)
  for _, field in pairs(fields) do
    if proto[field] then graphics.tint_sprites(proto[field], tint) end
  end
end

-- Sets `tint` on every sprite of `t`, glow layers included.
local function tint_all(t, tint)
  if type(t) ~= "table" then return end
  if t.filename or t.filenames or t.stripes then t.tint = tint end
  for key, value in pairs(t) do
    if key ~= "tint" and type(value) == "table" then tint_all(value, tint) end
  end
end

local SILO_BODY = {"base_day_sprite", "base_front_sprite", "door_back_sprite", "door_front_sprite", "hole_sprite",
  "arm_01_back_animation", "arm_02_right_animation", "arm_03_front_animation", "satellite_animation"}

-- A one-shot light effect: an additive animation and a light that fades out.
local function flash(params)
  data:extend({{
    type = "explosion",
    name = params.name,
    flags = {"not-on-map"},
    hidden = true,
    render_layer = params.render_layer or "air-object",
    animations = {{
      filename = path(params.file),
      width = params.frame[1],
      height = params.frame[2],
      frame_count = params.frames,
      line_length = params.line_length,
      animation_speed = params.speed or 0.5,
      scale = params.scale or 1,
      shift = params.shift,
      tint = params.tint,
      draw_as_glow = true,
      blend_mode = "additive",
    }},
    light = params.light,
    light_intensity_factor_initial = 1,
    light_intensity_factor_final = 0,
    light_size_factor_initial = params.light_grow and 0.5 or 1,
    light_size_factor_final = params.light_grow and 1.2 or 1,
    sound = params.sound,
  }})
  return {type = "create-entity", entity_name = params.name}
end

-- Common repaint: body tint, blinking lights, glow overlays recoloured by
-- tools/make-graphics.py (SILO_LIGHT), engine light, rocket body and flame.
local function repaint(silo, rocket, colors)
  local key = colors.key
  silo.hole_light_sprite.filename = path(key .. "-hole-light")
  silo.rocket_glow_overlay_sprite.filename = path(key .. "-rocket-glow")
  rocket.rocket_glare_overlay_sprite.filename = path(key .. "-rocket-glare")
  rocket.rocket_sprite.layers[2].filename = path(key .. "-rocket-emission")
  tint_fields(silo, SILO_BODY, colors.body)
  -- Blinking lights: soft dots in the satellite's colour instead of red.
  for _, field in pairs({"red_lights_back_sprites", "red_lights_front_sprites"}) do
    for _, layer in pairs(silo[field].layers) do
      layer.filename = path("light-dot")
      layer.tint = colors.light
      layer.draw_as_glow = true
      layer.blend_mode = "additive"
    end
  end
  silo.hole_light_sprite.tint = {1, 1, 1, 0}
  silo.base_engine_light = {intensity = 1, size = 40, shift = {0, 1.5}, color = colors.light}
  silo.base_light = nil

  local body, emission = rocket.rocket_sprite.layers[1], rocket.rocket_sprite.layers[2]
  body.tint = colors.rocket
  emission.tint = nil
  rocket.glow_light = {intensity = 1, size = 45, shift = {0, 1.5}, color = colors.light}
  tint_all(rocket.rocket_flame_animation, colors.flame)
  for _, field in pairs({"rocket_smoke_top1_animation", "rocket_smoke_top2_animation", "rocket_smoke_top3_animation",
                         "rocket_smoke_bottom1_animation", "rocket_smoke_bottom2_animation"}) do
    rocket[field].tint = colors.smoke
  end
end

---------------------------------------------------------------- Lumen
-- Dark and still at rest. When the launch is ordered, a ring of light wakes
-- the silo up; as the rocket rises the ring pulses again; when the arms let
-- go, a pillar of light shoots into the sky and the rocket climbs on a beam
-- of white-gold light, trailing sparkles instead of smoke.
local GOLD = {r = 1.0, g = 0.85, b = 0.5, a = 1}

function look.lumen(silo, rocket)
  repaint(silo, rocket, {
    key = "lumen",
    body = {r = 0.36, g = 0.35, b = 0.48, a = 1},
    rocket = {r = 0.62, g = 0.60, b = 0.78, a = 1},
    light = GOLD,
    flame = {r = 1, g = 1, b = 1, a = 1},
    smoke = {r = 1, g = 1, b = 1, a = 1},
  })
  silo.times_to_blink = 4
  silo.light_blinking_speed = 1 / (2 * 60)

  silo.alarm_trigger = flash{
    name = "duo-stars-lumen-silo-awakening", file = "lumen-ring", frame = {256, 160}, frames = 12, line_length = 6,
    speed = 0.25, shift = {0, 0.4}, render_layer = "lower-object-above-shadow",
    light = {intensity = 0.8, size = 24, color = GOLD},
  }
  silo.raise_rocket_trigger = flash{
    name = "duo-stars-lumen-silo-rise", file = "lumen-ring", frame = {256, 160}, frames = 12, line_length = 6,
    speed = 0.35, shift = {0, 0.4}, render_layer = "lower-object-above-shadow",
    light = {intensity = 1, size = 32, color = GOLD}, light_grow = true,
  }
  silo.clamps_off_trigger = {
    flash{
      name = "duo-stars-lumen-silo-pillar", file = "lumen-pillar", frame = {96, 640}, frames = 16, line_length = 8,
      speed = 0.3, shift = {0, -9.5},
      light = {intensity = 1, size = 70, color = GOLD, shift = {0, -4}}, light_grow = true,
    },
    flash{
      name = "duo-stars-lumen-silo-burst", file = "lumen-ring", frame = {256, 160}, frames = 12, line_length = 6,
      speed = 0.5, shift = {0, 0.4}, render_layer = "lower-object-above-shadow",
      light = {intensity = 1, size = 50, color = {r = 1, g = 0.95, b = 0.85}}, light_grow = true,
    },
  }

  -- The flame becomes a long beam of light under the rocket.
  rocket.rocket_flame_animation = {
    filename = path("lumen-beam"),
    width = 128, height = 384, frame_count = 8, line_length = 4, animation_speed = 0.5,
    scale = 1, shift = {-0.2, 13.2},
    draw_as_glow = true, blend_mode = "additive",
  }
  -- Sparkles of light instead of smoke (same frames as the vanilla smoke).
  for _, field in pairs({"rocket_smoke_top1_animation", "rocket_smoke_top2_animation", "rocket_smoke_top3_animation",
                         "rocket_smoke_bottom1_animation", "rocket_smoke_bottom2_animation"}) do
    local smoke = rocket[field]
    smoke.filename = path("lumen-sparkles")
    smoke.draw_as_glow = true
    smoke.blend_mode = "additive"
    smoke.tint = GOLD
  end
  rocket.glow_light = {intensity = 1, size = 70, shift = {0, 4}, color = GOLD}
end

--- A simpler look for the other satellites: repainted silo and rocket, a
--- flame and lights of the satellite's colour.
function look.tinted(colors)
  return function(silo, rocket)
    repaint(silo, rocket, colors)
  end
end

return look
