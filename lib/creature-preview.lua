-- The Factoriopedia page of a creature: it stands on the checkerboard, alive,
-- as the base game shows its biters. Without a simulation the page shows a
-- still picture that does not look like our models.

--- `zoom`: 1.8 in the base game. `height`: how far above its feet to look, in
--- tiles (0.5 in the base game), more for a tall creature.
return function(name, zoom, height)
  return {
    init = string.format([[
      game.simulation.camera_zoom = %s
      game.simulation.camera_position = {0, 0}
      game.surfaces[1].build_checkerboard{{-40, -40}, {40, 40}}
      enemy = game.surfaces[1].create_entity{name = "%s", position = {0, 0}, direction = defines.direction.southwest}

      step_0 = function()
        if not enemy.valid then return end
        game.simulation.camera_position = {enemy.position.x, enemy.position.y - %s}
        script.on_nth_tick(1, function() step_0() end)
      end

      step_0()
    ]], zoom, name, height or 0.5),
  }
end
