-- Every research that makes robots faster also enlarges their battery, by the
-- same share (owner's request, 2026-12-29): the levels of Worker robot speed,
-- and the survey of Ion.

for _, technology in pairs(data.raw.technology) do
  local speed, battery = 0, false
  for _, effect in pairs(technology.effects or {}) do
    if effect.type == "worker-robot-speed" then speed = speed + effect.modifier end
    if effect.type == "worker-robot-battery" then battery = true end
  end
  if speed > 0 and not battery then
    table.insert(technology.effects, {type = "worker-robot-battery", modifier = speed})
  end
end
