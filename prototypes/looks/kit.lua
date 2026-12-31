-- Helpers of the family looks (prototypes/looks/init.lua): sheets of the
-- renders of tools/models/families as Factorio sprites and graphics sets.

local graphics = require("lib.graphics")

local looks = {}

local DIRECTIONS = {"north", "east", "south", "west"}
looks.DIRECTIONS = DIRECTIONS

local function merge(t, extra)
  for k, v in pairs(extra or {}) do t[k] = v end
  return t
end
looks.merge = merge

--- Rendered direction and sheet column for game direction i (1 to 4): a
--- family rendered in one or two directions repeats them.
function looks.rendered(sheet, i)
  local column = (i - 1) % #sheet.directions
  return sheet.directions[column + 1], column
end

function looks.file(key, tier, suffix)
  return graphics.path("entity/families/" .. key .. "/" .. key .. "-" .. tier .. (suffix or "") .. ".png")
end

--- One frame of a sheet with a frame per rendered direction (body, shadow, glow).
function looks.still(key, tier, suffix, part, column, dir, extra)
  return merge({
    filename = looks.file(key, tier, suffix), width = part.width, height = part.height,
    x = column * part.width, y = 0, shift = part.shift[dir], scale = 0.5,
  }, extra)
end

--- The frames of an animated part in direction `dir`.
function looks.moving(key, tier, name, anim, dir, speed, extra)
  return merge({
    filename = looks.file(key, tier, "-" .. name .. "-" .. dir), width = anim.width, height = anim.height,
    frame_count = anim.frames, line_length = anim.line_length, shift = anim.shift[dir], scale = 0.5,
    animation_speed = speed,
  }, extra)
end

--- A sheet of a family with its own render (sheet.parts[name]): frames in
--- order, `extra` added (draw_as_shadow, repeat_count...). `pass`: nil,
--- "shadow" or "glow" (the file of that pass).
function looks.part(key, tier, sheet, name, pass, extra)
  local part = sheet.parts[name]
  local layer = {
    filename = looks.file(key, tier, "-" .. name .. (pass and ("-" .. pass) or "")),
    width = part.width, height = part.height, frame_count = part.frame_count, line_length = part.line_length,
    shift = part.shift, scale = 0.5,
  }
  if pass == "shadow" then layer.draw_as_shadow = true end
  if pass == "glow" then layer.draw_as_glow = true; layer.blend_mode = "additive" end
  return merge(layer, extra)
end

--- graphics_set of a crafting machine (assembling machine, furnace) from a
--- standard sheet: body and shadow (repeating while the colour animation
--- runs), the colour animated part, a working glow and the glowing animated
--- parts, and a light at the point `look.light.point`.
--- look = {speed = animation speed, light = {point, color, size, intensity}}
function looks.crafting_graphics(key, tier, sheet, look)
  look = look or {}
  local colour, frames = nil, 1
  for name, anim in pairs(sheet.anims) do
    if anim.kind == "color" then colour, frames = name, anim.frames end
  end
  local speed = look.speed or 0.5
  local still_frames = frames > 1 and {frame_count = 1, repeat_count = frames, animation_speed = speed} or {}
  local animation, glow = {}, {fadeout = true}
  local glows = {}
  for name, anim in pairs(sheet.anims) do
    if anim.kind == "glow" then glows[name] = {fadeout = true} end
  end
  for i, direction in ipairs(DIRECTIONS) do
    local dir, column = looks.rendered(sheet, i)
    local layers = {
      looks.still(key, tier, "", sheet.body, column, dir, still_frames),
      looks.still(key, tier, "-shadow", sheet.shadow, column, dir, merge({draw_as_shadow = true}, still_frames)),
    }
    if colour then table.insert(layers, looks.moving(key, tier, colour, sheet.anims[colour], dir, speed)) end
    animation[direction] = {layers = layers}
    glow[direction .. "_animation"] = looks.still(key, tier, "-glow", sheet.body, column, dir,
      {draw_as_glow = true, blend_mode = "additive"})
    for name, visualisation in pairs(glows) do
      visualisation[direction .. "_animation"] = looks.moving(key, tier, name, sheet.anims[name], dir, speed,
        {draw_as_glow = true, blend_mode = "additive"})
    end
  end
  local visualisations = {glow}
  for _, visualisation in pairs(glows) do table.insert(visualisations, visualisation) end
  local light = look.light
  if light and sheet.points then
    local v = {fadeout = true, light = {intensity = light.intensity or 0.4, size = light.size or 6,
      color = light.color or {r = 1, g = 0.9, b = 0.7}}}
    for i, direction in ipairs(DIRECTIONS) do
      local dir = looks.rendered(sheet, i)
      local points = sheet.points[dir]
      if points and points[light.point] then v[direction .. "_position"] = points[light.point] end
    end
    table.insert(visualisations, v)
  end
  return {animation = animation, working_visualisations = visualisations}
end

--- Where Alt mode draws the modules of a crafting machine: `y` tiles below its
--- centre, smaller than the game's (0.7 and 0.5). Their dark halo reaches 0.25
--- tile around them and hid the Duo stripes, which tell a machine at work
--- (tools/models/families/duo_lights.py).
function looks.module_icons(proto, y, scale)
  proto.icons_positioning = {
    {inventory_index = defines.inventory.crafter_modules, shift = {0, y}, scale = scale or 0.4},
  }
end

return looks
