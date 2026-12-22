--[[
	Checks that every sound in Effects/Sounds loads. Nearly silent.
	  node tools/studio.js run Client tests/sounds.client.lua
]]
local Sounds = require(game.Players.LocalPlayer.PlayerScripts.Client.Effects.Sounds)
local list, bad = {}, {}
for name in Sounds.List do
	local sound = Sounds.New(name, game.SoundService, 0.02)
	table.insert(list, sound)
end
local stop = os.clock() + 15
repeat
	task.wait(0.1)
	local waiting = false
	for _, sound in list do
		waiting = waiting or not sound.IsLoaded
	end
until not waiting or os.clock() > stop
for _, sound in list do
	if not sound.IsLoaded or sound.TimeLength <= (Sounds.List[sound.Name].Start or 0) then
		table.insert(bad, sound.Name)
	end
	sound:Destroy()
end
return if #bad == 0 then "PASS  all " .. #list .. " sounds load" else "FAIL  " .. table.concat(bad, ", ")
