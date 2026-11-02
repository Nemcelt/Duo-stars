-- Raises the stack size of every stackable item to the configured value.
-- Stacks are only ever raised, never lowered; 0 disables the feature.

local target = settings.startup["duo-stars-stack-size"].value
if target <= 0 then return end

-- Item types whose stacks are raised. Armor, blueprints, selection tools and
-- items with inventories are left out on purpose: they stack to 1 for a reason.
local item_types = {
  "item",
  "ammo",
  "capsule",
  "gun",
  "item-with-entity-data",
  "module",
  "rail-planner",
  "repair-tool",
  "tool",
}

local function is_stackable(item)
  if (item.stack_size or 1) <= 1 then return false end
  for _, flag in pairs(item.flags or {}) do
    if flag == "not-stackable" then return false end
  end
  return true
end

for _, item_type in pairs(item_types) do
  for _, item in pairs(data.raw[item_type] or {}) do
    if is_stackable(item) and item.stack_size < target then
      item.stack_size = target
    end
  end
end
