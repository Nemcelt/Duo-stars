-- Flamethrower turret (tools/models/families/flamethrower_turret.py): a fuel
-- tank skid in 8 directions and a cupola gun in 64, mounted ahead of the
-- centre; the nozzle lies down when folded and tilts up to fire. The fuel
-- inlets are part of the base (no pipe covers); the muzzle flame follows
-- the rendered nozzle tip.

local looks = require("prototypes.looks.kit")

local DIRS = {"north", "north_east", "east", "south_east", "south", "south_west", "west", "north_west"}

local function shifted(part, offset)
  return {part.shift[1] + offset[1], part.shift[2] + offset[2]}
end

return {
  entity = {type = "fluid-turret", name = "flamethrower-turret"},
  apply = function(proto, tier, sheet, key)
    local parts = sheet.parts
    -- frame k of a sheet with one frame per base direction
    local function still(name, pass, k, extra)
      local part = parts[name]
      return looks.part(key, tier, sheet, name, pass, looks.merge({
        frame_count = 1, line_length = 1, x = (k % part.line_length) * part.width,
        y = math.floor(k / part.line_length) * part.height}, extra))
    end
    -- the gun, at the mount of base direction `dir`
    local function gun(name, pass, dir, extra)
      return looks.part(key, tier, sheet, name, pass, looks.merge({
        direction_count = 64, frame_count = 1, line_length = 8, shift = shifted(parts[name], sheet.mount[dir])}, extra))
    end
    -- the gun rising along base direction k (row k of the extension sheet)
    local function extension(name, pass, k, extra)
      local part = parts[name]
      return looks.part(key, tier, sheet, name, pass, looks.merge({
        direction_count = 1, frame_count = sheet.extension_frames, line_length = sheet.extension_frames,
        y = (k - 1) * part.height, shift = shifted(part, sheet.mount[DIRS[k]])}, extra))
    end

    local base, prepared, attacking, folded, preparing, folding, indicator = {}, {}, {}, {}, {}, {}, {}
    for k, dir in ipairs(DIRS) do
      base[dir] = {layers = {
        still("base", nil, k - 1), still("base", "glow", k - 1), still("base-shade", "shadow", k - 1)}}
      indicator[dir] = still("led", "glow", k - 1)
      prepared[dir] = {layers = {gun("gun", nil, dir), gun("gun", "glow", dir), gun("gun-shade", "shadow", dir)}}
      attacking[dir] = {layers = {gun("gun", nil, dir), gun("gun", "glow", dir), gun("hot", "glow", dir),
        gun("gun-shade", "shadow", dir)}}
      local function rising(extra)
        return {layers = {extension("ext", nil, k, extra), extension("ext", "glow", k, extra),
          extension("ext-shade", "shadow", k, extra)}}
      end
      folded[dir] = rising({frame_count = 1, line_length = 1})
      preparing[dir] = rising()
      folding[dir] = rising({run_mode = "backward"})
    end
    proto.graphics_set = {base_visualisation = {render_layer = "object", secondary_draw_order = 0, animation = base}}
    proto.folded_animation = folded
    proto.preparing_animation = preparing
    proto.prepared_animation = prepared
    proto.attacking_animation = attacking
    proto.ending_attack_animation = table.deepcopy(attacking)
    proto.folding_animation = folding
    proto.not_enough_fuel_indicator_picture = indicator
    proto.enough_fuel_indicator_picture = table.deepcopy(indicator)
    if proto.fluid_box then  -- the inlets are modelled on the base
      proto.fluid_box.pipe_covers = nil
      proto.fluid_box.pipe_picture = nil
    end

    -- muzzle flame at the nozzle tip
    local mount = {}
    for _, dir in ipairs(DIRS) do mount[dir] = sheet.mount[dir] end
    local function rotations(list, pick)
      local out = {}
      for _, entry in ipairs(list) do table.insert(out, {frames = pick(entry)}) end
      return {rotations = out, direction_shift = table.deepcopy(mount)}
    end
    local tips, rises = sheet.muzzle.prepared, sheet.muzzle.extension
    local function one(p) return {p} end
    local function first(frames) return {frames[1]} end
    local function all(frames) return frames end
    local function reversed(frames)
      local out = {}
      for i = #frames, 1, -1 do table.insert(out, frames[i]) end
      return out
    end
    proto.prepared_muzzle_animation_shift = rotations(tips, one)
    proto.attacking_muzzle_animation_shift = rotations(tips, one)
    proto.ending_attack_muzzle_animation_shift = rotations(tips, one)
    proto.folded_muzzle_animation_shift = rotations(rises, first)
    proto.preparing_muzzle_animation_shift = rotations(rises, all)
    proto.folding_muzzle_animation_shift = rotations(rises, reversed)
  end,
}
