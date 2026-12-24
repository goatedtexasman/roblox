--[[
	Keeps the player in cash while tests/rebirth.client.lua rebirths again and again. It waits a
	moment before topping up, so the test can see what a rebirth leaves behind. Runs for 2 minutes.
	Start it first, at the same time as the client test:
	  node tools/studio.js run Server tests/rebirth.server.lua
]]
local Players = game:GetService("Players")
local stop = os.clock() + 120
repeat
	local player = Players:GetPlayers()[1]
	if player and (player:GetAttribute("Cash") or 0) < 1e11 then
		task.wait(1.5)
		game.ServerStorage.Debug:Invoke("Cash", 1e12)
	end
	task.wait(0.2)
until os.clock() > stop
return "done"
