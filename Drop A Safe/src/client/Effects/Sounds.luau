-- The sounds that ship with Roblox, played at a place in the world or straight to the player.
local Debris = game:GetService("Debris")
local SoundService = game:GetService("SoundService")

local Sounds = {
	Boom = "rbxasset://sounds/impact_explosion_03.mp3",
	Splash = "rbxasset://sounds/impact_water.mp3",
	Wind = "rbxasset://sounds/action_falling.ogg",
	Land = "rbxasset://sounds/action_jump_land.mp3",
	Jump = "rbxasset://sounds/action_jump.mp3",
	Tick = "rbxasset://sounds/volume_slider.ogg",
	Ouch = "rbxasset://sounds/ouch.ogg",
}

function Sounds.New(id, volume, speed, parent)
	local sound = Instance.new("Sound")
	sound.SoundId = id
	sound.Volume = volume
	sound.PlaybackSpeed = speed or 1
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = 40
	sound.RollOffMaxDistance = 700
	sound.Parent = parent
	return sound
end

function Sounds.At(position, id, volume, speed)
	local holder = Instance.new("Attachment")
	holder.Parent = workspace.Terrain
	holder.WorldPosition = position
	Sounds.New(id, volume, speed, holder):Play()
	Debris:AddItem(holder, 4)
end

function Sounds.Play(id, volume, speed)
	local sound = Sounds.New(id, volume, speed, SoundService)
	sound:Play()
	Debris:AddItem(sound, 4)
end

-- A run of rising ticks: 2 notes for a sale, more for rarer loot
function Sounds.Chime(notes, volume)
	task.spawn(function()
		for i = 1, notes do
			Sounds.Play(Sounds.Tick, volume or 1, 0.9 + i * 0.18)
			task.wait(0.07)
		end
	end)
end

return Sounds
