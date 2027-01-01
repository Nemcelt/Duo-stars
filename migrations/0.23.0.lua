-- A Lumen already explored gets the new crystals, rocks and veins of light, and
-- loses the brown rocks of the base game.
local planet = game.planets["duo-stars-lumen"]
local surface = planet and planet.surface
if not surface then return end

local settings = surface.map_gen_settings
settings.autoplace_controls["rocks"] = nil
settings.autoplace_settings = planet.prototype.map_gen_settings.autoplace_settings
surface.map_gen_settings = settings

for _, rock in pairs(surface.find_entities_filtered{name = {"big-rock", "big-sand-rock"}}) do rock.destroy() end
surface.regenerate_entity({"duo-stars-light-crystal-cluster-rose", "duo-stars-light-crystal-cluster-cyan",
  "duo-stars-light-crystal-cluster-violet", "duo-stars-lumen-rock"})
surface.destroy_decoratives{name = {"small-rock", "tiny-rock", "medium-sand-rock", "small-sand-rock"}}
surface.regenerate_decorative({"duo-stars-lumen-pebbles", "duo-stars-lumen-vein-orange", "duo-stars-lumen-vein-magenta",
  "duo-stars-lumen-vein-blue"})
