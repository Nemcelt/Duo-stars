-- Chemical plant (tools/models/families/chemical_plant.py): the stirrer
-- drive turns and the glass tanks fill with the bubbling product, tinted
-- with the recipe colour, while it works.
--
-- Also `machine_graphics`, the crafting graphics_set used by the families of
-- the production set (refinery, centrifuge): like looks.crafting_graphics,
-- with every colour animation in the body, recipe-tinted colour parts and
-- flickering glows as working visualisations.

local looks = require("prototypes.looks.kit")

--- look = {speed, light = {point, color, size, intensity},
---         tint = {[anim name] = "primary" | "secondary" ...}  colour parts drawn while working, recipe-tinted
---         flicker = {[anim name] = true}                         glows with the burner flicker effect
---         always = {[anim name] = true}                          glows drawn even when idle
---         effect = "flicker"}                                     effect of the body glow (burners)
local function machine_graphics(key, tier, sheet, look)
  look = look or {}
  local tint, flicker, always = look.tint or {}, look.flicker or {}, look.always or {}
  local speed = look.speed or 0.5
  local frames = 1
  for name, anim in pairs(sheet.anims) do
    if anim.kind == "color" and not tint[name] then frames = math.max(frames, anim.frames) end
  end
  local still = frames > 1 and {frame_count = 1, repeat_count = frames, animation_speed = speed} or {}
  local animation = {}
  local glow = {fadeout = true, effect = look.effect}
  local parts = {}
  local names = {}
  for name in pairs(sheet.anims) do table.insert(names, name) end
  table.sort(names)
  for _, name in ipairs(names) do
    local anim = sheet.anims[name]
    if anim.kind == "glow" then
      parts[name] = {fadeout = true, effect = flicker[name] and "flicker" or nil, always_draw = always[name] or nil}
    elseif tint[name] then
      parts[name] = {apply_recipe_tint = tint[name]}
    end
  end
  for i, direction in ipairs(looks.DIRECTIONS) do
    local dir, column = looks.rendered(sheet, i)
    local layers = {
      looks.still(key, tier, "", sheet.body, column, dir, still),
      looks.still(key, tier, "-shadow", sheet.shadow, column, dir, looks.merge({draw_as_shadow = true}, still)),
    }
    for _, name in ipairs(names) do
      local anim = sheet.anims[name]
      if anim.kind == "color" and not tint[name] then
        table.insert(layers, looks.moving(key, tier, name, anim, dir, speed,
          anim.frames < frames and {repeat_count = frames / anim.frames} or nil))
      end
    end
    animation[direction] = {layers = layers}
    glow[direction .. "_animation"] = looks.still(key, tier, "-glow", sheet.body, column, dir,
      {draw_as_glow = true, blend_mode = "additive"})
    for name, v in pairs(parts) do
      local anim = sheet.anims[name]
      local extra = anim.kind == "glow" and {draw_as_glow = true, blend_mode = "additive"} or nil
      v[direction .. "_animation"] = looks.moving(key, tier, name, anim, dir, speed, extra)
    end
  end
  local visualisations = {glow}
  for _, name in ipairs(names) do
    if parts[name] then table.insert(visualisations, parts[name]) end
  end
  local light = look.light
  if light and sheet.points then
    local v = {fadeout = true, effect = light.flicker and "flicker" or nil,
      light = {intensity = light.intensity or 0.4, size = light.size or 6,
        color = light.color or {r = 1, g = 0.9, b = 0.7}}}
    for i, direction in ipairs(looks.DIRECTIONS) do
      local points = sheet.points[looks.rendered(sheet, i)]
      if points and points[light.point] then v[direction .. "_position"] = points[light.point] end
    end
    table.insert(visualisations, v)
  end
  return {animation = animation, working_visualisations = visualisations}
end

--- Fluid boxes keep their connections; the nozzles are in the model, so no vanilla pipe covers.
local function bare_fluid_boxes(proto)
  for _, box in pairs(proto.fluid_boxes or {}) do
    box.pipe_covers, box.pipe_covers_frozen, box.pipe_picture, box.pipe_picture_frozen = nil, nil, nil, nil
  end
end

return {
  line = "chemical-plant",
  machine_graphics = machine_graphics,
  bare_fluid_boxes = bare_fluid_boxes,
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = machine_graphics(key, tier, sheet, {
      speed = 0.5,
      tint = {liquid = "primary"},
      light = {point = "light", color = {r = 0.9, g = 0.95, b = 1}, size = 5, intensity = 0.3},
    })
    proto.graphics_set_flipped = nil
    looks.module_icons(proto, 0.6)  -- above the front stripes
    bare_fluid_boxes(proto)
  end,
}
