-- Run after tests/loop.client.lua in a "fresh" playtest: node tools/studio.js run Server tests/checkpoints.server.lua
local player = game:GetService("Players"):GetPlayers()[1]
local at = player:GetAttribute("Checkpoint") or 0
return (if at >= 6 then "PASS" else "FAIL") .. "  first-visit checkpoint " .. at .. " of 8"
