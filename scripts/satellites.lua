-- Satellites are small worlds: their map is limited so that a visit stays
-- short (2 to 3 hours the first time).

local satellites = {}

local MAP_SIZE = 1024 -- tiles, square

satellites.events = {
  [defines.events.on_surface_created] = function(event)
    local surface = game.get_surface(event.surface_index)
    if not (surface and surface.planet and string.find(surface.planet.name, "^duo%-stars%-")) then return end
    local settings = surface.map_gen_settings
    settings.width = MAP_SIZE
    settings.height = MAP_SIZE
    surface.map_gen_settings = settings
  end,
}

return satellites
