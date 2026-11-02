-- Lets several script modules listen to the same event: Factorio accepts only
-- one handler per event, so each module returns a table of handlers and this
-- dispatcher registers one function that calls them all.
--
-- A module may define: on_init, on_configuration_changed, events = {[event] = fn},
-- on_nth_tick = {[ticks] = fn}, event_filters = {[event] = {filters...}}.
-- Filters from several modules on the same event are combined (OR).

local events = {}

function events.register(modules)
  local handlers = {}
  local nth_tick = {}
  local filters = {}

  for _, module in pairs(modules) do
    for event, list in pairs(module.event_filters or {}) do
      filters[event] = filters[event] or {}
      for _, filter in pairs(list) do table.insert(filters[event], filter) end
    end
    for event, handler in pairs(module.events or {}) do
      handlers[event] = handlers[event] or {}
      table.insert(handlers[event], handler)
    end
    for ticks, handler in pairs(module.on_nth_tick or {}) do
      nth_tick[ticks] = nth_tick[ticks] or {}
      table.insert(nth_tick[ticks], handler)
    end
  end

  for event, list in pairs(handlers) do
    script.on_event(event, function(e)
      for _, handler in ipairs(list) do handler(e) end
    end, filters[event])
  end

  for ticks, list in pairs(nth_tick) do
    script.on_nth_tick(ticks, function(e)
      for _, handler in ipairs(list) do handler(e) end
    end)
  end

  script.on_init(function()
    for _, module in pairs(modules) do
      if module.on_init then module.on_init() end
    end
  end)

  script.on_configuration_changed(function(data)
    for _, module in pairs(modules) do
      if module.on_configuration_changed then module.on_configuration_changed(data) end
    end
  end)
end

return events
