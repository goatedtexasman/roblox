--[[
	Every sound in the game. Each thing a player does has its own.

	Play one with Sounds.Cue("Name") for the local player, or Sounds.Cue("Name", position) to put
	it in the world. The server asks for one with Remotes.Sound (name, position?).

	To change a volume, edit Volume here. Volumes are evened out by measurement, because the
	files differ a lot, so a bigger number does not mean a louder sound. Master changes them all,
	footsteps and jumps included.
	Start skips silence at the front of a file, Length cuts it off, Speed also changes the pitch.
	Numbered ids are from the ProSoundEffects library that Roblox licenses for every game.
]]
local Debris = game:GetService("Debris")
local ContentProvider = game:GetService("ContentProvider")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local TestMode = require(game:GetService("ReplicatedStorage").Shared.Util.TestMode)

local Sounds = { Master = 0.3 }

local group = Instance.new("SoundGroup")
group.Name = "Effects"
group.Volume = if TestMode then 0 else Sounds.Master
group.Parent = SoundService
Sounds.Group = group

Sounds.List = {
	-- Safes
	GrabSafe = { Id = 9119075953, Volume = 0.22, Start = 0.2, Length = 1.4 }, -- metal thunk
	Throw = { Id = 9120714219, Volume = 0.15, Start = 0.15 }, -- whoosh
	Whistle = { Id = 9119198140, Volume = 0.45 }, -- slide whistle on the way down
	Wind = { Id = "rbxasset://sounds/action_falling.ogg", Volume = 0.3 },
	Boom = { Id = "rbxasset://sounds/impact_explosion_03.mp3", Volume = 0.1 }, -- smash: the bang...
	Metal = { Id = 9125668193, Volume = 0.06 }, -- ...the safe crumpling...
	Rubble = { Id = 9125869505, Volume = 0.04 }, -- ...and the debris
	Wreck = { Id = 9126242233, Volume = 0.12, Start = 1.6, Length = 1 }, -- props breaking
	Bounce = { Id = 9116503994, Volume = 0.12, Start = 0.5, Length = 1 }, -- hollow drum
	Lift = { Id = 9114302479, Volume = 0.3, Length = 1.4 }, -- elevator chime

	-- Loot
	GrabLoot = { Id = 9117848644, Volume = 0.12 }, -- pop
	Deliver = { Id = 9126073001, Volume = 0.55 }, -- bright ding
	Sell = { Id = 9117246377, Volume = 0.55, Start = 0.15, Length = 1.5 }, -- coins into a slot
	Coins = { Id = 9117243153, Volume = 0.9, Start = 0.4, Length = 0.8 }, -- wreckage bonus

	-- Opening a safe: one tick per rarity passed, then the sound of the real one
	Tick = { Id = "rbxasset://sounds/volume_slider.ogg", Volume = 0.12 },
	Dial = { Id = "rbxasset://sounds/volume_slider.ogg", Volume = 0.5 }, -- one notch of the safe's dial
	DialStop = { Id = "rbxasset://sounds/volume_slider.ogg", Volume = 0.8, Speed = 0.55 }, -- the dial catching
	Common = { Id = 9117848338, Volume = 0.1 },
	Uncommon = { Id = 9126073318, Volume = 0.45 },
	Rare = { Id = 9116395085, Volume = 2.5, Start = 0.15, Length = 1.8 },
	Epic = { Id = 9119448154, Volume = 0.55, Start = 1.7, Length = 1.2 },
	Legendary = { Id = 9114898840, Volume = 0.5, Start = 0.15 }, -- kazoo fanfare
	Mythic = { Id = 9125635426, Volume = 0.26, Start = 0.15 },
	Secret = { Id = 9114630822, Volume = 0.36, Start = 0.15 }, -- gong

	-- Stealing and fighting
	Steal = { Id = 9116426727, Volume = 0.25, Start = 0.5, Length = 1.8 }, -- sneaky flutter
	Robbed = { Id = 9113085764, Volume = 0.4 }, -- alarm
	Returned = { Id = 9126072453, Volume = 0.16, Start = 0.15 },
	Lost = { Id = 9119198150, Volume = 0.8 }, -- sad slide whistle
	Lock = { Id = 9119197518, Volume = 0.27, Start = 0.95, Length = 1.7 }, -- sliding bolt
	PanSwing = { Id = 9120709477, Volume = 0.2, Start = 0.15 },
	PanHit = { Id = 9119072660, Volume = 0.08 }, -- clang
	Flatten = { Id = 9120649423, Volume = 0.7 }, -- squish
	LookUp = { Id = 9113083860, Volume = 0.7, Start = 0.35, Length = 0.8 }, -- warning beeps

	-- Menus and events
	Open = { Id = 9119717523, Volume = 1.4 },
	Close = { Id = 9119717529, Volume = 1.4, Speed = 0.8 },
	Upgrade = { Id = 9119834248, Volume = 0.5 },
	Rebirth = { Id = 9114898154, Volume = 0.45, Start = 0.35 }, -- long kazoo fanfare
	Lucky = { Id = 9119447936, Volume = 1, Start = 0.5, Length = 2 }, -- bell tree
	Airdrop = { Id = 9118805558, Volume = 0.35, Length = 1.4 }, -- klaxon
	Error = { Id = 9113085321, Volume = 0.22, Start = 0.4, Length = 0.35 }, -- short buzz
}

-- volume and speed multiply the numbers in the list
function Sounds.New(name, parent, volume, speed)
	local cue = Sounds.List[name]
	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = if type(cue.Id) == "number" then "rbxassetid://" .. cue.Id else cue.Id
	sound.Volume = cue.Volume * (volume or 1)
	sound.PlaybackSpeed = (cue.Speed or 1) * (speed or 1)
	sound.TimePosition = cue.Start or 0
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = 40
	sound.RollOffMaxDistance = 700
	sound.SoundGroup = group
	sound.Parent = parent
	return sound
end

function Sounds.Cue(name, position, volume, speed)
	local cue = Sounds.List[name]
	if not cue then
		warn("[Sounds] No sound called", name)
		return
	end
	local holder = SoundService
	if position then
		holder = Instance.new("Attachment")
		holder.Parent = workspace.Terrain
		holder.WorldPosition = position
		Debris:AddItem(holder, 8)
	end
	local sound = Sounds.New(name, holder, volume, speed)
	sound:Play()
	sound.TimePosition = cue.Start or 0
	if cue.Length then
		task.delay(cue.Length, function()
			TweenService:Create(sound, TweenInfo.new(0.2), { Volume = 0 }):Play()
		end)
	end
	Debris:AddItem(sound, 8)
end

-- The safe's dial spinning up to the next rarity, then catching. rank is 1 for Common up to 7
-- for Secret: the higher it is, the faster and higher the notches go by.
function Sounds.Dial(rank)
	local gap = 0.075 - 0.0075 * (rank - 1)
	local notches = 3 + rank
	for i = 1, notches do
		task.delay((i - 1) * gap, Sounds.Cue, "Dial", nil, 1, 0.9 + 0.08 * rank + 0.015 * i)
	end
	task.delay(notches * gap, Sounds.Cue, "DialStop", nil, 1, 0.9 + 0.07 * rank)
end

-- Loads everything up front so the first smash is not silent
function Sounds.Preload()
	local list = {}
	for name in Sounds.List do
		table.insert(list, Sounds.New(name, nil))
	end
	ContentProvider:PreloadAsync(list)
	for _, sound in list do
		sound:Destroy()
	end
end

return Sounds
