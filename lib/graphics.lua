-- Data-stage helpers for the "tinted vanilla graphics" look.

local graphics = {}

graphics.tier_tints = {
  [1] = nil,                                   -- vanilla look
  [2] = {r = 1.00, g = 0.45, b = 0.40, a = 1},  -- red
  [3] = {r = 0.45, g = 0.70, b = 1.00, a = 1},  -- blue
  [4] = {r = 0.45, g = 1.00, b = 0.55, a = 1},  -- green
  [5] = {r = 0.80, g = 0.50, b = 1.00, a = 1},  -- purple
  [6] = {r = 1.00, g = 1.00, b = 1.00, a = 1},  -- white (brightened below)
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

--- Tinted icon with the tier number in the bottom-right corner.
function graphics.tier_icons(proto, tier)
  local icons = graphics.base_icons(proto)
  local tint = graphics.tier_tints[tier]
  if tint then
    for _, layer in pairs(icons) do layer.tint = tint end
  end
  table.insert(icons, {
    icon = "__base__/graphics/icons/signal/signal_" .. tier .. ".png",
    icon_size = 64,
    scale = 0.25,
    shift = {8, 8},
  })
  return icons
end

--- Tinted icon for a new material, based on an existing icon.
function graphics.tinted_icons(source_icon, tint, size)
  return {{icon = source_icon, icon_size = size or 64, tint = tint}}
end

return graphics
