--[[
	Quiet background music, in a shuffled order that never plays the same track twice in a row.

	Master is the volume of all of it. Loudness is each track's measured average, used to make
	them equally loud, so a new track needs one too (Sound.PlaybackLoudness at Volume 1).
	All tracks are by APM Music, which Roblox licenses for every game. Find more in the
	Creator Store under Audio > Music.
]]
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local MusicController = {
	Master = 0.004, -- about a third as loud as a typical sound effect
	Tracks = {
		{ Name = "Spicy Way", Id = 1835614095, Loudness = 0.149 },
		{ Name = "Seventies Swing", Id = 1835561411, Loudness = 0.204 },
		{ Name = "Funky Fabio", Id = 1835533157, Loudness = 0.238 },
		{ Name = "Bossa Nova Party", Id = 1845764031, Loudness = 0.232 },
		{ Name = "Electro Bossa Nova", Id = 1839198678, Loudness = 0.238 },
		{ Name = "Swinging Hips", Id = 1836568532, Loudness = 0.23 },
	},
}
local FADE = 3
local GAP = 4 -- seconds of quiet between tracks

function MusicController.Start()
	local group = Instance.new("SoundGroup")
	group.Name = "Music"
	group.Volume = if game:GetService("RunService"):IsStudio() and ReplicatedStorage:GetAttribute("Muted") then 0 else 1 -- muted in "studio.js fresh"
	group.Parent = SoundService

	local sound = Instance.new("Sound")
	sound.Name = "Music"
	sound.SoundGroup = group
	sound.Parent = SoundService

	local rng = Random.new()
	local order = table.clone(MusicController.Tracks)
	local last
	while true do
		rng:Shuffle(order)
		if order[1] == last then
			table.insert(order, table.remove(order, 1))
		end
		for _, track in order do
			last = track
			sound.Volume = 0
			sound.SoundId = "rbxassetid://" .. track.Id
			ContentProvider:PreloadAsync({ sound })
			if sound.IsLoaded then
				sound:SetAttribute("Track", track.Name)
				sound.TimePosition = 0
				sound:Play()
				TweenService:Create(sound, TweenInfo.new(FADE), { Volume = MusicController.Master / track.Loudness }):Play()
				sound.Ended:Wait()
			else
				warn("[Music] Could not load", track.Name)
			end
			task.wait(GAP)
		end
	end
end

return MusicController
