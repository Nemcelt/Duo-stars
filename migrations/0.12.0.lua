-- 0.12.0: armor comes from the role (scripts/role-armor.lua). The conversion
-- itself runs in on_configuration_changed, once the scripts are loaded:
-- forces keep their armor level, worn armors become role armors with their
-- equipment, and stored armors are refunded.
storage.role_armor = storage.role_armor or {}
storage.role_armor.migrate = true
