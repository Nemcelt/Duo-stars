-- Merged chests (prototypes/merge-chests.lua, scripts/merge-chests.lua): names
-- and sizes shared by the data and control stages.
--
-- A merged chest of a base chest is one entity per size a x b (a >= b, at
-- most MAX x MAX), placed north for a wide chest (a across, b down) and east
-- for the same size turned (b across, a down). Its look depends on the shape:
-- "long" (1 x N), "warehouse" (both sides 2 to WAREHOUSE_MAX) or "depot"
-- (larger).

local merge = {}

merge.MAX = 6
merge.WAREHOUSE_MAX = 4
merge.CHESTS = {
  "wooden-chest", "iron-chest", "steel-chest",
  "active-provider-chest", "passive-provider-chest", "storage-chest", "buffer-chest", "requester-chest",
}
merge.TOOL = "duo-stars-merge-chests"

local is_chest = {}
for _, name in ipairs(merge.CHESTS) do is_chest[name] = true end

function merge.is_chest(name) return is_chest[name] == true end

--- Name of the merged `chest` of size a x b (a >= b).
function merge.name(chest, a, b)
  return "duo-stars-merged-" .. chest .. "-" .. a .. "x" .. b
end

--- Base chest, a and b of a merged chest name, or nil.
function merge.parse(name)
  local chest, a, b = string.match(name or "", "^duo%-stars%-merged%-(.+)%-(%d+)x(%d+)$")
  if not (chest and is_chest[chest]) then return nil end
  return chest, tonumber(a), tonumber(b)
end

--- Every size {a, b} with a >= b and at least 2 chests.
function merge.sizes()
  local out = {}
  for a = 2, merge.MAX do
    for b = 1, a do table.insert(out, {a, b}) end
  end
  return out
end

--- "long", "warehouse" or "depot".
function merge.shape(a, b)
  if b == 1 then return "long" end
  if a <= merge.WAREHOUSE_MAX then return "warehouse" end
  return "depot"
end

--- Prototype name and direction of a rectangle `width` across and `height`
--- down, or nil if that size cannot merge.
function merge.for_rectangle(chest, width, height)
  local a, b = math.max(width, height), math.min(width, height)
  if a > merge.MAX or a * b < 2 then return nil end
  return merge.name(chest, a, b), width >= height and defines.direction.north or defines.direction.east
end

return merge
