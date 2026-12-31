-- Pipe (tools/models/families/pipe.py): every connection variant is a frame
-- of the pipes sheet (sheet.variants names them in order), its shadow baked
-- in; the frozen variants are the frames of the frost sheet. The window
-- pieces have a hole where their glass is: the window background and the
-- fluid (fluid background and flows, the vanilla ones) show through it, in
-- the window bounding boxes of the sheet. The visualisation icons stay vanilla.
--
-- Tiers are the metals of prototypes/pipes.lua: 1 the vanilla pipe, 2 bronze,
-- 3 titanium. When the vanilla pipe gets its look (looks.apply_singles), the
-- bronze and titanium pipes get theirs, and their items their icons.
--
-- Also the generic pipe covers (stubs closed by a blind flange):
-- pipe.covers(tier[, frozen]), and pipe.replace_covers(), to call from
-- data-final-fixes.lua, which puts them on every fluid box still drawn with
-- the vanilla pipe covers.
--
-- And the sockets joining the buildings to the pipes: pipe.add_sockets(), to
-- call after it.

local graphics = require("lib.graphics")
local power = require("prototypes.looks.boiler").power

local KEY = "pipe"
-- Tier -> the pipe and pipe to ground of that metal (prototypes/pipes.lua).
local METALS = {
  [2] = {pipe = "duo-stars-bronze-pipe", ground = "duo-stars-bronze-pipe-to-ground"},
  [3] = {pipe = "duo-stars-titanium-pipe", ground = "duo-stars-titanium-pipe-to-ground"},
}

local ok, sheets = pcall(require, "prototypes.looks.sheets.pipe")
if not ok or type(sheets) ~= "table" then sheets = {} end

local pipe = {entity = {type = "pipe", name = "pipe"}, METALS = METALS}

local EXTRA = {priority = "extra-high"}

local function frame(tier, sheet, name, pass, index)
  return power.frame(KEY, tier, sheet, name, pass, index, table.deepcopy(EXTRA))
end

--- The pipe covers of a metal (Sprite4Way), or their frozen overlays; nil without sheets.
function pipe.covers(tier, frozen)
  local sheet = sheets[tier]
  if not sheet then return nil end
  local covers = {}
  for i, direction in ipairs(sheet.covers) do
    if frozen then
      covers[direction] = frame(tier, sheet, "cover-frost", nil, i - 1)
    else
      covers[direction] = {layers = {
        frame(tier, sheet, "covers", nil, i - 1),
        frame(tier, sheet, "cover-shadows", "shadow", i - 1),
      }}
    end
  end
  return covers
end

--- Puts the covers of a metal on a fluid box (the frozen ones if it had some).
function pipe.dress_covers(box, tier)
  if type(box) ~= "table" or not sheets[tier] then return end
  box.pipe_covers = pipe.covers(tier)
  if box.pipe_covers_frozen then box.pipe_covers_frozen = pipe.covers(tier, true) end
end

--- Icons of a metal's item (pipe or "pipe-to-ground").
function pipe.icons(key, tier)
  return {{icon = graphics.path("icons/families/" .. key .. "-" .. tier .. ".png"), icon_size = 64}}
end

--- Gives the entity `name` of type `type` (and its item) the look of a metal,
--- with `apply(proto, tier, sheet)`.
function pipe.dress_metal(type, name, key, tier, sheet, apply)
  local proto = data.raw[type] and data.raw[type][name]
  if not (proto and sheet) then return end
  apply(proto, tier, sheet)
  proto.icon, proto.icons = nil, pipe.icons(key, tier)
  local item = data.raw.item[name]
  if item then item.icon, item.icons = nil, pipe.icons(key, tier) end
end

local function dress(proto, tier, sheet)
  local old = proto.pictures or {}
  local pictures = {}
  for name, picture in pairs(old) do  -- the fluid textures and the visualisation icons
    if string.find(name, "visualization", 1, true) or string.find(name, "flow", 1, true)
        or name == "fluid_background" then
      pictures[name] = picture
    end
  end
  for i, kind in ipairs(sheet.variants) do
    pictures[kind] = frame(tier, sheet, "pipes", nil, i - 1)
    pictures[kind .. "_frozen"] = frame(tier, sheet, "frost", nil, i - 1)
  end
  pictures.horizontal_window_background = frame(tier, sheet, "window-h", nil, 0)
  pictures.vertical_window_background = frame(tier, sheet, "window-v", nil, 0)
  proto.pictures = pictures
  proto.horizontal_window_bounding_box = table.deepcopy(sheet.windows.horizontal)
  proto.vertical_window_bounding_box = table.deepcopy(sheet.windows.vertical)
  pipe.dress_covers(proto.fluid_box, tier)
end

function pipe.apply(proto, tier, sheet, key)
  dress(proto, tier, sheet)
  if proto.name == "pipe" then
    for metal_tier, names in pairs(METALS) do
      pipe.dress_metal("pipe", names.pipe, KEY, metal_tier, sheets[metal_tier], dress)
    end
  end
end

-- Pipe covers of the base game and their Space Age frozen overlays.
local function vanilla(covers)
  if type(covers) ~= "table" then return false end
  for _, sprite in pairs(covers) do
    local layer = type(sprite) == "table" and (sprite.layers and sprite.layers[1] or sprite)
    local file = type(layer) == "table" and layer.filename
    if type(file) == "string" and (string.find(file, "^__base__/graphics/entity/pipe%-covers/pipe%-cover%-")
        or string.find(file, "^__space%-age__/graphics/entity/frozen/pipe%-covers/pipe%-cover%-")) then
      return true
    end
  end
  return false
end

-- The tint of recoloured vanilla covers, kept on ours.
local function tint_of(covers)
  local north = covers.north or {}
  return (north.layers and north.layers[1] and north.layers[1].tint) or north.tint
end

local function retint(covers, tint)
  if not tint then return covers end
  for _, sprite in pairs(covers) do
    local layer = sprite.layers and sprite.layers[1] or sprite
    layer.tint = table.deepcopy(tint)
  end
  return covers
end

-- Buildings whose model has ports at pipe size already.
local OWN_PORTS = {["boiler"] = true, ["storage-tank"] = true, ["heat-exchanger"] = true, ["steam-turbine"] = true}
-- Pieces that are pipes themselves, or reach the tile edge.
local NO_SOCKET = {["pipe"] = true, ["pipe-to-ground"] = true, ["infinity-pipe"] = true, ["valve"] = true}

local function four_way(name, shade)
  local pictures = {}
  for i, direction in ipairs(sheets[1].covers) do
    local picture = frame(1, sheets[1], name, nil, i - 1)
    pictures[direction] = shade
      and {layers = {picture, frame(1, sheets[1], shade, "shadow", i - 1)}} or picture
  end
  return pictures
end

--- Draws the socket on a fluid box. As its `pipe_picture`, it goes with the
--- fluid box: an assembling machine whose recipe needs no fluid shows none.
local function add_socket(box)
  if type(box) ~= "table" or not box.pipe_connections then return end
  for _, connection in pairs(box.pipe_connections) do
    local category = connection.connection_category
    if (connection.connection_type or "normal") ~= "normal"
        or (category and category ~= "default" and not (type(category) == "table" and category[1] == "default")) then
      return  -- underground, or plasma between fusion buildings
    end
  end
  box.pipe_picture = four_way("sockets", "socket-shadows")
  box.pipe_picture_frozen = four_way("socket-frost")
  box.mirrored_pipe_picture, box.mirrored_pipe_picture_frozen = nil, nil
  box.pipe_covers = four_way("socket-covers", "socket-cover-shadows")
  box.pipe_covers_frozen = four_way("socket-cover-frost")
  box.always_draw_covers = false  -- only where no pipe is connected
  -- it comes out from under the building, and stands before its front
  box.secondary_draw_orders = {north = -1, east = -1, south = 1, west = -1}
end

local function fix(box)
  if type(box) ~= "table" then return end
  if vanilla(box.pipe_covers) then box.pipe_covers = retint(pipe.covers(1), tint_of(box.pipe_covers)) end
  if vanilla(box.pipe_covers_frozen) then box.pipe_covers_frozen = pipe.covers(1, true) end
end

--- Calls `visit` on every fluid box of a prototype.
local function each_box(proto, visit)
  for field, value in pairs(proto) do
    if type(field) == "string" and type(value) == "table" then
      if field == "fluid_boxes" then
        for _, box in pairs(value) do visit(box) end
      elseif string.find(field, "fluid_box", 1, true) then
        visit(value)
      elseif field == "energy_source" then
        visit(value.fluid_box)
      end
    end
  end
end

--- Replaces the vanilla pipe covers (and frozen covers) of every fluid box of
--- every prototype with the iron ones. Call it from data-final-fixes.lua.
function pipe.replace_covers()
  if not sheets[1] then return end
  for _, prototypes in pairs(data.raw) do
    for _, proto in pairs(prototypes) do each_box(proto, fix) end
  end
end

-- Height of the pipe axis above the ground, in tiles (ZC in tools/models/families/pipe.py).
local AXIS = 0.25

--- The blue arrows of the fluid ports lie on the ground in the base game, below
--- our raised pipes: they are lifted to the axis of the pipe.
function pipe.lift_arrows()
  for _, sprites in pairs(data.raw["utility-sprites"]) do
    for _, name in pairs({"fluid_indication_arrow", "fluid_indication_arrow_both_ways"}) do
      if sprites[name] then sprites[name].shift = {0, -AXIS} end
    end
  end
end

--- Gives every building with fluid boxes its sockets, add-ons included. Call
--- it from data-final-fixes.lua.
function pipe.add_sockets()
  if not (sheets[1] and sheets[1].parts.sockets) then return end
  for type_name, prototypes in pairs(data.raw) do
    if not NO_SOCKET[type_name] then
      for name, proto in pairs(prototypes) do
        local family = string.gsub(string.gsub(name, "^duo%-stars%-", ""), "%-%d+$", "")
        if proto.collision_box and not OWN_PORTS[family] then each_box(proto, add_socket) end
      end
    end
  end
end

return pipe
