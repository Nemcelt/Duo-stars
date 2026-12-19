-- Duo Stars showcase (tools/showcase.ps1): builds scenes on a fresh map and,
-- once a player is connected with graphics, takes the pictures of the mod
-- portal page into script-output/showcase/. Never published.

local OUT = "showcase/"
local video = require("video")
local shots = {}  -- {file, surface, position, zoom, daytime}

local function shot(file, surface, position, zoom, daytime)
  table.insert(shots, {file = file, surface = surface.name, position = position, zoom = zoom, daytime = daytime or 0.0})
end

---------------------------------------------------------------- ground

--- Generates and empties a w x h area (no trees, rocks, cliffs, nests or
--- water), keeping the natural ground.
local function clear(surface, c, w, h)
  surface.request_to_generate_chunks(c, math.ceil(math.max(w, h) / 64) + 2)
  surface.force_generate_chunk_requests()
  local area = {{c.x - w / 2, c.y - h / 2}, {c.x + w / 2, c.y + h / 2}}
  for _, entity in pairs(surface.find_entities_filtered{area = area}) do
    if entity.valid and entity.type ~= "character" then entity.destroy() end
  end
  surface.destroy_decoratives{area = area}
  local tiles = {}
  for _, tile in pairs(surface.find_tiles_filtered{area = area, collision_mask = "water_tile"}) do
    table.insert(tiles, {name = "grass-1", position = tile.position})
  end
  if #tiles > 0 then surface.set_tiles(tiles, true) end
end

---------------------------------------------------------------- machines at work

local function pick_recipe(entity)
  local categories = entity.prototype.crafting_categories or {}
  local best
  for name, recipe in pairs(prototypes.recipe) do
    if categories[recipe.category] and not recipe.hidden and not recipe.parameter
        and not string.find(name, "recycling") and #recipe.ingredients > 0 and #recipe.products > 0 then
      local fluids = 0
      for _, ingredient in pairs(recipe.ingredients) do
        if ingredient.type == "fluid" then fluids = fluids + 1 end
      end
      for _, product in pairs(recipe.products) do
        if product.type == "fluid" then fluids = fluids + 1 end
      end
      local score = fluids * 10 + #recipe.ingredients
      if not best or score < best.score or (score == best.score and name < best.name) then
        best = {name = name, score = score, recipe = recipe}
      end
    end
  end
  return best and best.recipe
end

--- Gives the machine a recipe and enough ingredients to work for a while.
local function feed(entity)
  if not (entity and entity.valid) then return end
  pcall(function()
    if entity.type == "furnace" then
      entity.insert{name = "iron-ore", count = 50}
      return
    end
    if entity.type ~= "assembling-machine" then return end
    local recipe = pick_recipe(entity)
    if not recipe then return end
    entity.set_recipe(recipe.name)
    for _, ingredient in pairs(recipe.ingredients) do
      if ingredient.type == "item" then
        entity.insert{name = ingredient.name, count = math.max(1, ingredient.amount) * 20}
      else
        entity.insert_fluid{name = ingredient.name, amount = 2000,
          temperature = ingredient.minimum_temperature or ingredient.temperature}
      end
    end
  end)
end

local function place(surface, name, position, extra)
  if not prototypes.entity[name] then return nil end
  local spec = {name = name, position = position, force = "player", raise_built = true}
  for k, v in pairs(extra or {}) do spec[k] = v end
  local entity = surface.create_entity(spec)
  feed(entity)
  return entity
end

---------------------------------------------------------------- scenes

local function tier_names(first, key)
  local names = {}
  for tier = 1, 6 do
    names[tier] = first[tier] or ("duo-stars-" .. key .. "-" .. tier)
  end
  return names
end

--- Concrete under the scene, for a clean picture.
local function floor(surface, c, w, h)
  local tiles = {}
  for x = math.floor(c.x - w / 2), math.ceil(c.x + w / 2) do
    for y = math.floor(c.y - h / 2), math.ceil(c.y + h / 2) do
      table.insert(tiles, {name = "refined-concrete", position = {x, y}})
    end
  end
  surface.set_tiles(tiles, true)
end

--- Rows of the six tiers of a family, one row per family.
local function tier_rows(surface, c, rows, dx, dy)
  for r, names in ipairs(rows) do
    for i, name in ipairs(names) do
      place(surface, name, {c.x + (i - 3.5) * dx, c.y + (r - (#rows + 1) / 2) * dy})
    end
  end
end

local function scene_tiers(surface)
  local c = {x = -600, y = -600}
  clear(surface, c, 40, 24); floor(surface, c, 40, 24)
  tier_rows(surface, c, {
    tier_names({"assembling-machine-1", "assembling-machine-2", "assembling-machine-3"}, "assembling-machine"),
    tier_names({"lab"}, "lab"),
  }, 5, 6)
  shot("tiers.png", surface, c, 1.9)
end

local function scene_reactors(surface)
  local c = {x = -600, y = -540}
  clear(surface, c, 50, 24); floor(surface, c, 50, 24)
  tier_rows(surface, c, {tier_names({"nuclear-reactor"}, "nuclear-reactor")}, 7, 0)
  shot("reactors.png", surface, c, 1.35)
end

local function scene_defense(surface)
  local c = {x = -600, y = -480}
  clear(surface, c, 34, 20); floor(surface, c, 34, 20)
  tier_rows(surface, c, {
    tier_names({"gun-turret"}, "gun-turret"),
    tier_names({"laser-turret"}, "laser-turret"),
  }, 4, 4.5)
  shot("defense.png", surface, c, 2.4)
end

local function scene_petrochemistry(surface)
  local c = {x = -600, y = -400}
  clear(surface, c, 50, 30); floor(surface, c, 50, 30)
  local names = {"duo-stars-gas-plant", "duo-stars-steam-cracker", "duo-stars-chlor-alkali-cell", "duo-stars-air-separator",
                 "duo-stars-arc-furnace", "duo-stars-oxygen-converter", "duo-stars-cooling-tower", "duo-stars-alloy-furnace"}
  for i, name in ipairs(names) do
    local col, row = (i - 1) % 4, math.floor((i - 1) / 4)
    place(surface, name, {c.x + (col - 1.5) * 8, c.y + (row - 0.5) * 8})
  end
  shot("petrochemistry.png", surface, c, 1.85)
end

--- The Duo: two characters in their role armor, the aura between them.
local function scene_duo(surface)
  local c = {x = -600, y = -320}
  clear(surface, c, 30, 18); floor(surface, c, 30, 18)
  for i, name in ipairs({"duo-stars-assembling-machine-5", "duo-stars-lab-5", "duo-stars-assembling-machine-5"}) do
    place(surface, name, {c.x + (i - 2) * 5, c.y - 4})
  end
  local a = surface.create_entity{name = "character", position = {c.x - 1.2, c.y + 1}, force = "player"}
  local b = surface.create_entity{name = "character", position = {c.x + 1.2, c.y + 1}, force = "player"}
  storage.duo = {a = a, b = b}
  pcall(function()
    remote.call("duo-stars", "duo_test_actor", "show-a", a, "show-b")
    remote.call("duo-stars", "duo_test_actor", "show-b", b, "show-a")
    remote.call("duo-stars", "duo_choose_role", "show-a", "valkyrie")
    remote.call("duo-stars", "duo_choose_role", "show-b", "pilot")
    remote.call("duo-stars", "role_armor_wear", a, "valkyrie", 5)
    remote.call("duo-stars", "role_armor_wear", b, "pilot", 5)
  end)
  shot("duo.png", surface, {x = c.x, y = c.y - 1}, 3.2)
end

--- A train of coloured wagons on a straight track.
local function scene_trains(surface)
  local c = {x = -600, y = -250}
  clear(surface, c, 60, 12)
  for x = c.x - 34, c.x + 34, 2 do
    surface.create_entity{name = "straight-rail", position = {x, c.y + 1}, direction = defines.direction.east, force = "player"}
  end
  local function stock(name, x)
    return surface.create_entity{name = name, position = {x, c.y + 1}, direction = defines.direction.east,
      force = "player", raise_built = true}
  end
  local cargo = {"iron-ore", "copper-ore", "stone", "coal"}
  stock("locomotive", c.x + 17)
  for i, item in ipairs(cargo) do
    local wagon = stock("cargo-wagon", c.x + 17 - i * 7)
    if wagon then wagon.insert{name = item, count = 2000} end
  end
  local fluid = stock("fluid-wagon", c.x + 17 - (#cargo + 1) * 7)
  if fluid then pcall(fluid.insert_fluid, {name = "water", amount = 25000}) end
  shot("trains.png", surface, {x = c.x - 0.5, y = c.y + 1}, 1.4)
end

--- Titans and the Colossus.
local function scene_enemies(surface)
  local c = {x = -600, y = -180}
  clear(surface, c, 40, 24)
  local units = {
    {"duo-stars-boss", 0, 0},
    {"duo-stars-titan-biter", -7, -3}, {"duo-stars-titan-biter", -6, 4},
    {"duo-stars-titan-spitter", 7, -3}, {"duo-stars-titan-spitter", 6, 4},
  }
  for _, u in pairs(units) do
    if prototypes.entity[u[1]] then
      local unit = surface.create_entity{name = u[1], position = {c.x + u[2], c.y + u[3]}, force = "enemy"}
      -- Keep them in place for the picture.
      if unit then pcall(function() unit.commandable.set_command{type = defines.command.stop, ticks_to_wait = 100000} end) end
    end
  end
  shot("enemies.png", surface, c, 1.5)
end

--- Each moon, around its landing site, with its silo.
local function scene_moons()
  storage.silos = {}
  for _, moon in pairs({"lumen", "cendre", "ion", "muta", "givre"}) do
    local planet = game.planets["duo-stars-" .. moon]
    if planet then
      local surface = planet.surface or planet.create_surface()
      surface.request_to_generate_chunks({0, 0}, 4)
      surface.force_generate_chunk_requests()
      local silo = "duo-stars-" .. moon .. "-silo"
      if prototypes.entity[silo] then
        local spot = surface.find_non_colliding_position(silo, {0, 0}, 30, 1)
        if spot then surface.create_entity{name = silo, position = spot, force = "player"}; storage.silos[moon] = spot end
      end
      shot("moon-" .. moon .. ".png", surface, storage.silos[moon] or {x = 0, y = 0}, 1.3, 0.0)
    end
  end
end

---------------------------------------------------------------- run

script.on_init(function()
  local force = game.forces.player
  force.research_all_technologies()
  force.enable_all_recipes()
  force.set_cease_fire("enemy", true)
  game.forces.enemy.set_cease_fire("player", true)
  local nauvis = game.surfaces.nauvis
  nauvis.peaceful_mode = true
  for _, scene in pairs({scene_tiers, scene_reactors, scene_defense, scene_petrochemistry, scene_duo, scene_trains, scene_enemies}) do
    local ok, err = pcall(scene, nauvis)
    if not ok then log("showcase scene failed: " .. tostring(err)) end
  end
  local ok, err = pcall(scene_moons)
  if not ok then log("showcase moons failed: " .. tostring(err)) end
  ok, err = pcall(video.build, nauvis, {clear = clear, floor = floor, place = place, tier_names = tier_names})
  if not ok then log("showcase video scenes failed: " .. tostring(err)) end
  storage.shots = shots
  storage.start = game.tick
end)

local function take_all()
  for _, s in pairs(storage.shots or {}) do
    game.take_screenshot{surface = s.surface, position = s.position, resolution = {1920, 1080}, zoom = s.zoom,
                         daytime = s.daytime, path = OUT .. s.file, show_entity_info = false, anti_alias = true}
  end
end

script.on_event(defines.events.on_tick, function(event)
  if not storage.start or storage.finished or #game.connected_players == 0 then return end
  if storage.taken then
    -- Then the frames of the video, clip after clip.
    if video.tick(event.tick) then
      storage.finished = true
      helpers.write_file(OUT .. "done.txt", tostring(#(storage.shots or {})))
    end
    return
  end
  local since = event.tick - storage.start
  local duo = storage.duo
  if since == 240 and duo then
    -- Loop the role effects so they are on screen for the picture.
    pcall(remote.call, "duo-stars", "play_ability", duo.a, "valkyrie-forge", {seconds = 30})
    pcall(remote.call, "duo-stars", "play_ability", duo.b, "pilot-atelier", {seconds = 30})
    pcall(remote.call, "duo-stars", "play_ability", duo.a, "duo-aura", {seconds = 30})
  end
  if since >= 300 then
    storage.taken = true
    take_all()
  end
end)
