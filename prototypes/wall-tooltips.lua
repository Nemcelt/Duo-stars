-- Tooltips of walls and gates: health, bites a new one withstands and resistances (the game
-- hides those of walls), with the gain on the tier below in green. Runs in
-- data-final-fixes and reads the finished prototypes, so the figures are
-- always the real ones. The Factoriopedia lists health and resistances by
-- itself: only the bites are added there. Walls of planet add-ons are left alone.

local BITER = "behemoth-biter"
local TIERS = 6

local LINES = {wall = "stone-wall", gate = "gate"}  -- prototype type -> line

local function find(kind, tier)
  return data.raw[kind][tier == 1 and LINES[kind] or ("duo-stars-" .. LINES[kind] .. "-" .. tier)]
end

-- Damage of one bite, {amount, type}; nil if another mod changed the attack.
local function bite()
  local unit = data.raw.unit[BITER]
  local ammo = unit and unit.attack_parameters and unit.attack_parameters.ammo_type
  local action = ammo and ammo.action
  local delivery = action and action.action_delivery
  local effects = delivery and delivery.target_effects
  return effects and effects.type == "damage" and effects.damage or nil
end

local function resistance(proto, damage_type)
  for _, entry in pairs(proto.resistances or {}) do
    if entry.type == damage_type then return entry.decrease or 0, entry.percent or 0 end
  end
  return 0, 0
end

-- Hits a new wall takes before it falls; nil when the flat resistance stops
-- them (the game then uses another formula).
local function hits(proto, health, damage)
  local decrease, percent = resistance(proto, damage.type)
  local taken = (damage.amount - decrease) * (1 - percent / 100)
  return taken > 0 and math.ceil(health / taken) or nil
end

local function gain(text)
  return " [color=0.48,0.88,0.48]" .. text .. "[/color]"
end

local function difference(value, previous)
  return previous and value > previous and gain("+" .. (value - previous)) or ""
end

-- "6 / 30 %", or "80 %" without a flat part, then the gain in the same form.
local function resistance_text(decrease, percent, old_decrease, old_percent)
  local text = (decrease > 0 and (decrease .. " / ") or "") .. percent .. " %"
  if old_percent and (decrease > old_decrease or percent > old_percent) then
    -- Only the parts that grew.
    local parts = {}
    if decrease > old_decrease then table.insert(parts, "+" .. (decrease - old_decrease)) end
    if percent > old_percent then table.insert(parts, "+" .. (percent - old_percent) .. " %") end
    text = text .. gain(table.concat(parts, " / "))
  end
  return text
end

-- `make(multiplier)` gives the value for a health multiplier: normal quality,
-- then every other one.
local function by_quality(make)
  local values = {}
  for name, quality in pairs(data.raw.quality or {}) do
    if not quality.hidden then values[name] = make(quality.default_multiplier or (1 + 0.3 * quality.level)) end
  end
  return make(1), values
end

local damage = bite()

for kind in pairs(LINES) do for tier = 1, TIERS do
  local proto, previous = find(kind, tier), tier > 1 and find(kind, tier - 1) or nil
  if proto then
    local fields = {}
    local function add(name, value, quality_values)
      table.insert(fields, {name = name, value = value, quality_values = quality_values, order = #fields + 1,
        show_in_factoriopedia = name[1] == "duo-stars.wall-holds"})
    end

    add({"description.health"}, by_quality(function(multiplier)
      local health = math.floor(proto.max_health * multiplier + 0.5)
      return health .. difference(health, previous and math.floor(previous.max_health * multiplier + 0.5))
    end))
    if damage and hits(proto, proto.max_health, damage) then
      add({"duo-stars.wall-holds"}, by_quality(function(multiplier)
        local count = hits(proto, proto.max_health * multiplier, damage)
        local before = previous and hits(previous, previous.max_health * multiplier, damage)
        return {"", {"duo-stars.wall-holds-value", tostring(count), {"entity-name." .. BITER}}, difference(count, before)}
      end))
    end
    add({"description.resistances"}, {"duo-stars.wall-resistances-value"})
    for _, entry in pairs(proto.resistances or {}) do
      local decrease, percent = entry.decrease or 0, entry.percent or 0
      local old_decrease, old_percent
      if previous then old_decrease, old_percent = resistance(previous, entry.type) end
      add({"damage-type-name." .. entry.type}, resistance_text(decrease, percent, old_decrease, old_percent))
    end
    proto.custom_tooltip_fields = fields
  end
end end
