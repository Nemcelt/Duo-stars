-- Cendre, the lava flux of Vulcanus and the refining of gold on Nauvis: rivers
-- of magma within reach and pumped, who keeps the old recipes, every new recipe
-- made by a real machine, and gold that cools inside a machine without blocking it
-- (checked at tick 300).

local moon_kit = require("moon_kit")
local make, clear = moon_kit.make, moon_kit.clear

local cendre_test = {}

local CENDRE = "duo-stars-cendre"
local CRUCIBLE = {"duo-stars-gold-pouring", "duo-stars-gold-rekindling", "duo-stars-white-gold-circuit", "duo-stars-red-ember-core",
  "duo-stars-molten-slag-casting", "duo-stars-molten-slag-melting"}
-- Still made where players already lived.
local OLD = {"duo-stars-gold-casting", "duo-stars-gold-reheating", "duo-stars-hot-gold-circuit", "duo-stars-hot-ember-core"}
local REFINING = {["duo-stars-gold-solution"] = "chemical-plant", ["duo-stars-gold-recovery"] = "duo-stars-arc-furnace"}
local WHITE, RED, RAW = "duo-stars-white-gold", "duo-stars-red-gold", "duo-stars-raw-gold"
local MAGMA = "duo-stars-magma"

-- The magma nearest to the landing site; returns a pipe fed by an offshore pump on its bank.
local function river(report, surface)
  local near, nearest = math.huge, nil
  for _, tile in pairs(surface.find_tiles_filtered{name = MAGMA, position = {0, 0}, radius = 90}) do
    local distance = math.sqrt(tile.position.x ^ 2 + tile.position.y ^ 2)
    if distance < near then near, nearest = distance, tile.position end
  end
  report(nearest and near > 12 and near < 60, string.format("the nearest magma of Cendre is %.0f tiles from the landing site", near))
  for dx = -3, 3 do
    for dy = -3, 3 do
      for _, side in pairs({"north", "east", "south", "west"}) do
        local pump = {name = "offshore-pump", position = {nearest.x + dx + 0.5, nearest.y + dy + 0.5},
          direction = defines.direction[side], force = "player", build_check_type = defines.build_check_type.manual}
        if surface.can_place_entity(pump) then
          local outlet = surface.create_entity(pump).get_fluid_box_pipe_connections(1)[1].target_position
          return surface.create_entity{name = "pipe", position = outlet, force = "player"}
        end
      end
    end
  end
end

function cendre_test.setup(report, test)
  local cendre, nauvis = game.planets[CENDRE].surface, game.surfaces.nauvis
  for _, key in pairs({CENDRE, CENDRE .. "-2"}) do moon_kit.keeps_old_recipes(report, key, "duo-stars-gold-pouring") end
  local grows = {}
  for _, name in pairs({"duo-stars-gold-rekindling", "duo-stars-gold-reheating", "duo-stars-molten-slag-melting"}) do
    if prototypes.recipe[name].allowed_effects.productivity then table.insert(grows, name) end
  end
  local slag = prototypes.recipe["duo-stars-gold-pouring"].products[2]
  report(#grows == 0 and slag.ignored_by_productivity == slag.amount,
    "neither gold heated again, nor slag, nor the magma made of it grows with productivity" .. (#grows > 0 and (": " .. table.concat(grows, ", ")) or ""))
  test.pumped = river(report, cendre)
  -- Cendre has a look of its own (cendre-ground.lua): nothing of Vulcanus left.
  local missing, foreign = {}, {}
  for _, name in pairs({"duo-stars-basalt-columns", "duo-stars-magma-vent", "duo-stars-obsidian-blades", "duo-stars-cendre-rock"}) do
    if cendre.count_entities_filtered{name = name} == 0 then table.insert(missing, name) end
  end
  for _, kind in pairs({"crust", "ember", "ropes", "ash"}) do
    if cendre.count_tiles_filtered{name = "duo-stars-cendre-" .. kind} == 0 then table.insert(missing, kind) end
  end
  for _, rock in pairs(cendre.find_entities_filtered{type = "simple-entity"}) do
    if not string.find(rock.name, "^duo%-stars%-") then foreign[rock.name] = true end
  end
  report(#missing == 0 and not next(foreign), "Cendre has its four grounds, its rocks and its scenery, and no rock of the base game "
    .. table.concat(missing, ", ") .. serpent.line(foreign))

  moon_kit.exports(report, "duo-stars-ember-core", RAW, "metallurgic-science-pack", "duo-stars-lava-flux", "duo-stars-gold-wire")

  clear(cendre, {{80, 80}, {110, 100}}, "volcanic-ash-flats")
  test.gold = {}
  for index, recipe in ipairs(CRUCIBLE) do
    test.gold[recipe] = make(cendre, "duo-stars-ash-crucible", recipe, {79.5 + 4 * index, 83.5})
  end
  for index, recipe in ipairs(OLD) do
    test.gold[recipe] = make(cendre, "duo-stars-ash-crucible", recipe, {79.5 + 4 * index, 96.5})
  end
  -- A crucible that waits for circuits with gold about to cool.
  test.cooling = make(cendre, "duo-stars-ash-crucible", "duo-stars-white-gold-circuit", {83.5, 91.5})
  local input = test.cooling.get_inventory(defines.inventory.crafter_input)
  input.clear()
  input.insert{name = WHITE, count = 2, spoil_percent = 0.95}

  local vulcanus = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
  moon_kit.powered(vulcanus, 95, 90, "volcanic-ash-flats")
  test.gold["duo-stars-lava-flux"] = make(vulcanus, "foundry", "duo-stars-lava-flux", {95.5, 89.5})
  moon_kit.powered(nauvis, -465, -450, "concrete")
  local x = -468.5
  for recipe, machine in pairs(REFINING) do
    test.gold[recipe] = make(nauvis, machine, recipe, {x, -450.5})
    x = x + 7
  end
end

function cendre_test.runtime(report, test)
  local cooling = test.cooling
  -- The game moves what spoils in a machine to its output, where inserters take it.
  local red = cooling.get_output_inventory().get_item_count(RED)
  report(red == 2 and cooling.can_insert{name = WHITE, count = 1} and prototypes.item[RED].spoil_result.name == RAW,
    "white gold that cools in a crucible leaves its slot and comes out red, then raw (" .. red .. " of 2)")
  cooling.destroy()
  local pumped = test.pumped and test.pumped.valid and test.pumped.get_fluid_count(MAGMA) or 0
  report(pumped > 0, "an offshore pump on the bank gives magma (" .. math.floor(pumped) .. ")")
  moon_kit.check_made(report, test.gold, "every step of Cendre's gold, the lava flux and the gold refining is made by its machine")
end

return cendre_test
