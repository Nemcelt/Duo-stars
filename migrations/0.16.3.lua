-- 0.16.3: the sprint replaces the ping: remove the map tags it left.
for _, entry in pairs(storage.duo and storage.duo.ping_tags or {}) do
  if entry.tag and entry.tag.valid then entry.tag.destroy() end
end
if storage.duo then storage.duo.ping_tags = nil end
