-- Research bonuses that Factorio ties to one turret or one ammo category,
-- extended to the turrets of the mod. Runs in data-final-fixes, so it also
-- catches technologies added by other mods.
--   * "turret-attack" bonuses name a single turret (gun turret +110 % from
--     the physical projectile research): tiers 2 to 6 and the twin turret get
--     the same bonus, or a tier 2 gun turret would hit harder than a tier 1
--     only before that research.
--   * Laser damage and shooting speed research also apply to the plasma
--     turret, on top of its own infinite research.

-- Turrets that share the bonuses of a vanilla turret, besides its tiers.
local extra_turrets = {
  ["gun-turret"] = {"duo-stars-twin-turret", "duo-stars-twin-turret-boosted"},
}

-- Ammo categories whose research also applies to another one.
local shared_categories = {
  laser = {"duo-stars-plasma"},
}

local turret_types = {"ammo-turret", "electric-turret", "fluid-turret", "artillery-turret", "turret"}

local function turret_exists(name)
  for _, turret_type in pairs(turret_types) do
    if data.raw[turret_type] and data.raw[turret_type][name] then return true end
  end
  return false
end

--- Every turret that gets the bonuses of the vanilla turret `name`.
local function family(name)
  local list = {}
  for tier = 2, 6 do
    local tier_name = "duo-stars-" .. name .. "-" .. tier
    if turret_exists(tier_name) then table.insert(list, tier_name) end
  end
  for _, extra in pairs(extra_turrets[name] or {}) do
    if turret_exists(extra) then table.insert(list, extra) end
  end
  return list
end

for _, technology in pairs(data.raw.technology) do
  local effects = technology.effects
  if effects then
    -- What the technology already does, so nothing is added twice.
    local has = {}
    for _, effect in pairs(effects) do
      has[effect.type .. ":" .. tostring(effect.turret_id or effect.ammo_category)] = true
    end

    local added = {}
    for _, effect in pairs(effects) do
      if effect.type == "turret-attack" then
        for _, turret in pairs(family(effect.turret_id)) do
          if not has["turret-attack:" .. turret] then
            table.insert(added, {type = "turret-attack", turret_id = turret, modifier = effect.modifier})
          end
        end
      elseif (effect.type == "ammo-damage" or effect.type == "gun-speed") and shared_categories[effect.ammo_category] then
        for _, category in pairs(shared_categories[effect.ammo_category]) do
          if data.raw["ammo-category"][category] and not has[effect.type .. ":" .. category] then
            table.insert(added, {type = effect.type, ammo_category = category, modifier = effect.modifier})
          end
        end
      end
    end
    for _, effect in pairs(added) do table.insert(effects, effect) end
  end
end
