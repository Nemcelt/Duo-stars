-- Test-only checks run when tools/test-load.ps1 creates a map. Results are
-- written to script-output/duo-stars-selftest.txt; lines starting with
-- "FAIL" make the test script fail.

local lumen_test = require("lumen")
local cendre_test = require("cendre")
local ion_test = require("ion")
local muta_test = require("muta")
local givre_test = require("givre")
local moon_kit = require("moon_kit")

local lines = {}
local function report(ok, text) table.insert(lines, (ok and "OK   " or "FAIL ") .. text) end

local function count(surface, names)
  local found = {}
  for _, name in pairs(names) do
    found[name] = surface.count_entities_filtered{name = name}
  end
  return found
end

-- Owner's rule: a research never unlocks two tiers of the same building.
-- Buildings and equipment only (the stages of a project share their research).
local function tier_checks()
  local double, count_techs = {}, 0
  local mixed = {} -- researches of several pieces of equipment
  for name, technology in pairs(prototypes.technology) do
    local seen, pieces = {}, 0
    for _, effect in pairs(technology.effects) do
      local family, tier = nil, nil
      if effect.type == "unlock-recipe" then family, tier = string.match(effect.recipe, "^duo%-stars%-(.+)%-(%d)$") end
      local item = family and prototypes.item[effect.recipe]
      if item and (item.place_result or item.place_as_equipment_result) then
        if seen[family] and seen[family] ~= tier then table.insert(double, name) end
        seen[family] = tier
        if item.place_as_equipment_result then pieces = pieces + 1 end
      end
    end
    if pieces > 1 then table.insert(mixed, name) end
    if string.find(name, "^duo%-stars%-tier%-%d%-") then count_techs = count_techs + 1 end
  end
  local uneven = {}
  for name, character in pairs(prototypes.get_entity_filtered{{filter = "type", type = "character"}}) do
    local reach = character.reach_distance
    if character.build_distance ~= reach or character.reach_resource_distance ~= reach
      or character.drop_item_distance ~= reach then table.insert(uneven, name) end
  end
  report(#uneven == 0, "characters build, reach, mine and drop as far" .. (#uneven > 0 and (": " .. table.concat(uneven, ", ")) or ""))
  -- Owner's rule: no belt, underground, splitter or loader takes a fluid.
  local wet = {}
  for name, recipe in pairs(prototypes.recipe) do
    local product = recipe.main_product or recipe.products[1]
    local item = product and product.type == "item" and prototypes.item[product.name]
    local built = item and item.place_result
    if built and (built.type == "transport-belt" or built.type == "underground-belt" or built.type == "splitter"
      or built.type == "loader-1x1") then
      for _, ingredient in pairs(recipe.ingredients) do
        if ingredient.type == "fluid" then table.insert(wet, name) end
      end
    end
  end
  -- Owner's rule: a tier part (frame, board, trade part) never takes the one of
  -- the tier below.
  local stacked, parts = {}, 0
  for _, part in pairs({"frame", "board", "bearing", "valve-block", "stator", "refractory", "sight"}) do
    for tier = 2, 6 do
      local recipe = prototypes.recipe["duo-stars-" .. part .. "-" .. tier]
      parts = parts + (recipe and 1 or 0)
      for _, ingredient in pairs(recipe and recipe.ingredients or {}) do
        if string.find(ingredient.name, "duo-stars-" .. part .. "-", 1, true) then table.insert(stacked, recipe.name) end
      end
    end
  end
  report(parts == 35 and #stacked == 0, "no tier part takes the one of the tier below (" .. parts .. " parts)"
    .. (#stacked > 0 and (": " .. table.concat(stacked, ", ")) or ""))
  -- Robots fly much farther at each tier, on far less energy (config.robots).
  for _, line in pairs({"construction-robot", "logistic-robot"}) do
    local ranges, grows, last = {}, true, 0
    for tier = 1, 6 do
      local robot = prototypes.entity[tier == 1 and line or ("duo-stars-" .. line .. "-" .. tier)]
      local range = robot.get_max_energy() / robot.energy_per_move
      grows = grows and range > 1.9 * last
      last = range
      table.insert(ranges, string.format("%.0f", range))
    end
    report(grows, line .. ": tiles on one battery " .. table.concat(ranges, ", "))
  end
  local unequal, faster = {}, 0
  for name, technology in pairs(prototypes.technology) do
    local speed, battery = 0, 0
    for _, effect in pairs(technology.effects) do
      if effect.type == "worker-robot-speed" then speed = speed + effect.modifier end
      if effect.type == "worker-robot-battery" then battery = battery + effect.modifier end
    end
    if speed > 0 then faster = faster + 1 end
    if math.abs(speed - battery) > 1e-6 then table.insert(unequal, name) end
  end
  report(faster >= 7 and #unequal == 0, "researches of robot speed enlarge the battery as much (" .. faster .. ")"
    .. (#unequal > 0 and (": " .. table.concat(unequal, ", ")) or ""))
  -- A building made from a copy must not keep the tier name of its model.
  local named, twins = {}, {}
  for name, entity in pairs(prototypes.entity) do
    local label = entity.localised_name
    if type(label) == "table" and label[1] == "duo-stars.tier-name" and entity.items_to_place_this then
      local key = helpers.table_to_json(label)
      if named[key] then table.insert(twins, name .. " = " .. named[key]) end
      named[key] = name
    end
  end
  report(#twins == 0, "every building has its own tier name" .. (#twins > 0 and (": " .. table.concat(twins, ", ")) or ""))
  report(#wet == 0, "no belt takes a fluid" .. (#wet > 0 and (": " .. table.concat(wet, ", ")) or ""))
  report(#double == 0, "no research unlocks two tiers of a building (" .. count_techs .. " tier researches)"
    .. (#double > 0 and (": " .. table.concat(double, ", ")) or ""))
  report(#mixed == 0, "every piece of equipment has its own research per tier"
    .. (#mixed > 0 and (": " .. table.concat(mixed, ", ")) or ""))
end

-- The Duo (docs/DUO.md), with test actors: characters that play a role like a
-- player (no players on a test map). Layout, x from the spot: the valkyrie A
-- at 0, the pilot B at 18 (aura on, base reach 20); an assembler at 4 (A's
-- zone and Forge), a lab at -4 (stage 2: no lab bonus yet), an assembler at 38
-- (only in A's zone through B), an assembler at 80 (out of every zone), a
-- drill at -12 (B's zone through A).
local function duo_checks(test)
  local force = game.forces.player
  local function duo(name, ...) return remote.call("duo-stars", name, ...) end

  -- Prototypes: the Lien, the keys, nothing of the old system.
  local link_ok, link_text = true, {}
  for level, expected in pairs({[1] = {100, 1}, [2] = {300, 3}, [3] = {1000, 4}}) do
    local technology = prototypes.technology["duo-stars-link-" .. level]
    if not technology then
      link_ok = false
    else
      local with_icons = 0
      for _, effect in pairs(technology.effects) do
        if effect.type == "nothing" then with_icons = with_icons + 1 end
      end
      local count = technology.research_unit_count
      local packs = #technology.research_unit_ingredients
      table.insert(link_text, string.format("Lien %d: %d effects, %d x %d packs", level, with_icons, count, packs))
      if with_icons ~= 5 or packs ~= expected[2] then link_ok = false end
    end
  end
  report(link_ok and prototypes.technology["duo-stars-link-4"] == nil,
    "Lien 1-3 list their 5 effects (" .. table.concat(link_text, "; ") .. ")")
  local inputs = {"duo-stars-power-role", "duo-stars-power-beacon", "duo-stars-power-beacon-place", "duo-stars-power-sprint"}
  local inputs_ok = true
  for _, name in pairs(inputs) do inputs_ok = inputs_ok and prototypes.custom_input[name] ~= nil end
  report(inputs_ok, "the four Duo keys exist")
  local old = {"duo-stars-retraining", "duo-stars-mastery-1", "duo-stars-relief", "duo-stars-shared-satchel",
    "duo-stars-double-skill", "duo-stars-action-overdrive", "duo-stars-duo-energy-1"}
  local left = {}
  for _, name in pairs(old) do
    if prototypes.technology[name] then table.insert(left, name) end
  end
  if prototypes.item["duo-stars-armor-engineer-1"] then table.insert(left, "duo-stars-armor-engineer-1") end
  if prototypes.custom_input["duo-stars-recall"] then table.insert(left, "duo-stars-recall") end
  report(#left == 0, "the old Duo system is gone" .. (#left > 0 and (": " .. table.concat(left, ", ")) or ""))
  report(prototypes.equipment["duo-stars-swift-personal-roboport-equipment"] ~= nil
    and prototypes.equipment["duo-stars-charged-energy-shield-equipment"] ~= nil
    and prototypes.equipment["duo-stars-charged-energy-shield-equipment"].get_shield() >= 74,
    "pilot equipment variants exist (Swift robots, Charged shields)")
  do
    local plain = prototypes.equipment["personal-roboport-equipment"].logistic_parameters
    local swift = prototypes.equipment["duo-stars-swift-personal-roboport-equipment"].logistic_parameters
    report(swift.construction_radius == 3 * plain.construction_radius and swift.charging_energy == 3 * plain.charging_energy,
      string.format("Swift robots: construction radius %d -> %d, charging x%.1f", plain.construction_radius,
        swift.construction_radius, swift.charging_energy / plain.charging_energy))
  end
  do  -- a wall research also gives the gate of its tier, as strong as the wall
    local missing = {}
    for tier = 2, 6 do
      local wall, gate = prototypes.entity["duo-stars-stone-wall-" .. tier], prototypes.entity["duo-stars-gate-" .. tier]
      local unlocked = false
      for _, effect in pairs(prototypes.technology["duo-stars-tier-" .. tier .. "-stone-wall"].effects) do
        unlocked = unlocked or effect.recipe == "duo-stars-gate-" .. tier
      end
      local below = prototypes.entity[tier == 2 and "gate" or ("duo-stars-gate-" .. (tier - 1))]
      if not (gate and unlocked and gate.get_max_health() == wall.get_max_health() and below.next_upgrade == gate) then
        table.insert(missing, tier)
      end
    end
    report(#missing == 0, "gates 2 to 6 come with the walls, as strong, and upgrade in place"
      .. (#missing > 0 and (" (wrong: " .. table.concat(missing, ", ") .. ")") or ""))
  end

  -- Lien radius, from the research.
  local radii = {}
  for level = 0, 3 do
    for i = 1, 3 do force.technologies["duo-stars-link-" .. i].researched = i <= level end
    local link = duo("duo_link", force.name)
    table.insert(radii, link.radius == math.huge and "planet" or tostring(link.radius))
  end
  for i = 1, 3 do force.technologies["duo-stars-link-" .. i].researched = false end
  report(table.concat(radii, ",") == "20,40,80,planet", "the aura reach grows with the Lien (" .. table.concat(radii, ", ") .. ")")

  -- The test ground.
  local surface = game.surfaces.nauvis
  local spot = {x = -300, y = 300}
  surface.request_to_generate_chunks(spot, 4)
  surface.force_generate_chunk_requests()
  local floor = {}
  for x = -30, 100 do
    for y = -15, 15 do table.insert(floor, {name = "concrete", position = {spot.x + x, spot.y + y}}) end
  end
  surface.set_tiles(floor, true)
  for _, entity in pairs(surface.find_entities_filtered{area = {{spot.x - 30, spot.y - 15}, {spot.x + 100, spot.y + 15}}}) do
    if entity.valid and entity.type ~= "character" then entity.destroy() end
  end
  local function at(dx, dy) return {spot.x + dx, spot.y + dy} end
  local function machine(name, dx, dy)
    local entity = surface.create_entity{name = name, position = at(dx, dy), force = force}
    if entity and entity.type == "assembling-machine" then entity.set_recipe("iron-gear-wheel") end
    return entity
  end
  test.duo_near = machine("assembling-machine-2", 4, 4)
  -- The first machines of a game: they ignore beacons in the base game
  -- (prototypes/boost-receivers.lua).
  test.duo_early = {
    machine("assembling-machine-1", 4, -4), machine("stone-furnace", 0, -5), machine("steel-furnace", -4, -4),
  }
  -- A player's speed beacon must still not reach them; it does reach the assembling machine 2.
  test.duo_plain = {machine("assembling-machine-1", 88, 0), machine("stone-furnace", 88, 4)}
  test.duo_beaconed = machine("assembling-machine-2", 96, 0)
  machine("electric-energy-interface", 92, -3)
  machine("substation", 92, 5)
  machine("beacon", 92, 1).get_module_inventory().insert{name = "speed-module"}
  -- A long-handed inserter against a machine in the zone picks up at its centre,
  -- where the invisible beacon stands: it must take the products, not the module.
  local robbed = machine("assembling-machine-2", 10, -10)
  local at_robbed = robbed.position
  machine("electric-energy-interface", 15, -11)
  machine("substation", 15, -7)
  test.duo_robbed = {
    machine = robbed,
    inserter = surface.create_entity{name = "long-handed-inserter", position = {at_robbed.x, at_robbed.y + 2},
      direction = defines.direction.north, force = force},
    chest = surface.create_entity{name = "steel-chest", position = {at_robbed.x, at_robbed.y + 4}, force = force},
  }
  robbed.get_output_inventory().insert{name = "iron-gear-wheel", count = 5}
  test.duo_lab = machine("lab", -4, 4)
  test.duo_through = machine("assembling-machine-2", 38, 4)
  test.duo_far = machine("assembling-machine-2", 80, 4)
  for x = -14, -10 do
    for y = -2, 2 do surface.create_entity{name = "iron-ore", position = at(x, y), amount = 10000} end
  end
  test.duo_drill = machine("electric-mining-drill", -12, 0)

  local a = surface.create_entity{name = "character", position = at(0, 0), force = force}
  local b = surface.create_entity{name = "character", position = at(18, 0), force = force}
  test.duo_a, test.duo_b = a, b
  duo("duo_test_actor", "test-a", a, "test-b")
  duo("duo_test_actor", "test-b", b, "test-a")

  -- Role choice: once, final.
  local chosen = duo("duo_choose_role", "test-a", "valkyrie")
  local again = duo("duo_choose_role", "test-a", "pilot")
  local unknown = duo("duo_choose_role", "test-c", "engineer")
  duo("duo_choose_role", "test-b", "pilot")
  report(chosen and not again and not unknown and duo("duo_actor", "test-a").role == "valkyrie",
    "a role is chosen once and the choice is final")

  -- Stages follow the role armour.
  remote.call("duo-stars", "role_armor_wear", a, "valkyrie", 1)
  remote.call("duo-stars", "role_armor_wear", b, "pilot", 1)
  local stage_1 = duo("duo_actor", "test-a").stage
  remote.call("duo-stars", "role_armor_wear", a, "valkyrie", 3)
  local stage_2 = duo("duo_actor", "test-a").stage
  report(stage_1 == 1 and stage_2 == 2, "the role stage follows the armour (level 1: " .. stage_1 .. ", level 3: " .. stage_2 .. ")")

  -- Together: the aura and its bonuses; the zones.
  local zoned = duo("duo_tick", true)
  local actor_a, actor_b = duo("duo_actor", "test-a"), duo("duo_actor", "test-b")
  report(actor_a.aura and actor_b.aura and math.abs(actor_a.crafting - 0.45) < 0.001
    and math.abs(actor_a.running - 0.15) < 0.001 and math.abs(actor_b.crafting - 0.15) < 0.001,
    string.format("together, the aura gives its bonuses (valkyrie crafting %+.2f, running %+.2f; pilot crafting %+.2f)",
      actor_a.crafting, actor_a.running, actor_b.crafting))
  local boosted = function(entity) return duo("duo_zone_boosted", entity) end
  report(boosted(test.duo_near) and not boosted(test.duo_far) and not boosted(test.duo_lab),
    "the valkyrie's zone reaches the machine in range, not the one out of range nor a lab at stage 2 ("
      .. tostring(zoned) .. " in zones)")
  report(boosted(test.duo_through) and boosted(test.duo_drill),
    "with the aura on, each zone also works around the partner (machine and drill)")

  -- Apart: no aura.
  b.teleport(at(30, -8))
  duo("duo_tick", false)
  local apart = duo("duo_actor", "test-b")
  force.technologies["duo-stars-link-1"].researched = true
  duo("duo_tick", false)
  local with_link = duo("duo_actor", "test-b")
  force.technologies["duo-stars-link-1"].researched = false
  b.teleport(at(18, 0))
  report(not apart.aura and with_link.aura, string.format("31 tiles apart, the aura is off, and on with Lien 1 (%.0f tiles)",
    apart.distance or -1))

  -- Duo shield: recharges while together, then takes the damage first.
  for _ = 1, 10 do duo("duo_tick", false) end
  local before = duo("duo_actor", "test-a")
  a.damage(20, "enemy", "physical")
  local after = duo("duo_actor", "test-a")
  report(before.shield >= 49 and a.health >= a.max_health - 0.01 and after.shield < before.shield,
    string.format("the Duo shield absorbs damage (shield %.0f -> %.0f, health %.0f / %.0f)", before.shield, after.shield,
      a.health, a.max_health))
  a.health = a.max_health - 50
  duo("duo_tick", false)
  report(a.health > a.max_health - 50, string.format("the aura regenerates (%.0f / %.0f)", a.health, a.max_health))
  a.health = a.max_health

  -- Abilities.
  report(duo("duo_cast", "test-a", "forge") and not duo("duo_cast", "test-a", "forge")
    and surface.count_entities_filtered{name = "duo-stars-forge-beacon", position = test.duo_near.position, radius = 1} == 1,
    "Forge boosts the machine nearby, then waits for its cooldown")
  -- Its ring stays on the spot of the cast for the whole bonus, not on the player.
  local cast_at, rings = a.position, 0
  for _, object in pairs(rendering.get_all_objects("duo-stars")) do
    if object.type == "animation" and string.find(object.animation, "forge%-under") and object.time_to_live > 1700 then
      local target = object.target
      if not target.entity and target.position and math.abs(target.position.x - cast_at.x) < 0.01
        and math.abs(target.position.y - cast_at.y) < 0.01 then rings = rings + 1 end
    end
  end
  report(rings == 1, "the Forge ring stays on the ground where it was cast (" .. rings .. ")")
  report(not duo("duo_cast", "test-b", "forge"), "the pilot cannot use the Forge")
  report(duo("duo_cast", "test-b", "atelier"), "Express workshop is cast")
  local workshop = duo("duo_actor", "test-b")
  report(math.abs(workshop.crafting - ((1 + 0.15) * 10 - 1)) < 0.001,
    string.format("Express workshop: hand crafting x10 (modifier %+.2f)", workshop.crafting))
  local sprint = duo("duo_cast", "test-b", "sprint", {seconds = 3})
  local fast = duo("duo_actor", "test-b").running
  report(sprint and not duo("duo_cast", "test-b", "sprint") and math.abs(fast - ((1 + 0.15) * 3 - 1)) < 0.001,
    string.format("Sprint: running x3 (modifier %+.2f), then waits for its cooldown", fast))
  local placed = duo("duo_cast", "test-b", "beacon", {place = true})
  b.teleport(at(30, 8))
  local back = duo("duo_cast", "test-b", "beacon")
  local dx, dy = b.position.x - (spot.x + 18), b.position.y - spot.y
  report(placed and back and dx * dx + dy * dy < 4 and not duo("duo_cast", "test-b", "beacon"),
    string.format("the return beacon brings the pilot back (%.1f tiles off), then waits", math.sqrt(dx * dx + dy * dy)))

  -- Battering ram: the pilot's car takes no impact damage.
  local car = surface.create_entity{name = "car", position = at(18, -8), force = force}
  car.set_driver(b)
  local health = car.health
  car.damage(100, "enemy", "impact")
  report(car.health >= health - 0.01, string.format("the pilot's car takes no impact damage (%.0f -> %.0f)", health, car.health))
  car.set_driver(nil)
  car.destroy()
  b.teleport(at(18, 0))  -- together again for the runtime checks
end

local function duo_runtime(test)
  local near, far = test.duo_near, test.duo_far
  report(near and near.valid and near.speed_bonus >= 1.24 and far and far.valid and far.speed_bonus < 0.01,
    string.format("zone and Forge speed the machine up (speed bonus %.2f near, %.2f far)",
      near and near.valid and near.speed_bonus or -1, far and far.valid and far.speed_bonus or -1))
  for _, machine in pairs(test.duo_early) do
    report(machine.valid and machine.speed_bonus >= 1.24,
      string.format("zone and Forge speed the %s up (speed bonus %.2f)", machine.name, machine.speed_bonus))
  end
  local plain = 0
  for _, machine in pairs(test.duo_plain) do plain = math.max(plain, machine.speed_bonus) end
  report(plain < 0.01 and test.duo_beaconed.speed_bonus > 0.01,
    string.format("a player's speed beacon still leaves the first machines alone (speed bonus %.2f, assembling machine 2 %.2f)",
      plain, test.duo_beaconed.speed_bonus))
  local robbed = test.duo_robbed
  local products = robbed.chest.get_item_count("iron-gear-wheel")
  local stolen, held = 0, robbed.inserter.held_stack
  for _, beacon in pairs({"zone", "forge"}) do
    local module = "duo-stars-" .. beacon .. "-module"
    stolen = stolen + robbed.chest.get_item_count(module)
    if held.valid_for_read and held.name == module then stolen = stolen + 1 end
  end
  report(products > 0 and stolen == 0 and robbed.machine.speed_bonus >= 0.24,
    string.format("a long-handed inserter takes the products of a machine in the zone, not the hidden module (%d products, %d modules, speed bonus %.2f)",
      products, stolen, robbed.machine.speed_bonus))
  local running = remote.call("duo-stars", "duo_actor", "test-b").running
  report(running < 1, string.format("the sprint ends by itself (running modifier %+.2f)", running))
  local drill = test.duo_drill
  report(drill and drill.valid and drill.speed_bonus >= 0.24,
    string.format("the pilot's zone speeds the drill up (speed bonus %.2f)", drill and drill.valid and drill.speed_bonus or -1))
end

script.on_init(function()
  local nauvis = game.surfaces.nauvis
  nauvis.request_to_generate_chunks({0, 0}, 16)
  nauvis.force_generate_chunk_requests()

  local resources = {"duo-stars-lead-ore", "duo-stars-tin-ore", "duo-stars-quartz",
    "duo-stars-natural-gas-well", "duo-stars-brine-well"}
  for name, amount in pairs(count(nauvis, resources)) do
    report(amount > 0, "Nauvis has " .. name .. " (" .. amount .. " tiles)")
  end
  local brine = prototypes.entity["duo-stars-brine-well"].mineable_properties.products[1]
  report(brine.name == "duo-stars-brine" and brine.amount == 100, "a brine well gives 100 per cycle (" .. tostring(brine.amount) .. ")")
  local gas = prototypes.entity["duo-stars-natural-gas-well"].mineable_properties.products[1]
  report(gas.name == "duo-stars-natural-gas" and gas.amount == 30, "a natural gas well gives 30 per cycle (" .. tostring(gas.amount) .. ")")

  -- Deep deposits: none within 450 tiles of the spawn, some further out
  -- (more chunks for them: they are rare), and only tier 3+ mines them.
  nauvis.request_to_generate_chunks({0, 0}, 24)
  nauvis.force_generate_chunk_requests()
  local deep_ores = {"duo-stars-deep-iron-ore", "duo-stars-deep-copper-ore", "duo-stars-deep-lead-ore", "duo-stars-deep-tin-ore"}
  local deep_all = {"duo-stars-deep-crude-oil"}
  for _, name in pairs(deep_ores) do table.insert(deep_all, name) end
  local near = nauvis.count_entities_filtered{name = deep_all, position = {0, 0}, radius = 450}
  report(near == 0, "no deep deposit within 450 tiles of the spawn (" .. near .. ")")
  local found, total = {}, 0
  for _, name in pairs(deep_all) do
    local amount, tiles = 0, 0
    for _, entity in pairs(nauvis.find_entities_filtered{name = name}) do
      amount = amount + entity.amount
      tiles = tiles + 1
    end
    if name ~= "duo-stars-deep-crude-oil" then total = total + tiles end
    table.insert(found, string.format("%s %d tiles, %.0f per tile", name:gsub("duo%-stars%-deep%-", ""), tiles,
      tiles > 0 and amount / tiles or 0))
  end
  report(total > 0, "Nauvis has deep ores far out (" .. table.concat(found, "; ") .. ")")
  local function per_tile(name, area)
    local amount, tiles = 0, 0
    for _, entity in pairs(nauvis.find_entities_filtered{name = name, area = area}) do
      amount = amount + entity.amount
      tiles = tiles + 1
    end
    return tiles > 0 and amount / tiles or 0, tiles
  end
  local iron = per_tile("iron-ore")
  report(true, string.format("for comparison: iron ore %.0f per tile; lead ore near the spawn %.0f per tile",
    iron, per_tile("duo-stars-lead-ore", {{-150, -150}, {150, 150}})))
  local function mines(entity, category)
    local proto = prototypes.entity[entity]
    return proto ~= nil and proto.resource_categories[category] == true
  end
  report(mines("duo-stars-electric-mining-drill-3", "duo-stars-deep") and mines("duo-stars-electric-mining-drill-6", "duo-stars-deep")
    and not mines("duo-stars-electric-mining-drill-2", "duo-stars-deep") and not mines("electric-mining-drill", "duo-stars-deep")
    and mines("duo-stars-pumpjack-3", "duo-stars-deep-fluid") and not mines("duo-stars-pumpjack-2", "duo-stars-deep-fluid")
    and not mines("pumpjack", "duo-stars-deep-fluid"),
    "only tier 3+ electric mining drills and pumpjacks mine deep deposits")

  -- Every satellite generates land and its exclusive ore.
  for name, planet in pairs(game.planets) do
    if string.find(name, "^duo%-stars%-") then
      local surface = planet.surface or planet.create_surface()
      surface.request_to_generate_chunks({0, 0}, 5)
      surface.force_generate_chunk_requests()
      local ores = surface.count_entities_filtered{type = "resource"}
      local void = surface.count_tiles_filtered{area = {{-160, -160}, {160, 160}}, name = "out-of-map"}
      report(ores > 0, name .. " has resources (" .. ores .. " tiles)")
      report(void == 0, name .. " has no holes in its terrain (" .. void .. " void tiles)")
      report(surface.map_gen_settings.width == 2048, name .. " map is limited to 2048 tiles")
      if name == "duo-stars-givre" then
        local frozen = surface.count_tiles_filtered{area = {{-160, -160}, {160, 160}},
          name = {"snow-flat", "snow-crests", "snow-lumpy", "snow-patchy", "ice-rough", "ice-smooth"}}
        report(frozen > 320 * 320 * 0.9, name .. " is covered in snow and ice (" .. frozen .. " tiles)")
        report(surface.count_entities_filtered{name = "duo-stars-ice-deposit"} > 0, name .. " has ice to melt")
      end
    end
  end

  -- Satellite economies: from what can be mined on the satellite and the
  -- recipes allowed there, the rocket home and the basic buildings can be made.
  local function allowed_on(conditions, planet)
    local properties = planet.prototype.surface_properties or {}
    for _, condition in pairs(conditions or {}) do
      local value = properties[condition.property]
      if value == nil then value = prototypes.surface_property[condition.property].default_value end
      if (condition.min and value < condition.min) or (condition.max and value > condition.max) then return false end
    end
    return true
  end
  -- Survey probes: each survey needs its probe, launched from Nauvis.
  local probes_ok, probe_errors = true, {}
  for _, key in pairs({"lumen", "cendre", "ion", "muta", "givre"}) do
    local probe = "duo-stars-" .. key .. "-probe"
    local survey = prototypes.technology["duo-stars-" .. key .. "-survey"]
    local technology = prototypes.technology[probe]
    local recipe = prototypes.recipe[probe]
    local trigger = technology and technology.research_trigger
    local launched = trigger and (type(trigger.item) == "table" and trigger.item.name or trigger.item)
    local ok = survey and technology and recipe and survey.prerequisites[probe] ~= nil
      and trigger and trigger.type == "send-item-to-orbit" and launched == probe
      and technology.prerequisites["duo-stars-" .. key .. "-discovery"] ~= nil
      and allowed_on(recipe.surface_conditions, game.planets.nauvis)
    for planet_name, planet in pairs(game.planets) do
      if planet_name ~= "nauvis" and allowed_on(recipe and recipe.surface_conditions, planet) then
        ok = false
        table.insert(probe_errors, probe .. " can be made on " .. planet_name)
      end
    end
    if not ok then probes_ok = false table.insert(probe_errors, probe) end
  end
  report(probes_ok, "each survey needs its probe, made on Nauvis only and launched to orbit"
    .. (#probe_errors > 0 and (": " .. table.concat(probe_errors, ", ")) or ""))

  local AUTONOMY = {
    ["duo-stars-lumen"] = {"duo-stars-lumen-raw-silo", "duo-stars-raw-titanium", "rocket-part", "duo-stars-lumen-data", "duo-stars-prism",
      "duo-stars-flux-lantern", "stone-furnace", "burner-mining-drill", "electric-mining-drill", "transport-belt",
      "inserter", "assembling-machine-1", "medium-electric-pole", "steel-furnace"},
    ["duo-stars-cendre"] = {"duo-stars-cendre-raw-silo", "duo-stars-raw-gold", "duo-stars-ember-core", "rocket-part",
      "duo-stars-cendre-data", "duo-stars-ash-crucible", "duo-stars-ember-hearth", "stone-furnace", "burner-mining-drill",
      "electric-mining-drill", "transport-belt", "inserter", "assembling-machine-1", "medium-electric-pole"},
    ["duo-stars-muta"] = {"duo-stars-muta-raw-silo", "duo-stars-living-mutanium", "duo-stars-mutant-cortex", "rocket-part",
      "duo-stars-muta-data", "duo-stars-mutation-vat", "duo-stars-spore-burner", "stone-furnace", "burner-mining-drill",
      "electric-mining-drill", "transport-belt", "inserter", "assembling-machine-1", "medium-electric-pole"},
    ["duo-stars-ion"] = {"duo-stars-ion-raw-silo", "duo-stars-raw-silver", "duo-stars-silver-core", "rocket-part",
      "duo-stars-ion-data", "duo-stars-ion-coil", "duo-stars-ion-dynamo", "lightning-rod", "stone-furnace", "burner-mining-drill",
      "electric-mining-drill", "transport-belt", "inserter", "assembling-machine-1", "medium-electric-pole"},
    ["duo-stars-givre"] = {"duo-stars-givre-raw-silo", "duo-stars-raw-cryonite", "duo-stars-frost-core", "rocket-part",
      "duo-stars-givre-data", "duo-stars-cryo-forge", "duo-stars-methane-engine", "duo-stars-methane-brazier", "duo-stars-gas-brazier",
      "pipe", "stone-furnace", "burner-mining-drill", "electric-mining-drill", "transport-belt", "inserter", "assembling-machine-1",
      "medium-electric-pole"},
  }
  for name, needed in pairs(AUTONOMY) do
    local planet = game.planets[name]
    local surface = planet.surface
    local have = {}
    local mined = {}
    for _, entity in pairs(surface.find_entities_filtered{type = {"resource", "simple-entity"}}) do
      mined[entity.name] = true
    end
    for entity_name in pairs(mined) do
      for _, product in pairs(prototypes.entity[entity_name].mineable_properties.products or {}) do
        if product.type == "item" then have[product.name] = true end
      end
    end
    -- Magma, pumped from the rivers of Cendre (an offshore pump takes iron only).
    if surface.count_tiles_filtered{name = "duo-stars-magma", limit = 1} > 0 then have["duo-stars-magma"] = true end
    local sources = {}
    for item in pairs(have) do table.insert(sources, item) end
    table.sort(sources)
    local changed = true
    while changed do
      changed = false
      for recipe_name, recipe in pairs(prototypes.recipe) do
        if not string.find(recipe_name, "%-recycling$") and not recipe.parameter and not moon_kit.replaced(recipe_name)
          and allowed_on(recipe.surface_conditions, planet) then
          local ok = true
          for _, ingredient in pairs(recipe.ingredients) do
            if not have[ingredient.name] then ok = false break end
          end
          if ok then
            for _, product in pairs(recipe.products) do
              if not have[product.name] then
                have[product.name] = true changed = true
                -- White-hot gold turns red, then cold; wild mutanium rots.
                local later = product.type == "item" and prototypes.item[product.name].spoil_result
                while later do
                  have[later.name] = true
                  later = later.spoil_result
                end
              end
            end
          end
        end
      end
    end
    local missing = {}
    for _, item in pairs(needed) do
      if not have[item] then table.insert(missing, item) end
    end
    report(#missing == 0, name .. " is self-sufficient from " .. table.concat(sources, ", ")
      .. (#missing > 0 and (", missing: " .. table.concat(missing, ", ")) or ""))
  end

  -- What a satellite's research asks to mine stands on that satellite.
  for name in pairs(AUTONOMY) do
    for technology_name, technology in pairs(prototypes.technology) do
      local trigger = technology.research_trigger
      if trigger and trigger.type == "mine-entity" and technology_name:sub(1, #name + 1) == name .. "-" then
        local found = 0
        for _, target in pairs(trigger.entities or {trigger.entity}) do
          found = found + game.planets[name].surface.count_entities_filtered{name = type(target) == "string" and target or target.name}
        end
        report(found > 20, technology_name .. ": " .. found .. " to mine on " .. name)
      end
    end
  end

  -- Exclusive items are too heavy for rockets.
  local exclusive = prototypes.mod_data["duo-stars-exclusive-items"].data
  local light = true
  for item_name in pairs(exclusive) do
    if prototypes.item[item_name].weight <= 1000000 then light = false end
  end
  report(light and table_size(exclusive) > 0, "satellite items cannot be sent by rocket (" .. table_size(exclusive) .. " items)")
  -- Everything else made by the mod (metals, alloys, parts, tier buildings) fits in a rocket.
  local heavy = {}
  for item_name, item in pairs(prototypes.item) do
    if string.find(item_name, "^duo%-stars%-") and not exclusive[item_name] and not item.hidden
      and item.weight > 1000000 then
      table.insert(heavy, item_name)
    end
  end
  report(#heavy == 0, "every other Duo Stars item fits in a rocket (" .. #heavy .. " too heavy"
    .. (#heavy > 0 and (", first: " .. heavy[1]) or "") .. ")")
  -- Accumulators: 40 MJ at tier 1, 200 MJ at tier 6, emptied in 100 s.
  for name, megajoules in pairs({accumulator = 40, ["duo-stars-accumulator-6"] = 200}) do
    local source = prototypes.entity[name].electric_energy_source_prototype
    local flow = source.get_output_flow_limit() * 60
    report(math.abs(source.buffer_capacity - megajoules * 1e6) < 1 and math.abs(flow - megajoules * 1e4) < 1,
      name .. " stores " .. source.buffer_capacity / 1e6 .. " MJ, gives " .. flow / 1e3 .. " kW")
  end
  -- The tier 6 rocket turret (siege turret) outranges normal behemoth and titan worms.
  local rocket_range = prototypes.entity["duo-stars-rocket-turret-6"].attack_parameters.range
  local worm_ranges = {}
  for _, worm in pairs({"big-worm-turret", "behemoth-worm-turret", "duo-stars-titan-worm"}) do
    table.insert(worm_ranges, string.format("%.1f", prototypes.entity[worm].attack_parameters.range))
  end
  report(rocket_range > tonumber(worm_ranges[2]) and rocket_range > tonumber(worm_ranges[3]),
    "tier 6 rocket turret outranges the worms (" .. rocket_range .. " > " .. table.concat(worm_ranges, ", ") .. ")")
  -- Trains reach the far patches of a satellite on its own fuels.
  local locomotive = prototypes.entity.locomotive.burner_prototype.fuel_categories
  local fuels, refused = 0, {}
  for item_name in pairs(exclusive) do
    local item = prototypes.item[item_name]
    if item.fuel_value > 0 then
      fuels = fuels + 1
      local burns = false
      for _, category in pairs(item.fuel_categories) do
        if locomotive[category] then burns = true end
      end
      if not burns then table.insert(refused, item_name) end
    end
  end
  report(fuels > 0 and #refused == 0, "locomotives burn every satellite fuel (" .. fuels .. " fuels"
    .. (#refused > 0 and (", refused: " .. table.concat(refused, ", ")) or "") .. ")")
  report(game.surfaces["duo-stars-lumen"].count_entities_filtered{name = "duo-stars-light-crystal-cluster"} > 20,
    "duo-stars-lumen is covered in light crystals")

  -- Every Duo Stars recipe must be reachable through a technology or enabled at start.
  local unlocked = {}
  for _, technology in pairs(prototypes.technology) do
    for _, effect in pairs(technology.effects) do
      if effect.type == "unlock-recipe" then unlocked[effect.recipe] = true end
    end
  end
  local orphans = {}
  for name, recipe in pairs(prototypes.recipe) do
    if string.find(name, "^duo%-stars%-") and not recipe.hidden and not string.find(name, "%-recycling$")
      and not moon_kit.replaced(name) and not unlocked[name] and not game.forces.player.recipes[name].enabled then
      table.insert(orphans, name)
    end
  end
  report(#orphans == 0, "every Duo Stars recipe is unlockable" .. (#orphans > 0 and (": " .. table.concat(orphans, ", ")) or ""))

  -- Fluids travel by rocket in barrels: the base game makes them only if the
  -- empty barrel keeps a singular icon (base/data-updates.lua).
  local barrels_missing = {}
  for _, fluid in pairs({"water", "crude-oil", "light-oil", "heavy-oil", "petroleum-gas", "sulfuric-acid", "lubricant"}) do
    if not (prototypes.item[fluid .. "-barrel"] and unlocked[fluid .. "-barrel"] and unlocked["empty-" .. fluid .. "-barrel"]) then
      table.insert(barrels_missing, fluid)
    end
  end
  -- A barrel gives back exactly what it took, at every difficulty.
  local barrel_wrong, barrel_count = {}, 0
  for fluid in pairs(prototypes.fluid) do
    local fill, empty = prototypes.recipe[fluid .. "-barrel"], prototypes.recipe["empty-" .. fluid .. "-barrel"]
    if fill and empty then
      barrel_count = barrel_count + 1
      local function amounts(list)
        local found = {}
        for _, entry in pairs(list) do found[entry.type] = entry.amount end
        return found.fluid == 500 and found.item == 1
      end
      if not (amounts(fill.ingredients) and amounts(empty.products) and fill.products[1].amount == 1) then
        table.insert(barrel_wrong, fluid)
      end
    end
  end
  report(barrel_count > 0 and #barrel_wrong == 0, "barrels take and give back 500 (" .. barrel_count .. " fluids"
    .. (#barrel_wrong > 0 and "; wrong: " .. table.concat(barrel_wrong, ", ") or "") .. ")")
  report(#barrels_missing == 0, "fluid barrels exist and are unlocked"
    .. (#barrels_missing > 0 and (": none for " .. table.concat(barrels_missing, ", ")) or ""))

  -- Underground belts: 50 tiles at tier 1, 5 more per tier.
  local undergrounds = {"underground-belt", "fast-underground-belt", "express-underground-belt", "turbo-underground-belt",
    "duo-stars-underground-belt-5", "duo-stars-underground-belt-6"}
  local ranges = {}
  local ranges_ok = true
  for tier, name in pairs(undergrounds) do
    local range = prototypes.entity[name].max_underground_distance
    table.insert(ranges, tostring(range))
    if range ~= 45 + 5 * tier then ranges_ok = false end
  end
  report(ranges_ok, "underground belt ranges are 50 to 75 (" .. table.concat(ranges, ", ") .. ")")

  -- Storage tanks: 25,000 more fluid at each tier.
  local volumes = {}
  local volumes_ok = true
  for tier = 1, 6 do
    local tank = prototypes.entity[tier == 1 and "storage-tank" or "duo-stars-storage-tank-" .. tier]
    local volume = tank.get_fluid_capacity()
    table.insert(volumes, tostring(volume))
    if volume ~= 25000 * tier then volumes_ok = false end
  end
  report(volumes_ok, "storage tanks hold 25000 to 150000 (" .. table.concat(volumes, ", ") .. ")")

  -- Rocket part cost levels add up to +100 % productivity, i.e. half price.
  local rocket_bonus = 0
  for level = 1, 5 do
    for _, effect in pairs(prototypes.technology["duo-stars-rocket-cost-" .. level].effects) do
      if effect.type == "change-recipe-productivity" then rocket_bonus = rocket_bonus + effect.change end
    end
  end
  report(math.abs(rocket_bonus - 1) < 0.001, "rocket cost levels give +100 % productivity (" .. rocket_bonus .. ")")

  -- Ore washing: five levels of +10 % take one ore from 1.5 to 2.25 plates;
  -- soda also comes alone, without the chlorine of the cell.
  local wash_force = game.forces.player
  local wash_ok, wash_yields = true, {}
  for _, ore in ipairs({"iron", "copper", "lead", "tin"}) do
    local wash = wash_force.recipes["duo-stars-" .. ore .. "-concentrate"]
    local before = wash.productivity_bonus
    for level = 1, 5 do wash_force.technologies["duo-stars-ore-washing-yield-" .. level].researched = true end
    local smelting = prototypes.recipe["duo-stars-" .. ore .. "-concentrate-smelting"]
    local plates = (1 + wash.productivity_bonus) * smelting.products[1].amount / smelting.ingredients[1].amount
    for level = 5, 1, -1 do wash_force.technologies["duo-stars-ore-washing-yield-" .. level].researched = false end
    wash_ok = wash_ok and math.abs(before) < 1e-6 and math.abs(plates - 2.25) < 1e-6 and math.abs(wash.productivity_bonus) < 1e-6
    table.insert(wash_yields, string.format("%s %.2f", ore, plates))
  end
  report(wash_ok and prototypes.technology["duo-stars-ore-washing-yield-6"] == nil,
    "five levels of washing yield give 2.25 plates (" .. table.concat(wash_yields, ", ") .. ")")
  local soda = prototypes.recipe["duo-stars-stone-soda"]
  local soda_unlocked = false
  for _, effect in pairs(prototypes.technology["duo-stars-ore-washing"].effects) do
    soda_unlocked = soda_unlocked or effect.recipe == "duo-stars-stone-soda"
  end
  report(#soda.products == 1 and soda.products[1].name == "duo-stars-caustic-soda" and soda_unlocked,
    "brine and stone give soda alone, with the washing research")

  -- Recycling follows the usual recipe, not a moon's nor another way.
  local function recycled(name)
    local names = {}
    for _, product in pairs(prototypes.recipe[name .. "-recycling"].products) do names[#names + 1] = product.name end
    table.sort(names)
    return table.concat(names, " ")
  end
  report(recycled("electronic-circuit") == "copper-cable duo-stars-tin-wire iron-plate" and recycled("copper-cable") == "copper-plate"
    and recycled("duo-stars-glass") == "duo-stars-quartz", "recycled circuits give " .. recycled("electronic-circuit"))

  -- Other ways to make common things: each comes with its research, in a real
  -- machine, and the usual recipe stays.
  for name, other in pairs({
    ["duo-stars-nitrogen-cable"] = {"copper-cable", "duo-stars-air-separation", "assembling-machine-2"},
    ["duo-stars-etched-circuit"] = {"electronic-circuit", "duo-stars-nitric-acid", "assembling-machine-2"},
    ["duo-stars-soda-glass"] = {"duo-stars-glass", "duo-stars-brine-electrolysis", "duo-stars-alloy-furnace"},
    ["duo-stars-oxygen-acid"] = {"sulfuric-acid", "duo-stars-air-separation", "chemical-plant"},
  }) do
    local recipe, usual = prototypes.recipe[name], prototypes.recipe[other[1]]
    local unlocked = false
    for _, effect in pairs(prototypes.technology[other[2]].effects) do unlocked = unlocked or effect.recipe == name end
    nauvis.set_tiles({{name = "concrete", position = {300, 300}}}, true)
    local machine = nauvis.create_entity{name = other[3], position = {300, 300}, force = "player"}
    local player_recipe = game.forces.player.recipes[name]
    local was = player_recipe.enabled
    player_recipe.enabled = true
    machine.set_recipe(name)
    for _, ingredient in pairs(recipe.ingredients) do
      if ingredient.type == "fluid" then machine.insert_fluid{name = ingredient.name, amount = ingredient.amount}
      else machine.insert{name = ingredient.name, count = ingredient.amount} end
    end
    local set = machine.get_recipe()
    local filled = machine.get_fluid_count() > 0
    machine.destroy()
    player_recipe.enabled = was
    report(unlocked and usual ~= nil and recipe.products[1].name == other[1] and set ~= nil and set.name == name and filled,
      name .. ": another way to make " .. other[1] .. ", in " .. other[3] .. ", with " .. other[2])
  end

  -- Buildings and Duo checks, run directly through the remote interface (no
  -- players on a test map). Effects that need a few ticks are checked in on_nth_tick.
  local force = game.forces.player
  local function place(name, position)
    nauvis.set_tiles({{name = "concrete", position = position}}, true)
    return nauvis.create_entity{name = name, position = position, force = force, raise_built = true}
  end
  local test = {}

  -- The world the mission and reward checks below rely on: a working
  -- machine, a powered network and a research in progress.
  test.machine = place("assembling-machine-2", {40, 40})
  test.machine.set_recipe("iron-gear-wheel")
  test.engine = place("steam-engine", {60, 40})
  place("small-electric-pole", {57, 40})
  force.technologies["automation-science-pack"].researched = true
  force.add_research("automation")

  -- The game keeps players out of the platforms until a research unlocks the
  -- trip. Lumen comes before every planet: its discovery must be the one.
  local lumen_tech = force.technologies["duo-stars-lumen-discovery"]
  local lumen_was = lumen_tech.researched
  lumen_tech.researched = true
  report(force.unlock_travel_to_space_platforms, "discovering Lumen lets players travel to space platforms")
  lumen_tech.researched = lumen_was

  report(not prototypes.recipe["long-handed-inserter"].hidden and force.recipes["long-handed-inserter"] ~= nil,
    "the long-handed inserter is in the game")

  -- Pipe sockets go with the fluid boxes: an assembling machine must have none
  -- without a recipe, or with a recipe that needs no fluid (owner's rule).
  local dry_wrong = {}
  for _, name in pairs({"assembling-machine-2", "assembling-machine-3", "duo-stars-assembling-machine-4",
      "duo-stars-assembling-machine-5", "duo-stars-assembling-machine-6"}) do
    local machine = place(name, {40, 60})
    local idle = machine.fluids_count
    machine.set_recipe("iron-gear-wheel")
    local dry = machine.fluids_count
    machine.set_recipe("electric-engine-unit")
    local wet = machine.fluids_count
    if idle ~= 0 or dry ~= 0 or wet == 0 then
      table.insert(dry_wrong, name .. " " .. idle .. "/" .. dry .. "/" .. wet)
    end
    machine.destroy()
  end
  report(#dry_wrong == 0, "assembling machines have a pipe socket only for a recipe with a fluid"
    .. (#dry_wrong > 0 and (": " .. table.concat(dry_wrong, ", ")) or ""))

  tier_checks()
  local duo_ok, duo_error = pcall(duo_checks, test)
  report(duo_ok, "the Duo checks run" .. (duo_ok and "" or (": " .. tostring(duo_error))))

  -- A loader stopped by a green wire: its condition (no signal A) is false.
  -- The second one is free: it empties its chest.
  test.loaders = {}
  for index, y in ipairs({70, 74}) do
    local chest = place("steel-chest", {40, y})
    nauvis.set_tiles({{name = "concrete", position = {41, y}}, {name = "concrete", position = {42, y}}}, true)
    local loader = nauvis.create_entity{name = "duo-stars-loader-1", position = {41, y}, direction = defines.direction.east,
      type = "output", force = force, raise_built = true}
    for x = 42, 45 do
      nauvis.set_tiles({{name = "concrete", position = {x, y}}}, true)
      nauvis.create_entity{name = "transport-belt", position = {x, y}, direction = defines.direction.east, force = force}
    end
    if index == 1 then
      local source = place("constant-combinator", {41, y - 2})
      source.get_or_create_control_behavior().get_section(1).set_slot(1, {value = {type = "virtual", name = "signal-A", quality = "normal"}, min = 1})
      local green = defines.wire_connector_id.circuit_green
      report(loader.get_wire_connector(green, true).connect_to(source.get_wire_connector(green, true)), "a loader takes a green wire")
      local behavior = loader.get_or_create_control_behavior()
      behavior.circuit_enable_disable = true
      behavior.circuit_condition = {first_signal = {type = "virtual", name = "signal-A"}, comparator = "=", constant = 0}
    end
    test.loaders[index] = {chest = chest, loader = loader}  -- filled at tick 60, once the wire carries its signal
  end

  -- Binary turret against a biter, on its stored energy alone.
  local spot = nauvis.find_non_colliding_position("duo-stars-binary-turret", {160, 40}, 30, 1)
  test.binary = nauvis.create_entity{name = "duo-stars-binary-turret", position = spot, force = force}
  report(test.binary ~= nil, "a Binary turret can be placed")
  if test.binary then
    test.binary.energy = 16e6
    local biter_spot = nauvis.find_non_colliding_position("medium-biter", {spot.x, spot.y + 25}, 10, 0.5)
    test.biter = nauvis.create_entity{name = "medium-biter", position = biter_spot, force = "enemy"}
  end
  -- Boosted twin turrets with nobody around: they all swap back in the same
  -- update, checked in on_nth_tick. Swapping inside the loop over them broke it
  -- ("invalid key to 'next'") now and then; this many made it fail every time.
  test.twins = 1500
  local range = game.create_surface("selftest-twin-turrets", {width = 200, height = 200, default_enable_all_autoplace_controls = false})
  range.request_to_generate_chunks({0, 0}, 3)
  range.force_generate_chunk_requests()
  local floor = {}
  for x = -65, 65 do
    for y = -65, 65 do table.insert(floor, {name = "concrete", position = {x, y}}) end
  end
  range.set_tiles(floor)
  for index = 0, test.twins - 1 do
    local turret = range.create_entity{name = "duo-stars-twin-turret-boosted", force = force, raise_built = true,
      position = {-60 + 3 * (index % 40), -60 + 3 * math.floor(index / 40)}}
    if turret then turret.insert{name = "firearm-magazine", count = 10} end
  end
  storage.selftest = test

  -- Nauvis projects: placed on Nauvis only, once; finishing every stage
  -- completes the bonus research and gives its effect.
  local PROJECTS = {"rail-network", "planetary-rampart", "orbital-springboard", "computing-center", "duo-lighthouse"}
  local project_errors = {}
  for _, key in pairs(PROJECTS) do
    local name = "duo-stars-" .. key
    local proto = prototypes.entity[name]
    local bonus = prototypes.technology[name .. "-bonus"]
    local trigger = bonus and bonus.research_trigger
    if not (proto and prototypes.technology[name] and bonus and bonus.prerequisites[name] and trigger
      and trigger.type == "scripted" and prototypes.recipe[name .. "-stage-1"]) then
      table.insert(project_errors, name .. " prototypes")
    end
    local told = false  -- the research tells the bonus before the project is built
    for _, effect in pairs(prototypes.technology[name] and prototypes.technology[name].effects or {}) do
      if effect.type == "nothing" then told = true end
    end
    if not told then table.insert(project_errors, name .. " does not show its bonus") end
    for planet_name, planet in pairs(game.planets) do
      if (planet_name == "nauvis") ~= allowed_on(proto and proto.surface_conditions, planet) then
        table.insert(project_errors, name .. (planet_name == "nauvis" and " not on Nauvis" or (" on " .. planet_name)))
      end
    end
  end
  report(prototypes.technology["duo-stars-planetary-rampart"].prerequisites["artillery"] ~= nil,
    "the Planetary rampart comes after the artillery, whose range is its bonus")
  report(#project_errors == 0, "each project is placed on Nauvis only, and its research shows its bonus"
    .. (#project_errors > 0 and (": " .. table.concat(project_errors, ", ")) or ""))

  local function effect_now(key)
    if key == "rail-network" then
      -- The Maglev: how many of its recipes are unlocked.
      local unlocked = 0
      for _, name in pairs({"locomotive", "cargo-wagon", "fluid-wagon", "charger", "battery-empty", "battery-charge"}) do
        local recipe = force.recipes["duo-stars-maglev-" .. name]
        if recipe and recipe.enabled then unlocked = unlocked + 1 end
      end
      return unlocked
    end
    if key == "planetary-rampart" then return force.artillery_range_modifier end
    if key == "orbital-springboard" then return force.recipes["rocket-part"].productivity_bonus end
    if key == "computing-center" then return force.laboratory_productivity_bonus end
  end
  local lumen = game.surfaces["duo-stars-lumen"]
  -- Two players on two planets (test actors): only the Duo lighthouse lights their aura.
  local pads, beacons = force.cargo_landing_pad_limit, force.beacon_distribution_modifier
  local travellers = {}
  for key, place in pairs({["test-home"] = nauvis, ["test-away"] = lumen}) do
    travellers[key] = place.create_entity{name = "character", force = force,
      position = place.find_non_colliding_position("character", {60, 60}, 100, 1)}
    remote.call("duo-stars", "duo_test_actor", key, travellers[key], key == "test-home" and "test-away" or "test-home")
  end
  local function aura_apart()
    local home, away = remote.call("duo-stars", "duo_actor", "test-home"), remote.call("duo-stars", "duo_actor", "test-away")
    return home and away and home.aura and away.aura, home and away and not (home.aura or away.aura)
  end
  local _, dark_before = aura_apart()
  for index, key in pairs(PROJECTS) do
    local name = "duo-stars-" .. key
    local before = effect_now(key)
    force.technologies[name].researched = true
    local spot = nauvis.find_non_colliding_position(name, {-200, -120 + 30 * index}, 80, 1)
    local building = spot and nauvis.create_entity{name = name, position = spot, force = force, raise_built = true}
    local placed = building ~= nil and building.valid and remote.call("duo-stars", "project_state", force.name, key).buildings == 1
    local recipe = placed and building.get_recipe()
    report(placed and recipe and recipe.name == name .. "-stage-1", name .. " is placed on Nauvis with its first stage"
      .. (recipe and (" (" .. recipe.name .. ")") or ""))
    local second_spot = nauvis.find_non_colliding_position(name, {-320, -120 + 30 * index}, 80, 1)
    local second = second_spot and nauvis.create_entity{name = name, position = second_spot, force = force, raise_built = true}
    report(second_spot ~= nil and not (second and second.valid), name .. ": a second one is refused")
    local away_spot = lumen and lumen.find_non_colliding_position(name, {0, 40 * index}, 100, 1)
    local away = away_spot and lumen.create_entity{name = name, position = away_spot, force = force, raise_built = true}
    report(away_spot ~= nil and not (away and away.valid), name .. ": refused on " .. (lumen and lumen.name or "a satellite"))
    if placed then
      local locked = building.recipe_locked
      local stages = 0
      for stage = 1, 10 do
        local now = remote.call("duo-stars", "project_state", force.name, key)
        if now.done then break end
        -- As if the building had made every order of its stage.
        building.get_output_inventory().insert{name = "duo-stars-project-work", count = now.needed}
        remote.call("duo-stars", "project_update")
        stages = stage
      end
      local state = remote.call("duo-stars", "project_state", force.name, key)
      local now = effect_now(key)
      local effect_ok = before == nil or now > before + 0.09
      if key == "rail-network" then effect_ok = before == 0 and now == 6 end
      report(state.done and force.technologies[name .. "-bonus"].researched and effect_ok and building.get_recipe() == nil,
        name .. ": its " .. stages .. " stages give the bonus" .. (before and string.format(" (%.2f -> %.2f)", before, now) or ""))
      -- The game does not open a locked machine without a recipe: finished means unlocked.
      local unlocked = not building.recipe_locked
      building.set_recipe(name .. "-stage-1")
      remote.call("duo-stars", "project_update")
      report(locked and unlocked and building.get_recipe() == nil
        and remote.call("duo-stars", "project_state", force.name, key).done,
        name .. ": can be opened once finished, and a recipe picked then is cleared")
    end
  end
  local lit_after = aura_apart()
  report(dark_before and lit_after, "the Duo lighthouse lights the aura between two planets")
  for _, character in pairs(travellers) do character.destroy() end
  report(force.cargo_landing_pad_limit == pads + 1, "the Orbital springboard allows one more cargo landing pad per planet ("
    .. pads .. " -> " .. force.cargo_landing_pad_limit .. ")")
  report(math.abs(force.beacon_distribution_modifier - beacons - 0.25) < 0.001, string.format(
    "the Computing centre makes beacons 25 %% more efficient (%.2f -> %.2f)", beacons, force.beacon_distribution_modifier))
  -- Trains: a single tier, a Locomotive speed research, and wagons that show their cargo.
  local leftovers = {}
  for _, base in pairs({"locomotive", "cargo-wagon", "fluid-wagon", "artillery-wagon"}) do
    for tier = 2, 6 do
      if prototypes.entity["duo-stars-" .. base .. "-" .. tier] then table.insert(leftovers, base .. " " .. tier) end
    end
  end
  report(#leftovers == 0, "rolling stock has a single tier" .. (#leftovers > 0 and (": " .. table.concat(leftovers, ", ")) or ""))
  local speed_levels = 0
  for level = 1, 5 do
    if prototypes.technology["duo-stars-locomotive-speed-" .. level] then speed_levels = speed_levels + 1 end
  end
  report(speed_levels == 5 and prototypes.technology["duo-stars-locomotive-speed-6"] == nil,
    "Locomotive speed has 5 levels (" .. speed_levels .. ")")
  -- A straight track far from the other tests, and a locomotive with a cargo
  -- wagon and a fluid wagon, rolling east at the prototype's top speed.
  local track_y = -300
  for x = -300, 300, 20 do
    local area = {{x, track_y - 4}, {x + 20, track_y + 4}}
    for _, entity in pairs(nauvis.find_entities_filtered{area = area}) do
      if entity.valid and entity.type ~= "character" then entity.destroy() end
    end
    local tiles = {}
    for tx = x, x + 19 do
      for ty = track_y - 4, track_y + 3 do table.insert(tiles, {name = "concrete", position = {tx, ty}}) end
    end
    nauvis.set_tiles(tiles, true)
  end
  local rails = 0
  for x = -299, 299, 2 do
    if nauvis.create_entity{name = "straight-rail", position = {x, track_y + 1}, direction = defines.direction.east, force = force} then
      rails = rails + 1
    end
  end
  local function stock(name, x)
    return nauvis.create_entity{name = name, position = {x, track_y + 1}, direction = defines.direction.east,
      force = force, raise_built = true}
  end
  test.locomotive = stock("locomotive", -270)
  test.cargo_wagon = stock("cargo-wagon", -277)
  test.fluid_wagon = stock("fluid-wagon", -284)
  local train = test.locomotive and test.locomotive.train
  report(train ~= nil and #train.carriages == 3, "a test train stands on " .. rails .. " rails ("
    .. (train and #train.carriages or 0) .. " carriages)")
  if train then
    test.locomotive.get_inventory(defines.inventory.fuel).insert{name = "coal", count = 50}
    test.locomotive.burner.currently_burning = "coal"
    test.locomotive.burner.remaining_burning_fuel = 4e6
    test.train_top_speed = train.max_forward_speed
    local factor = remote.call("duo-stars", "train_speed_factor", force.name)
    train.speed = test.train_top_speed
    remote.call("duo-stars", "train_speed_cap")
    local capped = train.speed
    for level = 1, 5 do force.technologies["duo-stars-locomotive-speed-" .. level].researched = true end
    local researched = remote.call("duo-stars", "train_speed_factor", force.name)
    train.speed = test.train_top_speed
    remote.call("duo-stars", "train_speed_cap")
    local free = train.speed
    report(math.abs(factor - 1) < 1e-6 and math.abs(capped - test.train_top_speed / 1.5) < 1e-6
      and math.abs(researched - 1.5) < 1e-6 and math.abs(free - test.train_top_speed) < 1e-6,
      string.format("Locomotive speed raises the speed cap (x%.2f: %.0f km/h, x%.2f: %.0f km/h)",
        factor, capped * 216, researched, free * 216))
    for level = 5, 1, -1 do force.technologies["duo-stars-locomotive-speed-" .. level].researched = false end
    remote.call("duo-stars", "train_speed_factor", force.name)
    -- Let it roll: the cap must hold it at the vanilla speed (checked at tick 300).
    train.speed = test.train_top_speed
  end
  if test.cargo_wagon and test.fluid_wagon then
    test.wagon_color = test.cargo_wagon.color
    -- Filled behind the script's back: the round robin must find it.
    test.cargo_wagon.get_inventory(defines.inventory.cargo_wagon).insert{name = "iron-ore", count = 500}
    test.cargo_wagon.get_inventory(defines.inventory.cargo_wagon).insert{name = "copper-ore", count = 100}
    test.fluid_wagon.insert_fluid{name = "water", amount = 1000}
  end

  -- The Maglev (scripts/maglev.lua), on two tracks of its own: a train parked
  -- beside a charging post, and one that runs into somebody.
  do
    local function track(y)
      for x = -300, 280, 20 do
        for _, entity in pairs(nauvis.find_entities_filtered{area = {{x, y - 7}, {x + 20, y + 7}}}) do
          if entity.valid and entity.type ~= "character" then entity.destroy() end
        end
        local tiles = {}
        for tx = x, x + 19 do
          for ty = y - 7, y + 6 do table.insert(tiles, {name = "concrete", position = {tx, ty}}) end
        end
        nauvis.set_tiles(tiles, true)
      end
      for x = -299, 299, 2 do
        nauvis.create_entity{name = "straight-rail", position = {x, y + 1}, direction = defines.direction.east, force = force}
      end
    end
    local function maglev_train(y, x)
      local cars = {}
      for index, name in pairs({"locomotive", "cargo-wagon", "fluid-wagon"}) do
        cars[index] = nauvis.create_entity{name = "duo-stars-maglev-" .. name, position = {x - 7 * (index - 1), y + 1},
          direction = defines.direction.east, force = force, raise_built = true}
      end
      return cars[1], cars[1] and cars[1].train
    end
    local function battery(locomotive, joules)
      locomotive.burner.currently_burning = "duo-stars-maglev-battery"
      locomotive.burner.remaining_burning_fuel = joules
    end
    track(-330)
    track(-350)
    -- Up a ramp of elevated rails and down again (checked at tick 300).
    test.bridge = {}
    for index, name in pairs({"locomotive", "duo-stars-maglev-locomotive"}) do
      local y = -350 - 20 * index
      track(y)
      for _, rail in pairs(nauvis.find_entities_filtered{name = "straight-rail", area = {{-100, y}, {-20, y + 2}}}) do rail.destroy() end
      local function lay(rail, x, direction)
        return nauvis.create_entity{name = rail, position = {x, y + 1}, direction = direction, force = force} ~= nil
      end
      local laid = lay("rail-ramp", -92, defines.direction.east)
      for x = -83, -37, 2 do laid = lay("elevated-straight-rail", x, defines.direction.east) and laid end
      laid = lay("rail-ramp", -28, defines.direction.west) and laid
      local locomotive = nauvis.create_entity{name = name, position = {-140, y + 1}, direction = defines.direction.east, force = force}
      if name == "locomotive" then
        locomotive.burner.currently_burning = "nuclear-fuel"
        locomotive.burner.remaining_burning_fuel = 1e9
      else
        battery(locomotive, 100e6)
      end
      locomotive.train.speed = 1
      test.bridge[name] = locomotive
      report(laid and not nauvis.can_place_entity{name = "duo-stars-boss", position = {-140, y + 1}, force = "enemy"},
        name .. " stands before a bridge, and would stop the Colossus")
    end

    -- A full battery is worth 100 MJ; no research holds the Maglev back.
    local runner, running = maglev_train(-350, -270)
    battery(runner, 100e6)
    local top = running.max_forward_speed
    running.speed = top
    remote.call("duo-stars", "train_speed_cap")
    report(#running.carriages == 3 and math.abs(top - 4.5) < 1e-6 and math.abs(running.speed - top) < 1e-6,
      string.format("a Maglev with its two wagons runs at %.0f km/h, whatever the research (%.0f km/h allowed)",
        running.speed * 216, top * 216))
    test.maglev_runner = runner
    test.maglev_victim = nauvis.create_entity{name = "character", position = {-150, -349}, force = force}

    -- Gates open in time (prototypes/gates.lua): the worst case is a lone
    -- legendary locomotive leaving close to one, with every Braking force research
    -- (checked at tick 300). A force of its own keeps the bonus out of the rest.
    test.gates = {}
    local guard = game.create_force("duo-stars-selftest-gates")
    guard.train_braking_force_bonus = 1
    for index, distance in pairs({1.5, 12.5, 40.5}) do
      local y = -390 - 20 * index
      track(y)
      for _, rail in pairs(nauvis.find_entities_filtered{name = "straight-rail", area = {{-299, y}, {299, y + 2}}}) do rail.force = guard end
      local record = {distance = distance, gates = {}}
      for _, gate_y in pairs({y + 0.5, y + 1.5}) do
        table.insert(record.gates, nauvis.create_entity{name = "gate", position = {0.5, gate_y}, direction = defines.direction.north, force = guard})
      end
      record.locomotive = nauvis.create_entity{name = "duo-stars-maglev-locomotive", position = {-3 - distance, y + 1},
        direction = defines.direction.east, force = guard, quality = "legendary"}
      battery(record.locomotive, 100e6)
      local stop = nauvis.create_entity{name = "train-stop", position = {281, y + 3}, direction = defines.direction.east, force = guard}
      stop.backer_name = "duo-stars-selftest-gate-" .. index
      local train = record.locomotive.train
      train.schedule = {current = 1, records = {{station = stop.backer_name}}}
      train.manual_mode = false
      table.insert(test.gates, record)
    end

    -- Parked: one battery almost empty in use, an empty one aboard.
    local parked = maglev_train(-330, 0)
    battery(parked, 1e6)
    parked.burner.burnt_result_inventory.insert{name = "duo-stars-maglev-battery-empty", count = 1}
    test.maglev_parked = parked
    -- One tile further than right beside the track (room for inserters).
    local post = nauvis.create_entity{name = "duo-stars-maglev-charger", position = {0.5, -325.5}, force = force, raise_built = true}
    nauvis.create_entity{name = "substation", position = {5, -326}, force = force}
    local supply = nauvis.create_entity{name = "electric-energy-interface", position = {8, -326}, force = force}
    supply.electric_buffer_size = 1e9
    supply.power_production = 1e9 / 60
    supply.energy = 1e9
    local buffers = nauvis.count_entities_filtered{name = "duo-stars-maglev-charger-power", position = post.position}
    report(post ~= nil and buffers == 1, "a charging post stands beside the track with its electric buffer (" .. buffers .. ")")
    post.insert{name = "duo-stars-maglev-battery-empty", count = 1}
    test.maglev_post = post
    report(helpers.is_valid_sound_path("duo-stars-maglev-arc"), "the arc of the charging post has its sound")
  end

  -- Role armor: one armor per role and level, never crafted; wearing it keeps
  -- the equipment and the inventory; legacy armors in chests are refunded.
  do
    local force = game.forces.player
    local roles = {"valkyrie", "pilot"}
    local missing, grows, flight = {}, true, true
    for _, role in pairs(roles) do
      local last = 0
      for level = 1, 6 do
        local item = prototypes.item["duo-stars-armor-" .. role .. "-" .. level]
        if not item then
          table.insert(missing, role .. "-" .. level)
        else
          local grid = item.equipment_grid
          local cells = grid and grid.width * grid.height or 0
          if cells < last then grows = false end
          last = cells
          if (level >= 5) ~= (item.provides_flight == true) then flight = false end
        end
      end
    end
    report(#missing == 0 and grows and flight, "role armors: 2 roles x 6 levels, grids only grow, flight from level 5"
      .. (#missing > 0 and (", missing: " .. table.concat(missing, ", ")) or ""))
    if #missing == 0 then
      local valkyrie, pilot = prototypes.item["duo-stars-armor-valkyrie-4"], prototypes.item["duo-stars-armor-pilot-4"]
      report(valkyrie.get_inventory_size_bonus() > pilot.get_inventory_size_bonus()
        and pilot.resistances.physical.percent > valkyrie.resistances.physical.percent,
        string.format("role flavour: valkyrie +%d slots, pilot %.0f %% physical",
          valkyrie.get_inventory_size_bonus(), pilot.resistances.physical.percent * 100))
    end

    local crafted = {}
    for name, recipe in pairs(prototypes.recipe) do
      if not recipe.hidden then
        for _, product in pairs(recipe.products) do
          local item = product.type == "item" and prototypes.item[product.name]
          if item and item.type == "armor" then table.insert(crafted, name) end
        end
      end
    end
    report(#crafted == 0 and not force.recipes["light-armor"].enabled,
      "no armor is crafted" .. (#crafted > 0 and (": " .. table.concat(crafted, ", ")) or ""))

    local techs_ok, old_needed = true, {}
    for level = 2, 6 do
      if not prototypes.technology["duo-stars-role-armor-" .. level] then techs_ok = false end
    end
    local old = {"heavy-armor", "modular-armor", "power-armor", "power-armor-mk2", "mech-armor"}
    for _, name in pairs(old) do
      if not prototypes.technology[name].hidden then techs_ok = false end
    end
    for name, technology in pairs(prototypes.technology) do
      if not technology.hidden then
        for _, prerequisite in pairs(old) do
          if technology.prerequisites[prerequisite] then table.insert(old_needed, name) end
        end
      end
    end
    report(techs_ok and #old_needed == 0, "Role armor 2-6 replace the armor researches"
      .. (#old_needed > 0 and (", still needing an old one: " .. table.concat(old_needed, ", ")) or ""))
    report(prototypes.technology["solar-panel-equipment"].prerequisites["duo-stars-role-armor-2"] ~= nil,
      "portable solar panel needs Role armor 2 (was modular armor)")

    -- Research upgrade: the force level follows the research.
    local level_before = remote.call("duo-stars", "role_armor_level", force.name)
    force.technologies["duo-stars-role-armor-2"].researched = true
    force.technologies["duo-stars-role-armor-3"].researched = true
    local level_after = remote.call("duo-stars", "role_armor_level", force.name)
    force.technologies["duo-stars-role-armor-3"].researched = false
    force.technologies["duo-stars-role-armor-2"].researched = false
    report(level_before == 1 and level_after == 3, "researching Role armor 2 and 3 raises the level ("
      .. level_before .. " -> " .. level_after .. ")")

    local surface = game.surfaces.nauvis
    local spot = {x = -140, y = 260}
    surface.request_to_generate_chunks(spot, 1)
    surface.force_generate_chunk_requests()
    local character = surface.create_entity{name = "character", position = spot, force = force}
    local slot = character.get_inventory(defines.inventory.character_armor)[1]

    -- Given: an empty armor slot gets the role armor.
    local given = remote.call("duo-stars", "role_armor_wear", character, "pilot", 1)
    report(given == "duo-stars-armor-pilot-1", "a character without armor gets its role armor (" .. tostring(given) .. ")")
    slot.clear()

    -- A legacy power armor with equipment becomes the valkyrie armor 3, equipment in place.
    slot.set_stack{name = "power-armor"}
    local grid = slot.grid or slot.create_grid()
    grid.put{name = "solar-panel-equipment", position = {0, 0}}
    local battery = grid.put{name = "battery-equipment", position = {1, 0}}
    battery.energy = battery.max_energy / 2
    grid.put{name = "energy-shield-equipment", position = {2, 0}}
    local stored = battery.energy
    local function equipment_summary()
      local list, energy = {}, 0
      for _, equipment in pairs(slot.grid and slot.grid.equipment or {}) do
        table.insert(list, equipment.name .. "@" .. equipment.position.x .. "," .. equipment.position.y)
        if equipment.name == "battery-equipment" then energy = equipment.energy end
      end
      table.sort(list)
      return table.concat(list, " "), energy
    end
    local before = equipment_summary()
    local worn = remote.call("duo-stars", "role_armor_wear", character, "valkyrie", 3)
    local after, energy = equipment_summary()
    report(worn == "duo-stars-armor-valkyrie-3" and after == before and math.abs(energy - stored) < 1,
      "power armor becomes valkyrie armor 3 with its equipment in place (" .. after .. ")")

    -- Level up: same equipment in the bigger grid.
    worn = remote.call("duo-stars", "role_armor_wear", character, "valkyrie", 4)
    after = equipment_summary()
    report(worn == "duo-stars-armor-valkyrie-4" and after == before, "valkyrie armor 3 -> 4 keeps the equipment")

    -- The other role's armor of the same level: same grid, same equipment.
    local main = character.get_inventory(defines.inventory.character_main)
    worn = remote.call("duo-stars", "role_armor_wear", character, "pilot", 4)
    after = equipment_summary()
    report(worn == "duo-stars-armor-pilot-4" and after == before, "valkyrie -> pilot armor keeps every equipment")

    -- Smaller inventory bonus with a full inventory: nothing is lost (spilled at worst).
    remote.call("duo-stars", "role_armor_wear", character, "valkyrie", 4)
    main.clear()
    local size_before = #main
    main.insert{name = "iron-plate", count = size_before * prototypes.item["iron-plate"].stack_size}
    local plates = main.get_item_count("iron-plate")
    remote.call("duo-stars", "role_armor_wear", character, "pilot", 4)
    local kept = main.get_item_count("iron-plate")
    local spilled = 0
    for _, entity in pairs(surface.find_entities_filtered{type = "item-entity", position = spot, radius = 20}) do
      if entity.stack.name == "iron-plate" then spilled = spilled + entity.stack.count end
      entity.destroy()
    end
    report(#main < size_before and spilled > 0 and kept + spilled == plates,
      string.format("a smaller inventory bonus loses nothing (%d slots -> %d, %d plates kept, %d spilled of %d)",
        size_before, #main, kept, spilled, plates))
    character.destroy()

    -- A stored legacy armor is refunded: its equipment and ingredients stay in the chest.
    local chest = surface.create_entity{name = "steel-chest", position = {spot.x + 5, spot.y}, force = force}
    local chest_inventory = chest.get_inventory(defines.inventory.chest)
    chest_inventory.insert{name = "mech-armor"}
    local armor = chest_inventory.find_item_stack("mech-armor")
    local armor_grid = armor.grid or armor.create_grid()
    armor_grid.put{name = "solar-panel-equipment"}
    local converted = remote.call("duo-stars", "role_armor_convert", chest)
    report(converted == 1 and chest_inventory.get_item_count("mech-armor") == 0
      and chest_inventory.get_item_count("power-armor-mk2") == 0
      and chest_inventory.get_item_count("solar-panel-equipment") == 1 and chest_inventory.get_item_count("holmium-plate") > 0,
      "a stored mech armor is refunded with its equipment (" .. chest_inventory.get_item_count("holmium-plate")
        .. " holmium plates, " .. chest_inventory.get_item_count("speed-module") .. " speed modules)")
    chest.destroy()
  end

  lumen_test.setup(report, test)
  cendre_test.setup(report, test)
  ion_test.setup(report, test)
  muta_test.setup(report, test)
  givre_test.setup(report, test)
  helpers.write_file("duo-stars-selftest.txt", table.concat(lines, "\n") .. "\n", false)
end)

-- Missions size their goal from what Nauvis produced lately: fake some gears
-- during the run, before the checks below.
script.on_nth_tick(60, function()
  local loaders = storage.selftest and storage.selftest.loaders
  if loaders and not loaders.filled and game.tick >= 60 then
    loaders.filled = true
    for _, pair in ipairs(loaders) do pair.chest.insert{name = "iron-plate", count = 50} end
  end
  -- Plates and cables too, with no circuits: circuits become a "new line".
  if game.tick < 300 then
    local statistics = game.forces.player.get_item_production_statistics(game.surfaces.nauvis)
    for _, item in pairs({"iron-gear-wheel", "iron-plate", "copper-cable"}) do statistics.on_flow(item, 600) end
    -- A moon with plates and what its light pipe takes, for the missions of the other worlds.
    local lumen = game.planets["duo-stars-lumen"].surface
    if lumen then
      statistics = game.forces.player.get_item_production_statistics(lumen)
      statistics.on_flow("iron-plate", 600)
      for _, ingredient in pairs(prototypes.recipe["duo-stars-light-pipe"].ingredients) do
        if ingredient.type == "item" then statistics.on_flow(ingredient.name, 6000) end
      end
    end
  end
end)

-- Runtime checks, during the 600-tick run of tools/test-load.ps1.
script.on_nth_tick(300, function()
  local test = storage.selftest
  -- The first call comes at tick 0 of the run: wait for the faked production.
  if not test or test.done or game.tick < 300 then return end
  test.done = true
  lines = {}

  duo_runtime(test)
  lumen_test.runtime(report, test)
  cendre_test.runtime(report, test)
  ion_test.runtime(report, test)
  muta_test.runtime(report, test)
  givre_test.runtime(report, test)
  local range = game.surfaces["selftest-twin-turrets"]
  local twins, twins_ammo = range.find_entities_filtered{name = "duo-stars-twin-turret"}, 0
  for _, turret in pairs(twins) do twins_ammo = twins_ammo + turret.get_item_count("firearm-magazine") end
  report(#twins == test.twins and twins_ammo == 10 * test.twins,
    test.twins .. " boosted twin turrets swap back at once (" .. #twins .. " swapped, " .. twins_ammo .. " magazines left)")
  game.delete_surface(range)
  local stopped, free = test.loaders[1].chest.get_item_count("iron-plate"), test.loaders[2].chest.get_item_count("iron-plate")
  report(stopped == 50 and free < 50, "the circuit condition stops a loader (stopped: " .. stopped .. " left, free: " .. free .. " left)")
  -- speeds of the lines of config.fast_lines, and what each quality spares
  local function speeds(names, read)
    local found = {}
    for _, name in ipairs(names) do table.insert(found, string.format("%g", read(prototypes.entity[name]))) end
    return table.concat(found, " ")
  end
  local crafting = function(p) return p.get_crafting_speed() end
  local assemblers = speeds({"assembling-machine-1", "assembling-machine-2", "assembling-machine-3", "duo-stars-assembling-machine-4",
    "duo-stars-assembling-machine-5", "duo-stars-assembling-machine-6"}, crafting)
  report(assemblers == "1 1.5 2.5 4 6 8", "assembler speeds: " .. assemblers)
  local drills = speeds({"electric-mining-drill", "duo-stars-electric-mining-drill-2", "duo-stars-electric-mining-drill-3",
    "duo-stars-electric-mining-drill-4", "duo-stars-electric-mining-drill-5", "duo-stars-electric-mining-drill-6"},
    function(p) return p.mining_speed end)
  report(drills == "1 1.5 2.5 4 6 8", "mining drill speeds: " .. drills)
  local recyclers = speeds({"recycler", "duo-stars-recycler-2", "duo-stars-recycler-3", "duo-stars-recycler-4", "duo-stars-recycler-5",
    "duo-stars-recycler-6"}, crafting)
  report(recyclers == "0.5 1 1.5 2 2.75 3.5", "recycler speeds: " .. recyclers)
  local furnaces = speeds({"electric-furnace", "duo-stars-electric-furnace-2", "duo-stars-electric-furnace-3",
    "duo-stars-electric-furnace-4", "duo-stars-electric-furnace-5", "duo-stars-electric-furnace-6"}, crafting)
  report(furnaces == "2 3 5 8 11 14", "electric furnace speeds: " .. furnaces)
  local big = prototypes.entity["big-mining-drill"].mining_speed
  report(big == 8, "big mining drill speed: " .. big)
  -- the machines of the satellites, and productivity modules on every plate
  local slow, satellite_machines = {}, 0
  for _, name in ipairs({"duo-stars-prism", "duo-stars-ash-crucible", "duo-stars-ion-coil", "duo-stars-mutation-vat",
    "duo-stars-cryo-forge"}) do
    local proto = prototypes.entity[name]
    if proto then satellite_machines = satellite_machines + 1 end
    if not proto or proto.get_crafting_speed() ~= 2 then table.insert(slow, name) end
  end
  report(#slow == 0, "satellite machines work at speed 2 (" .. satellite_machines .. ")"
    .. (#slow > 0 and (": not " .. table.concat(slow, ", ")) or ""))
  local refused = {}
  for _, name in ipairs({"duo-stars-lead-plate", "duo-stars-tin-plate", "duo-stars-solder", "duo-stars-silicon",
    "duo-stars-silicon-wafer", "duo-stars-titanium-remelting", "duo-stars-gold-recovery", "duo-stars-silver-electrolysis",
    "duo-stars-mutanium-annealing", "duo-stars-cryonite-crystallisation"}) do
    local recipe = prototypes.recipe[name]
    if not (recipe and recipe.allowed_effects and recipe.allowed_effects.productivity) then table.insert(refused, name) end
  end
  report(#refused == 0, "productivity modules work on every plate"
    .. (#refused > 0 and (": not on " .. table.concat(refused, ", ")) or ""))
  local power = speeds({"assembling-machine-1", "assembling-machine-2", "assembling-machine-3", "duo-stars-assembling-machine-4",
    "duo-stars-assembling-machine-5", "duo-stars-assembling-machine-6"}, function(p) return p.get_max_energy_usage() * 60 / 1000 end)
  report(power == "75 105 150 210 285 360", "assembler power (kW): " .. power)
  local drains = {}
  for _, name in ipairs({"normal", "uncommon", "rare", "epic", "legendary"}) do
    table.insert(drains, string.format("%.2f", prototypes.quality[name].mining_drill_resource_drain_multiplier))
  end
  drains = table.concat(drains, " ")
  report(drains == "1.00 0.75 0.55 0.35 0.10", "ore used by quality of the drill: " .. drains)

  local nauvis = game.surfaces.nauvis
  local force = game.forces.player

  -- Rewards kept for good (checked below): what the force has before any mission.
  local function bonuses()
    return {force.character_build_distance_bonus, force.character_reach_distance_bonus, force.character_resource_reach_distance_bonus,
      force.character_item_drop_distance_bonus, force.character_inventory_slots_bonus, force.character_health_bonus,
      math.floor(force.manual_crafting_speed_modifier * 100 + 0.5), math.floor(force.character_running_speed_modifier * 100 + 0.5)}
  end
  local start = bonuses()

  local mission = remote.call("duo-stars", "mission_announce")
  report(mission ~= nil, "a mission of a random type is generated" .. (mission and (": " .. mission.type) or ""))
  remote.call("duo-stars", "mission_fail")

  mission = remote.call("duo-stars", "mission_announce", "production")
  report(mission ~= nil, "a production mission is generated" .. (mission and (": " .. mission.target .. " x " .. mission.item
    .. " in " .. mission.duration / 3600 .. " min") or " (nothing produced?)"))
  if mission then
    report(remote.call("duo-stars", "mission_start") == "active", "the announced mission starts")
    report(remote.call("duo-stars", "mission_succeed") == "waiting",
      "a completed mission goes back to waiting (reward: " .. mission.reward.kind .. ")")
  end
  remote.call("duo-stars", "mission_end_bonuses")

  -- Delivery: a golden chest appears, items put in count, it becomes a steel chest.
  mission = remote.call("duo-stars", "mission_announce", "delivery")
  report(mission ~= nil, "a delivery mission is generated" .. (mission and (": " .. mission.target .. " x " .. mission.item) or ""))
  if mission then
    remote.call("duo-stars", "mission_start")
    local chest = remote.call("duo-stars", "mission_current").chest
    report(chest ~= nil and chest.valid, "the golden mission chest is placed")
    if chest and chest.valid then
      local position = chest.position
      chest.insert{name = mission.item, count = mission.target}
      report(remote.call("duo-stars", "mission_progress") == mission.target, "items in the chest count as delivered")
      remote.call("duo-stars", "mission_succeed")
      local plain = nauvis.find_entity("steel-chest", position)
      report(plain ~= nil and plain.get_item_count(mission.item) == 0, "the delivered items are taken and a steel chest remains")
    end
    remote.call("duo-stars", "mission_end_bonuses")
  end
  -- A failed delivery gives back everything, even what a steel chest cannot hold.
  if remote.call("duo-stars", "mission_announce", "delivery") then
    remote.call("duo-stars", "mission_start")
    local chest = remote.call("duo-stars", "mission_current").chest
    local position, area = chest.position, nil
    area = {{position.x - 25, position.y - 25}, {position.x + 25, position.y + 25}}
    local function steel_inside()
      local count = 0
      for _, box in pairs(nauvis.find_entities_filtered{name = {"steel-chest", chest.valid and chest.name or "steel-chest"}, area = area}) do
        count = count + box.get_item_count("steel-plate")
      end
      return count
    end
    local given = chest.insert{name = "steel-plate", count = 30000}
    local before = steel_inside()
    remote.call("duo-stars", "mission_fail")
    report(given == 30000 and steel_inside() == before,
      "a failed delivery gives back all " .. given .. " plates (stacks of " .. prototypes.item["steel-plate"].stack_size .. ")")
  end

  -- Clear: only if nests are close enough on this map.
  mission = remote.call("duo-stars", "mission_announce", "clear")
  if mission then
    remote.call("duo-stars", "mission_start")
    -- A nest that turns into a Titan nest must not count as destroyed.
    for _, nest in pairs(mission.targets) do
      local p = nest.position
      remote.call("duo-stars", "titan_nest_check", nauvis, {{p.x - 1, p.y - 1}, {p.x + 1, p.y + 1}}, 2)
    end
    report(remote.call("duo-stars", "mission_progress") == 0, "the nests of a mission never turn into Titan nests")
    for _, nest in pairs(mission.targets) do if nest.valid then nest.die() end end
    report(remote.call("duo-stars", "mission_progress") == mission.target, "destroyed nests count (" .. mission.target .. ")")
    remote.call("duo-stars", "mission_fail")
  else
    report(true, "no nests near the spawn on this map: clear mission skipped")
  end

  -- Waves: each comes from a nest and marches on the base; titans in the hard
  -- ones once the evolution lets them live; five turrets lost end it.
  local enemy = game.forces.enemy
  local evolution = enemy.get_evolution_factor(nauvis)
  for level, reward in ipairs({"reach", "power", "binary"}) do
    enemy.set_evolution_factor(0.95, nauvis)
    mission = remote.call("duo-stars", "mission_announce", "waves", {kind = reward})
    if mission then
      remote.call("duo-stars", "mission_start")
      local most, with_titans = 0, 0
      for _ = 1, mission.waves do
        mission = remote.call("duo-stars", "mission_update")
        local here = 0
        for _, unit in pairs(mission.units) do
          if string.find(unit.name, "titan") then here = here + 1 end
        end
        most, with_titans = math.max(most, #mission.units), math.max(with_titans, here)
        if mission.sent < mission.waves then
          for _, unit in pairs(mission.units) do unit.destroy() end
        end
      end
      report(mission.sent == ({3, 5, 7})[level] and most > 10 and (with_titans > 0) == (level == 3)
        and remote.call("duo-stars", "mission_progress") == mission.waves - 1,
        "waves of level " .. level .. ": " .. mission.sent .. " of up to " .. most .. " enemies, " .. with_titans .. " titans")
      local last = mission.units
      if level == 3 then
        remote.call("duo-stars", "mission_fail")
        local left = 0
        for _, unit in pairs(last) do if unit.valid then left = left + 1 end end
        report(left == 0, "the enemies left vanish with a failed mission")
      else
        for _, unit in pairs(last) do unit.destroy() end
        report(remote.call("duo-stars", "mission_progress") == mission.target, "all the waves dead complete the mission")
        remote.call("duo-stars", "mission_fail")
      end
    else
      report(true, "no nests near the spawn on this map: waves skipped")
    end
  end
  enemy.set_evolution_factor(evolution, nauvis)

  -- Other worlds: a moon asks for what its own lines can make, and counts there.
  local lumen = game.planets["duo-stars-lumen"].surface
  local asked_there, wrong = {}, {}
  local knew_pipe = force.recipes["duo-stars-light-pipe"].enabled
  force.recipes["duo-stars-light-pipe"].enabled = true
  for _, option in pairs(remote.call("duo-stars", "mission_options", 20, 1, lumen.name)) do
    local allowed = false
    for _, recipe in pairs(force.recipes) do
      local makes = false
      for _, product in pairs(recipe.products) do makes = makes or product.name == option.item end
      if recipe.enabled and makes then
        local fine = true
        for _, condition in pairs(recipe.prototype.surface_conditions or {}) do
          local value = lumen.get_property(condition.property)
          fine = fine and value >= (condition.min or -math.huge) and value <= (condition.max or math.huge)
        end
        allowed = allowed or fine
      end
    end
    table.insert(allowed and asked_there or wrong, option.item)
  end
  report(#asked_there > 0 and #wrong == 0, "a moon asks for items it can make (" .. table.concat(asked_there, ", ") .. "), "
    .. #wrong .. " it cannot")
  -- Plates are made there, gears never were: nobody wants a gear line on a moon.
  local gears = false
  for _, name in pairs(asked_there) do gears = gears or name == "iron-gear-wheel" end
  report(not gears, "a moon is not asked to start making the usual items of Nauvis")
  mission = remote.call("duo-stars", "mission_announce", "production", {kind = "reach"}, lumen.name)
  if mission then
    remote.call("duo-stars", "mission_start")
    -- Written straight into the totals: on_flow only reaches them at the next tick.
    local function make(surface, count)
      local statistics = force.get_item_production_statistics(surface)
      statistics.set_input_count(mission.item, statistics.get_input_count(mission.item) + count)
      return remote.call("duo-stars", "mission_progress")
    end
    local elsewhere, here = make(nauvis, 7), make(lumen, 5)
    make(nauvis, -7)
    report(elsewhere == 0 and here == 5, "only what this moon makes counts (" .. elsewhere .. ", then " .. here .. ")")
    remote.call("duo-stars", "mission_fail")
  else
    report(false, "a production mission is generated on a moon")
  end
  force.recipes["duo-stars-light-pipe"].enabled = knew_pipe

  -- Gleba: its own enemies, from its own nests.
  local gleba = game.planets.gleba.surface or game.planets.gleba.create_surface()
  gleba.request_to_generate_chunks({0, 0}, 5)
  gleba.force_generate_chunk_requests()
  local spot = gleba.find_non_colliding_position("gleba-spawner", {100, 0}, 150, 2)
  local nest = spot and gleba.create_entity{name = "gleba-spawner", position = spot, force = "enemy"}
  report(nest ~= nil, "a nest stands on Gleba")
  if nest then
    for level, reward in ipairs({"reach", "power", "binary"}) do
      mission = remote.call("duo-stars", "mission_announce", "waves", {kind = reward}, "gleba")
      remote.call("duo-stars", "mission_start")
      mission = remote.call("duo-stars", "mission_update")
      local strangers, stompers = 0, 0
      for _, unit in pairs(mission.units) do
        if not string.find(unit.name, "pentapod") then strangers = strangers + 1 end
        if string.find(unit.name, "stomper") then stompers = stompers + 1 end
      end
      report(#mission.units > 0 and strangers == 0 and (stompers > 0) == (level > 1),
        "waves of level " .. level .. " on Gleba: " .. #mission.units .. " pentapods, " .. stompers .. " stompers")
      remote.call("duo-stars", "mission_fail")
    end
    mission = remote.call("duo-stars", "mission_announce", "clear", {kind = "reach"}, "gleba")
    report(mission ~= nil, "nests to clear are found on Gleba")
    remote.call("duo-stars", "mission_fail")
  end

  -- Vulcanus: the demolisher of the level, only with a weapon for it.
  local vulcanus = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
  vulcanus.request_to_generate_chunks({0, 0}, 3)
  vulcanus.force_generate_chunk_requests()
  local gun = {}
  for _, name in pairs({"artillery-turret", "railgun-turret", "railgun"}) do
    gun[name] = force.recipes[name].enabled
    force.recipes[name].enabled = false
  end
  local worm = vulcanus.create_segmented_unit{name = "big-demolisher", position = {40, 40}, extended = true}
  report(worm ~= nil and remote.call("duo-stars", "mission_announce", "worm", {kind = "binary"}, "vulcanus") == nil,
    "no big demolisher is asked for without a weapon for it")
  force.recipes["railgun-turret"].enabled = true
  mission = remote.call("duo-stars", "mission_announce", "worm", {kind = "binary"}, "vulcanus")
  report(mission ~= nil and mission.duration == 15 * 3600, "a big demolisher is hunted in 15 minutes")
  if mission then
    remote.call("duo-stars", "mission_start")
    for _ = 1, 5 do mission = remote.call("duo-stars", "mission_update") end
    report(mission.tag and mission.tag.valid and remote.call("duo-stars", "mission_progress") == 0, "its mark follows it on the map")
    mission.worm.die()
    report(remote.call("duo-stars", "mission_progress") == 1, "its death completes the mission")
    remote.call("duo-stars", "mission_fail")
  end
  if worm and worm.valid then worm.destroy() end
  for name, enabled in pairs(gun) do force.recipes[name].enabled = enabled end

  -- Boss: the Colossus wakes up, calls for help, rages, and its death completes the mission.
  mission = remote.call("duo-stars", "mission_announce", "boss")
  report(mission ~= nil and mission.reward.kind == "binary", "a boss mission is announced with the best reward ("
    .. (mission and mission.reward.kind or "none") .. ")")
  if mission then
    remote.call("duo-stars", "mission_start")
    mission = remote.call("duo-stars", "mission_update")
    local boss = mission and mission.boss
    report(boss and boss.valid and boss.max_health >= 150000 and #mission.escort > 0,
      "the Colossus wakes up with an escort (" .. (boss and boss.valid and (boss.max_health .. " health, " .. boss.quality.name) or "none")
      .. ", " .. (mission and mission.escort and #mission.escort or 0) .. " escorts)")
    if boss and boss.valid then
      -- it walks through trees like a bulldozer, not through walls
      local surface, spot = boss.surface, {x = boss.position.x + 30, y = boss.position.y + 30}
      local tree = surface.create_entity{name = "tree-01", position = spot}
      local through_tree = surface.can_place_entity{name = "duo-stars-boss", position = spot, force = "enemy"}
      tree.destroy()
      local wall = surface.create_entity{name = "stone-wall", position = spot, force = "player"}
      local through_wall = surface.can_place_entity{name = "duo-stars-boss", position = spot, force = "enemy"}
      wall.destroy()
      report(through_tree and not through_wall, "the Colossus crosses trees but not walls ("
        .. tostring(through_tree) .. ", " .. tostring(through_wall) .. ")")
      -- a shore: water north of y0, land from y0; the Colossus stays out of the
      -- water, and its layers must not keep offshore pumps off the shore
      local x0, y0 = math.floor(spot.x) + 10, math.floor(spot.y)
      local shore = {}
      for tx = x0 - 4, x0 + 4 do
        for ty = y0 - 5, y0 + 4 do
          table.insert(shore, {name = ty < y0 and "water" or "grass-1", position = {tx, ty}})
        end
      end
      surface.set_tiles(shore, true)
      local in_water = surface.can_place_entity{name = "duo-stars-boss", position = {x0 + 0.5, y0 - 3}, force = "enemy"}
      local pumps, placed = 0, 0
      for name in pairs(prototypes.get_entity_filtered{{filter = "type", type = "offshore-pump"}}) do
        pumps = pumps + 1
        local ok = false  -- some direction and some spot across the shore line
        for _, direction in pairs{defines.direction.north, defines.direction.east, defines.direction.south, defines.direction.west} do
          for dy = -2, 1 do
            ok = ok or surface.can_place_entity{name = name, position = {x0 + 0.5, y0 + dy + 0.5}, direction = direction,
              force = "player", build_check_type = defines.build_check_type.manual}
          end
        end
        if ok then placed = placed + 1 end
      end
      report(not in_water, "the Colossus does not walk into water")
      report(pumps > 0 and placed == pumps, "every offshore pump can be placed on a shore (" .. placed .. " / " .. pumps .. ")")
      -- a player close by becomes its prey, then it goes back to the base
      local near = surface.find_non_colliding_position("character", {boss.position.x - 15, boss.position.y}, 20, 1)
      local character = near and surface.create_entity{name = "character", position = near, force = "player"}
      mission = remote.call("duo-stars", "mission_update")
      local order = boss.commandable.command
      report(character and order and order.type == defines.command.attack and order.target == character,
        "the Colossus attacks a player who comes close")
      if character then character.destroy() end
      mission = remote.call("duo-stars", "mission_update")
      order = boss.commandable.command
      report(order and order.type == defines.command.attack_area, "without a player around, it marches on the base")
      local escorts = #mission.escort
      boss.health = boss.max_health * 0.5
      mission = remote.call("duo-stars", "mission_update")
      report(mission.called and #mission.escort > escorts, "under 2/3 of its health it calls more enemies")
      boss.health = boss.max_health * 0.2
      mission = remote.call("duo-stars", "mission_update")
      report(mission.raging and #boss.stickers > 0, "under 1/3 it rages")
      boss.die()
      report(remote.call("duo-stars", "mission_progress") == 1, "the Colossus' death completes the mission")
    end
    for _, unit in pairs(mission and mission.escort or {}) do if unit.valid then unit.destroy() end end
    remote.call("duo-stars", "mission_fail")
  end

  local new_lines = {}
  for _, option in pairs(remote.call("duo-stars", "mission_options", 20)) do
    if option.new_line then table.insert(new_lines, option.target .. " x " .. option.item) end
  end
  report(#new_lines > 0, "items made from plates and gears are offered as new lines (" .. table.concat(new_lines, ", ") .. ")")

  -- Only the buildings of planet add-ons are left out (their own self-tests check that they are).
  local refused = {}
  for _, name in pairs({"assembling-machine-1", "duo-stars-assembling-machine-6", "stone-furnace", "duo-stars-alloy-furnace",
    "inserter", "big-mining-drill"}) do
    if remote.call("duo-stars", "mission_excluded_item", name) then table.insert(refused, name) end
  end
  report(#refused == 0, "missions may ask for the buildings of the game and of Duo Stars"
    .. (#refused > 0 and (": not " .. table.concat(refused, ", ")) or ""))

  -- Levels: the harder, the longer and the more it asks for. The gear line
  -- (one machine) is sized on what it can make, not on what it made lately.
  local asked, minutes = {}, {}
  for level, reward in ipairs({"reach", "power", "binary"}) do
    mission = remote.call("duo-stars", "mission_announce", "production", {kind = reward})
    minutes[level] = mission and mission.duration / 3600
    remote.call("duo-stars", "mission_fail")
    for _, option in pairs(remote.call("duo-stars", "mission_options", 20, level)) do
      if option.item == "iron-gear-wheel" then asked[level] = option end
    end
  end
  report(minutes[1] == 10 and minutes[2] == 15 and minutes[3] == 20, "missions last 10, 15 and 20 minutes by level")
  report(asked[1] and asked[2] and asked[3] and asked[1].target > asked[1].line * 20
    and asked[2].target > asked[1].target and asked[3].target > asked[2].target,
    "a harder mission asks for more, always above the line at full speed (gears: "
    .. table.concat({asked[1] and asked[1].target or "none", asked[2] and asked[2].target or "none", asked[3] and asked[3].target or "none"}, ", ") .. ")")

  -- Every reward, granted directly.
  local before = nauvis.count_entities_filtered{name = "crude-oil"}
  remote.call("duo-stars", "mission_reward", {kind = "deposit", resource = "crude-oil"})
  local after = nauvis.count_entities_filtered{name = "crude-oil"}
  report(after > before, "the oil field reward places wells (" .. before .. " -> " .. after .. ")")

  before = nauvis.count_entities_filtered{name = "duo-stars-lead-ore"}
  remote.call("duo-stars", "mission_reward", {kind = "deposit", resource = "duo-stars-lead-ore"})
  after = nauvis.count_entities_filtered{name = "duo-stars-lead-ore"}
  report(after >= before + 300, "the ore deposit reward places a patch (" .. before .. " -> " .. after .. ")")

  local function gained(from)
    local list = bonuses()
    for i, value in ipairs(list) do list[i] = value - from[i] end
    return table.concat(list, " ")
  end
  local now = bonuses()
  for _, kind in ipairs({"reach", "slots", "health", "crafting", "running"}) do remote.call("duo-stars", "mission_reward", {kind = kind}) end
  report(gained(now) == "2 2 2 2 2 50 10 5", "each permanent reward gives its step (" .. gained(now) .. ")")
  for _ = 1, 16 do
    for _, kind in ipairs({"reach", "slots", "health", "crafting", "running"}) do remote.call("duo-stars", "mission_reward", {kind = kind}) end
  end
  report(gained(start) == "30 30 30 30 30 250 50 25", "permanent rewards stop at their limit (" .. gained(start) .. ")")
  force.reset_technology_effects()
  report(gained(start) == "30 30 30 30 30 250 50 25", "permanent rewards survive a reset of the research effects (" .. gained(start) .. ")")

  local gears = force.recipes["iron-gear-wheel"]
  local productivity, lab = gears.productivity_bonus, force.laboratory_speed_modifier
  report(remote.call("duo-stars", "mission_reward", {kind = "production", duration = 3600}) == 1, "doubled production starts a bonus")
  report(gears.productivity_bonus >= productivity + 0.99 and force.laboratory_speed_modifier >= lab + 0.99,
    "doubled production adds +100 % productivity and lab speed")
  local doubled, doubled_lab = gears.productivity_bonus, force.laboratory_speed_modifier
  force.reset_technology_effects()
  report(math.abs(gears.productivity_bonus - doubled) < 0.001 and math.abs(force.laboratory_speed_modifier - doubled_lab) < 0.001,
    "doubled production survives a reset of the research effects (" .. gears.productivity_bonus .. ", labs " .. force.laboratory_speed_modifier .. ")")
  report(remote.call("duo-stars", "mission_end_bonuses") == 0 and math.abs(gears.productivity_bonus - productivity) < 0.001
    and math.abs(force.laboratory_speed_modifier - lab) < 0.001, "doubled production is fully removed at its end")

  local robots = force.worker_robots_speed_modifier
  remote.call("duo-stars", "mission_reward", {kind = "robots", duration = 3600})
  local fast = force.worker_robots_speed_modifier
  force.reset_technology_effects()
  report(math.abs(1 + fast - 2 * (1 + robots)) < 0.001 and math.abs(force.worker_robots_speed_modifier - fast) < 0.001,
    "robots fly twice as fast, even after a reset of the research effects (" .. 1 + robots .. " -> " .. 1 + force.worker_robots_speed_modifier .. ")")
  remote.call("duo-stars", "mission_end_bonuses")
  report(math.abs(force.worker_robots_speed_modifier - robots) < 0.001, "robots are back to their speed at the end")

  -- A minute to answer, then the mission goes away.
  remote.call("duo-stars", "mission_announce", "production")
  report(remote.call("duo-stars", "mission_no_answer") == "waiting" and remote.call("duo-stars", "mission_current") == nil,
    "a mission without an answer is declined after a minute")

  -- What lies on the ground, of one quality: nobody is online to receive it.
  local function on_ground(name, quality)
    local count = 0
    for _, item in pairs(nauvis.find_entities_filtered{name = "item-on-ground"}) do
      if item.stack.name == name and item.stack.quality.name == quality then count = count + item.stack.count end
    end
    return count
  end

  -- The quality item: two choices that differ, one of them drawn, one reward.
  local choices, families, doubles = remote.call("duo-stars", "mission_choices"), {}, {}
  for _, entry in pairs(choices) do
    local family = string.gsub(string.gsub(entry.name, "^duo%-stars%-", ""), "%-%d+$", "")
    if families[family] or string.find(entry.name, "armor%-pilot") or string.find(entry.name, "belt") then table.insert(doubles, entry.name) end
    families[family] = true
  end
  report(#choices > 10 and #doubles == 0, "the quality item can be " .. #choices .. " items, the best tier of each only"
    .. (#doubles > 0 and (": not " .. table.concat(doubles, ", ")) or ""))
  remote.call("duo-stars", "mission_reward", {kind = "quality"})
  local one, two = choices[1].name, choices[2].name
  report(not remote.call("duo-stars", "mission_choose", 1, "iron-plate", "epic") and not remote.call("duo-stars", "mission_choose", 1, one, "normal"),
    "an item or a quality that is not offered is refused")
  remote.call("duo-stars", "mission_choose", 1, one, "rare")
  remote.call("duo-stars", "mission_choose", 2, two, "legendary")
  local given = remote.call("duo-stars", "mission_choice_give")
  local rare, legendary = on_ground(one, "rare"), on_ground(two, "legendary")
  report(given ~= nil and (rare == 10 and legendary == 0 or rare == 0 and legendary == 1),
    "of two choices one is given (10 rare " .. one .. " or 1 legendary " .. two .. ": " .. rare .. ", " .. legendary .. ")")
  report(remote.call("duo-stars", "mission_choice_give") == nil, "it is given once")

  -- The epic machine, of the best tier known.
  local known = force.recipes["assembling-machine-1"].enabled
  force.recipes["assembling-machine-1"].enabled = true
  local machines = remote.call("duo-stars", "mission_machines")
  local assembler = remote.call("duo-stars", "mission_machines", "assembling-machine")
  remote.call("duo-stars", "mission_reward", {kind = "epic", family = "assembling-machine", item = "assembling-machine-1"})
  force.recipes["assembling-machine-1"].enabled = known
  report(#machines >= 3 and on_ground(assembler, "epic") == 1, "an epic machine is given (" .. tostring(assembler) .. ", drawn from "
    .. table.concat(machines, ", ") .. ")")

  local generators_before = nauvis.count_entities_filtered{name = "duo-stars-sync-generator"}
  remote.call("duo-stars", "mission_reward", {kind = "power", duration = 3600})
  local generators_during = nauvis.count_entities_filtered{name = "duo-stars-sync-generator"}
  report(generators_during > generators_before, "free power covers the electric networks (" .. generators_during - generators_before .. ")")
  remote.call("duo-stars", "mission_end_bonuses")
  report(nauvis.count_entities_filtered{name = "duo-stars-sync-generator"} == generators_before, "free power is removed at its end")

  local ok_turret, turret_error = pcall(remote.call, "duo-stars", "mission_reward", {kind = "turret", item = "duo-stars-laser-turret-6"})
  report(ok_turret, "the tier 6 turret reward runs" .. (ok_turret and "" or (": " .. tostring(turret_error))))

  if test.binary then
    report(test.biter and not test.biter.valid, "the Binary turret kills a biter")    remote.call("duo-stars", "mission_reward", {kind = "binary"})
    local dropped = 0
    for _, item in pairs(nauvis.find_entities_filtered{name = "item-on-ground"}) do
      if item.stack.name == "duo-stars-binary-turret" then dropped = dropped + 1 end
    end
    report(remote.call("duo-stars", "mission_binaries") == 1 and dropped == 1,
      "the Binary reward drops one turret and counts it (" .. remote.call("duo-stars", "mission_binaries") .. ", " .. dropped .. " on the ground)")
    if test.binary.valid then test.binary.die() end
    report(remote.call("duo-stars", "mission_binaries") == 0, "a destroyed Binary turret frees its place")
  end

  -- Titans: out of their own nests only, which some nests of the base game turn into.
  for _, pair in pairs({{"biter-spawner", "duo-stars-titan-biter-nest", "duo-stars-titan-biter"},
    {"spitter-spawner", "duo-stars-titan-spitter-nest", "duo-stars-titan-spitter"}}) do
    local function hatches(spawner)
      for _, entry in pairs(prototypes.entity[spawner].result_units) do
        if entry.unit == pair[3] then return true end
      end
      return false
    end
    report(not hatches(pair[1]) and hatches(pair[2]), pair[3] .. " hatches from " .. pair[2] .. " and no longer from " .. pair[1])
  end
  local lab = game.create_surface("titan-nests", {width = 600, height = 200, default_enable_all_autoplace_controls = false})
  lab.generate_with_lab_tiles = true
  lab.request_to_generate_chunks({0, 0}, 11)
  lab.force_generate_chunk_requests()
  local everywhere = {{-300, -100}, {300, 100}}
  for _, e in pairs(lab.find_entities_filtered{type = {"unit", "unit-spawner", "turret"}}) do e.destroy() end
  local places, low, high = {}, 1, 0
  for x = -280, 280, 14 do
    for y = -80, 80, 20 do
      local quality = #places % 2 == 0 and "rare" or "normal"
      lab.create_entity{name = #places % 3 == 0 and "spitter-spawner" or "biter-spawner", position = {x, y}, force = "enemy", quality = quality}
      table.insert(places, {x = x, y = y})
      local lot = remote.call("duo-stars", "titan_nest_lot", lab, {x = x, y = y})
      low, high = math.min(low, lot), math.max(high, lot)
    end
  end
  report(low >= 0 and high < 1 and high - low > 0.8, string.format("the lots of the nests go from 0 to 1 (%.2f to %.2f)", low, high))
  local wall = lab.create_entity{name = "steel-chest", position = {293, 0}, force = force}
  local rare_nests = lab.count_entities_filtered{type = "unit-spawner", quality = "rare"}
  local turned = remote.call("duo-stars", "titan_nest_check", lab, everywhere, 0.25)
  local again_turned = remote.call("duo-stars", "titan_nest_check", lab, everywhere, 0.25)
  local titan_nests = lab.find_entities_filtered{name = {"duo-stars-titan-biter-nest", "duo-stars-titan-spitter-nest"}}
  report(turned == #titan_nests and again_turned == 0 and turned > 0.12 * #places and turned < 0.3 * #places,
    "about a quarter of the nests turn into Titan nests, and no more later (" .. turned .. " / " .. #places .. ")")
  report(lab.count_entities_filtered{type = "unit-spawner"} == #places
    and lab.count_entities_filtered{type = "unit-spawner", quality = "rare"} == rare_nests, "no nest is lost and each keeps its quality")
  remote.call("duo-stars", "titan_nest_check", lab, everywhere, 2)
  local near = lab.count_entities_filtered{type = "unit-spawner", name = {"biter-spawner", "spitter-spawner"}}
  local near_all = lab.count_entities_filtered{type = "unit-spawner", position = wall.position, radius = 95}
  report(near >= near_all and near_all > 0 and near < #places / 2, "nests near a building of the players never turn (" .. near .. ")")
  game.forces.enemy.set_evolution_factor(0.5, lab)
  local asleep = remote.call("duo-stars", "titan_nest_share", lab)
  game.forces.enemy.set_evolution_factor(1, lab)
  local awake = remote.call("duo-stars", "titan_nest_share", lab)
  report(asleep == 0 and awake > 0.1 and awake < 0.6, string.format("no Titan nest before titans appear, %.0f %% at full evolution", awake * 100))
  game.delete_surface(lab)
  for i, name in pairs({"duo-stars-titan-biter", "duo-stars-titan-spitter", "duo-stars-titan-worm"}) do
    local position = nauvis.find_non_colliding_position(name, {x = 400 + 20 * i, y = 400}, 50, 1)
    local titan = position and nauvis.create_entity{name = name, position = position, force = "enemy"}
    report(titan ~= nil and titan.max_health > 3000, name .. " spawns (" .. (titan and titan.max_health or 0) .. " health)")
    if titan then titan.destroy() end
  end

  -- Enemy quality: none early, some at full progress; quality gives more health.
  local early, late = 0, 0
  for _ = 1, 400 do
    if remote.call("duo-stars", "enemy_quality_roll", nauvis, 0.2) then early = early + 1 end
    if remote.call("duo-stars", "enemy_quality_roll", nauvis, 1) then late = late + 1 end
  end
  report(early == 0 and late > 40, "enemy quality grows with progress (" .. early .. " then " .. late .. " / 400)")
  local rare_spot = nauvis.find_non_colliding_position("duo-stars-titan-biter", {x = 400, y = 440}, 50, 1)
  local rare = rare_spot and nauvis.create_entity{name = "duo-stars-titan-biter", position = rare_spot, force = "enemy", quality = "rare"}
  report(rare ~= nil and rare.max_health > 10000, "a rare titan has more health (" .. (rare and rare.max_health or 0) .. ")")
  if rare then rare.destroy() end

  -- Defense of Nauvis: a wave on the base and a Titan raid on an outpost.
  local spawn = force.get_spawn_position(nauvis)
  local nest_spot = nauvis.find_non_colliding_position("biter-spawner", {spawn.x + 160, spawn.y + 160}, 60, 2)
  local nest = nest_spot and nauvis.create_entity{name = "biter-spawner", position = nest_spot, force = "enemy"}
  local size = remote.call("duo-stars", "defense_wave_size")
  local sent = remote.call("duo-stars", "defense_wave", 8)
  report(nest ~= nil and sent >= 8, "the defense scheduler sends a wave at the base (" .. sent .. " units; base-sized wave " .. size .. ")")
  -- Titans join a wave only from a Titan nest, late in the game.
  local evolution_before = game.forces.enemy.get_evolution_factor(nauvis)
  local wave_titans = {"duo-stars-titan-biter", "duo-stars-titan-spitter"}
  game.forces.enemy.set_evolution_factor(1, nauvis)
  local none_before = nauvis.count_entities_filtered{name = wave_titans}
  remote.call("duo-stars", "defense_wave", 60)
  local without = nauvis.count_entities_filtered{name = wave_titans} - none_before
  local titan_spot = nauvis.find_non_colliding_position("duo-stars-titan-biter-nest", {spawn.x - 160, spawn.y + 160}, 100, 2)
  local titan_nest = titan_spot and nauvis.create_entity{name = "duo-stars-titan-biter-nest", position = titan_spot, force = "enemy"}
  local all = remote.call("duo-stars", "defense_wave", 60)
  local with = nauvis.count_entities_filtered{name = wave_titans} - none_before - without
  report(titan_nest ~= nil and without == 0 and with > 0 and with < all / 2,
    "titans join a wave only when a Titan nest is near (" .. without .. ", then " .. with .. " / " .. all .. ")")
  if titan_nest then titan_nest.destroy() end
  game.forces.enemy.set_evolution_factor(evolution_before, nauvis)
  -- An outpost: a tier 3 drill on a deep deposit, far from the base, with a nest near it.
  local outpost_at = {x = math.floor(spawn.x) + 560, y = math.floor(spawn.y)}
  local ore = {}
  for dx = -2, 2 do
    for dy = -2, 2 do
      local p = {x = outpost_at.x + dx + 0.5, y = outpost_at.y + dy + 0.5}
      nauvis.set_tiles({{name = "concrete", position = p}}, true)
      for _, e in pairs(nauvis.find_entities_filtered{position = p, radius = 0.7}) do
        if e.valid and e.type ~= "character" then e.destroy() end
      end
      table.insert(ore, nauvis.create_entity{name = "duo-stars-deep-iron-ore", position = p, amount = 100000})
    end
  end
  local drill = nauvis.create_entity{name = "duo-stars-electric-mining-drill-3", position = {outpost_at.x + 0.5, outpost_at.y + 0.5}, force = force,
    raise_built = true}
  -- Deep mining: the drill stays stopped until the research is done.
  local deep_tech = force.technologies["duo-stars-deep-mining"]
  local packs = {}
  for _, ingredient in pairs(deep_tech.research_unit_ingredients) do packs[ingredient.name] = true end
  report(packs["utility-science-pack"] and packs["space-science-pack"] and not packs["production-science-pack"]
    and deep_tech.prerequisites["space-science-pack"] ~= nil
    and deep_tech.prerequisites["duo-stars-tier-3-electric-mining-drill"] ~= nil,
    "Deep mining costs the yellow and space sciences and needs the tier 3 drill")
  local was_researched = deep_tech.researched
  deep_tech.researched = false
  local before = drill and drill.disabled_by_script and drill.custom_status ~= nil
  deep_tech.researched = true
  local after = drill and not drill.disabled_by_script and drill.custom_status == nil
  deep_tech.researched = false
  local again = drill and drill.disabled_by_script
  report(before and after and again, "a drill on a deep deposit waits for Deep mining (stopped " .. tostring(before)
    .. ", running once researched " .. tostring(after) .. ", stopped again " .. tostring(again) .. ")")
  local shallow_at = {x = outpost_at.x + 0.5, y = outpost_at.y + 10.5}
  local shallow_ore = nauvis.create_entity{name = "iron-ore", position = shallow_at, amount = 1000}
  local shallow = nauvis.create_entity{name = "duo-stars-electric-mining-drill-3", position = shallow_at, force = force, raise_built = true}
  report(shallow ~= nil and not shallow.disabled_by_script, "a tier 3 drill on a normal deposit works without Deep mining")
  if shallow then shallow.destroy() end
  if shallow_ore and shallow_ore.valid then shallow_ore.destroy() end
  deep_tech.researched = was_researched
  local raid_nest_spot = nauvis.find_non_colliding_position("duo-stars-titan-spitter-nest", {outpost_at.x + 150, outpost_at.y}, 60, 2)
  local raid_nest = raid_nest_spot and nauvis.create_entity{name = "duo-stars-titan-spitter-nest", position = raid_nest_spot, force = "enemy"}
  local titan_names = {"duo-stars-titan-biter", "duo-stars-titan-spitter"}
  local titans_before = nauvis.count_entities_filtered{name = titan_names}
  local raid = remote.call("duo-stars", "defense_raid", true)
  local titans = nauvis.count_entities_filtered{name = titan_names} - titans_before
  report(drill ~= nil and raid.units > 0 and titans > 0, "a Titan raid leaves for an isolated outpost (" .. raid.units .. " units, "
    .. titans .. " titans, target " .. tostring(raid.outpost) .. "; drill " .. tostring(drill ~= nil)
    .. ", nest " .. tostring(raid_nest ~= nil) .. ")")
  -- Clean up: every unit just sent (the raid may leave from a nest of the map).
  for _, unit in pairs(nauvis.find_entities_filtered{type = "unit", force = "enemy"}) do unit.destroy() end
  for _, place in pairs({nest, raid_nest}) do
    if place and place.valid then place.destroy() end
  end
  if drill and drill.valid then drill.destroy() end
  for _, e in pairs(ore) do if e.valid then e.destroy() end end

  -- Trains: the cap held the rolling train at the vanilla speed, and the
  -- round robin painted the wagons and put their cargo on the roof.
  if test.locomotive and test.locomotive.valid then
    local speed = test.locomotive.train.speed
    report(speed > 0 and speed <= test.train_top_speed / 1.5 + 1e-6, string.format(
      "a moving train is held to the unresearched top speed (%.0f km/h, cap %.0f)", speed * 216, test.train_top_speed / 1.5 * 216))
  end
  if test.cargo_wagon and test.cargo_wagon.valid then
    local wagon = test.cargo_wagon
    local info = remote.call("duo-stars", "train_cargo_info", wagon) or {}
    report(info.cargo == "item.iron-ore" and info.icon and info.map_icon and info.painted ~= nil and wagon.color ~= nil,
      string.format("a cargo wagon of iron ore is painted and shows it (%s, icon %s, map %s, colour %s, built with %s)",
        tostring(info.cargo), tostring(info.icon), tostring(info.map_icon),
        wagon.color and string.format("%.2f %.2f %.2f", wagon.color.r, wagon.color.g, wagon.color.b) or "none",
        test.wagon_color and string.format("%.2f %.2f %.2f", test.wagon_color.r, test.wagon_color.g, test.wagon_color.b) or "none"))
    local fluid = remote.call("duo-stars", "train_cargo_info", test.fluid_wagon) or {}
    report(fluid.cargo == "fluid.water" and fluid.icon and fluid.painted ~= nil, "a fluid wagon of water shows it ("
      .. tostring(fluid.cargo) .. ")")
    wagon.get_inventory(defines.inventory.cargo_wagon).clear()
    local empty = remote.call("duo-stars", "train_cargo_refresh", wagon) or {}
    local back = (wagon.color == nil and test.wagon_color == nil) or (wagon.color and test.wagon_color
      and math.abs(wagon.color.r - test.wagon_color.r) < 0.01 and math.abs(wagon.color.b - test.wagon_color.b) < 0.01)
    report(empty.cargo == nil and not empty.icon and not empty.map_icon and back,
      "an emptied wagon loses its icon and gets its colour back")
    -- Only ores and fluids colour a wagon: plates show their icon only.
    wagon.get_inventory(defines.inventory.cargo_wagon).insert{name = "iron-plate", count = 500}
    local plates = remote.call("duo-stars", "train_cargo_refresh", wagon) or {}
    report(plates.cargo == "item.iron-plate" and plates.icon and plates.painted == nil,
      "a wagon of plates shows its icon but keeps its own colour")
    wagon.get_inventory(defines.inventory.cargo_wagon).clear()
    remote.call("duo-stars", "train_cargo_refresh", wagon)
    wagon.color = {r = 1, g = 0, b = 1, a = 0.5}
    wagon.get_inventory(defines.inventory.cargo_wagon).insert{name = "copper-plate", count = 200}
    local manual = remote.call("duo-stars", "train_cargo_refresh", wagon) or {}
    report(manual.cargo == "item.copper-plate" and manual.icon and wagon.color.g < 0.01 and wagon.color.r > 0.99,
      "a wagon painted by hand keeps its colour (and still shows its cargo)")
  end

  for name, locomotive in pairs(test.bridge or {}) do
    report(locomotive.valid and locomotive.position.x > -18, name .. " crosses a bridge of elevated rails ("
      .. (locomotive.valid and string.format("x = %.0f", locomotive.position.x) or "destroyed") .. ")")
  end

  for _, record in pairs(test.gates or {}) do
    local intact = #record.gates == 2
    for _, gate in pairs(record.gates) do intact = intact and gate.valid and gate.health == gate.max_health end
    local x = record.locomotive.valid and record.locomotive.position.x or -999
    report(intact and x > 10, string.format("a gate opens in time for a Maglev leaving %.1f tiles before it (gate %s, train at x = %.0f)",
      record.distance, intact and "intact" or "hit", x))
  end

  -- The Maglev: half way through its charge (10 MW: 50 MJ in 300 ticks), the
  -- post filling a loose battery meanwhile, then somebody hit at full speed.
  if test.maglev_parked and test.maglev_parked.valid then
    local burner = test.maglev_parked.burner
    local charge = burner.remaining_burning_fuel
    report(burner.currently_burning ~= nil and charge > 20e6 and charge < 80e6, string.format(
      "a charging post charges a parked Maglev at 10 MW (1 -> %.0f MJ in %d ticks)", charge / 1e6, game.tick))
    local post = test.maglev_post
    local progress = post and post.valid and post.crafting_progress or 0
    report(progress > 0.2, string.format("and an empty battery put in the post charges too (%.0f %%)", 100 * progress))
  end
  if test.maglev_runner and test.maglev_runner.valid then
    local victim = test.maglev_victim
    local alive = victim and victim.valid
    local aside = alive and math.abs(victim.position.y + 349) or 0
    -- (the shock stops the train; in automatic mode it leaves again by itself)
    report(alive and aside > 1.5 and test.maglev_runner.position.x > -160, string.format(
      "somebody hit by a Maglev is thrown aside and lives (health %.0f, %.1f tiles from the track, train at x = %.0f)",
      alive and victim.health or 0, aside, test.maglev_runner.position.x))
    if alive then victim.destroy() end
  end

  -- Role ability effects: every listed effect draws on a character.
  do
    local character = game.surfaces.nauvis.create_entity{name = "character", position = {x = -150, y = 260}, force = force}
    local names = remote.call("duo-stars", "ability_names")
    local drawn = 0
    for _, name in pairs(names) do
      if remote.call("duo-stars", "play_ability", character, name, {seconds = 1}) then drawn = drawn + 1 end
    end
    report(#names >= 6 and drawn == #names, "every role ability effect draws on a character (" .. drawn .. " / " .. #names .. ")")
    report(not remote.call("duo-stars", "play_ability", character, "no-such-effect"), "an unknown ability effect draws nothing")
    character.destroy()
  end

  helpers.write_file("duo-stars-selftest-runtime.txt", table.concat(lines, "\n") .. "\n", false)
end)
