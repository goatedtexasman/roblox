--[[
	Turns on pretend Roblox Plus, and checks what it does to income. After this, passes.client.lua
	also tests the daily safe and the gold name.
	Run in a silent playtest: node tools/studio.js fresh, then run Server tests/plus.server.lua
]]
local Debug = game.ServerStorage.Debug
local player = game.Players:GetPlayers()[1]
Debug:Invoke("Plus", false)
local results = {}
task.wait(0.5)
local before = player:GetAttribute("Income")
Debug:Invoke("Plus", true)
task.wait(0.3)
local after = player:GetAttribute("Income")
table.insert(results, (if player:GetAttribute("Plus") then "PASS" else "FAIL") .. "  Plus is on")
table.insert(results, (if math.abs(after - before * 1.1) < 0.001 then "PASS" else "FAIL") .. "  income " .. before .. " -> " .. after .. (if before == 0 then "  (nothing in the base, proves nothing)" else ""))
return table.concat(results, "\n")
