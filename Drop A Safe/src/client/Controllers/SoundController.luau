-- Plays the sounds the server asks for, and the ones for picking things up.
local Players = game:GetService("Players")
local Remotes = require(game:GetService("ReplicatedStorage").Shared.Remotes)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local SoundController = {}
local player = Players.LocalPlayer

-- Roblox's own footsteps, jumps and landings follow the same volume as everything else
local function quiet(instance)
	if instance:IsA("Sound") then
		instance.SoundGroup = Sounds.Group
	end
end

function SoundController.Start()
	workspace.DescendantAdded:Connect(quiet)
	for _, instance in workspace:GetDescendants() do
		quiet(instance)
	end
	Remotes.Sound.OnClientEvent:Connect(function(name, position)
		Sounds.Cue(name, position)
	end)
	player:GetAttributeChangedSignal("Carrying"):Connect(function()
		local kind = player:GetAttribute("Carrying")
		if kind == "Safe" then
			Sounds.Cue("GrabSafe")
		elseif kind == "Loot" then
			Sounds.Cue(if player:GetAttribute("CarryStolen") then "Steal" else "GrabLoot")
		end
	end)
	Sounds.Preload()
end

return SoundController
