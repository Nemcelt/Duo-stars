-- Rocket silo (tools/models/families/rocket_silo.py): every sprite of the
-- silo (base, front, pit, doors, warning lamps, arms, machinery); the game
-- slides the doors and moves the arms. The steam puffs (working
-- visualisations 5 and 6) stay vanilla: they are smoke effects. The rocket
-- (rocket-silo-rocket) keeps its vanilla look.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

--- Vanilla working visualisation file -> {part, pass, animation speed}
local MACHINES = {
  ["crafting.png"] = {"crafting", nil, 0.3},
  ["crafting-light.png"] = {"crafting-light", "glow", 0.3},
  ["engine.png"] = {"engine", nil, 0.3},
  ["filter.png"] = {"filter", nil, 0.3},
}

return {
  entity = {type = "rocket-silo", name = "rocket-silo"},
  apply = function(proto, tier, sheet, key)
    local function still(name, pass, extra)
      return power.frame(key, tier, sheet, name, pass, 0, extra)
    end
    proto.base_day_sprite = still("base")
    proto.base_front_sprite = still("front")
    proto.shadow_sprite = still("shadow", "shadow")
    proto.hole_sprite = still("hole")
    proto.hole_light_sprite = still("hole-light", "glow", {tint = {1, 1, 1, 0}})
    proto.rocket_shadow_overlay_sprite = still("pit-shadow", nil, {tint = {1, 1, 1, 0.55}})
    proto.rocket_glow_overlay_sprite = still("pit-glow", "glow")
    proto.door_back_sprite = still("door-back")
    proto.door_front_sprite = still("door-front")
    for _, field in ipairs({"hole_frozen", "base_frozen", "door_back_frozen", "door_front_frozen", "base_front_frozen"}) do
      proto[field] = nil  -- no frozen variant of the remodel
    end
    -- the warning lamps, at the vanilla positions
    local lamp = sheet.parts["red-light"]
    for _, field in ipairs({"red_lights_back_sprites", "red_lights_front_sprites"}) do
      local layers = {}
      for _, old in ipairs(proto[field] and proto[field].layers or {}) do
        local s = old.shift or {0, 0}
        table.insert(layers, still("red-light", "glow", {shift = {s[1] + lamp.shift[1], s[2] + lamp.shift[2]}}))
      end
      proto[field] = {layers = layers}
    end
    proto.arm_01_back_animation = looks.part(key, tier, sheet, "arm-back", nil, {animation_speed = 0.3})
    proto.arm_02_right_animation = looks.part(key, tier, sheet, "arm-right", nil, {animation_speed = 0.3})
    proto.arm_03_front_animation = looks.part(key, tier, sheet, "arm-front", nil, {animation_speed = 0.3})
    proto.satellite_animation = looks.part(key, tier, sheet, "turbine", nil, {animation_speed = 0.4})
    if proto.robot_door then proto.robot_door.animation = looks.part(key, tier, sheet, "drone-door") end
    local gs = proto.graphics_set
    for _, v in pairs(gs and gs.working_visualisations or {}) do
      local file = v.animation and v.animation.filename or ""
      for name, machine in pairs(MACHINES) do
        if string.sub(file, -#name - 1) == "/" .. name then
          v.animation = looks.part(key, tier, sheet, machine[1], machine[2], {animation_speed = machine[3]})
        end
      end
    end
    if gs then gs.water_reflection = nil end
  end,
}
