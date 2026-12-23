--[[
	The mystery after a smash: something floats over the wreck and flickers between random loot,
	slower and slower. The rarer the real one, the harder it shakes towards the end. From Legendary up
	it turns into a glowing shape, shoots into the air and crashes back down; Mythic and Secret glow
	in rainbow colours. The real loot (LootController) appears the moment this ends.

	LootRoll.Play(item, position, revealAt, onStep?) returns a roll:
	  roll.Position   where the item is right now, for a camera to follow
	  roll.Height     how far it has shot up, in studs
	  roll:Cancel()   stop without the finale
	onStep(rarity, event) runs on every flicker ("Step"), on "Launch" and at the end ("Done").
]]
local GuiService = game:GetService("GuiService")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Reveal = require(Shared.Config.Reveal)
local Models = require(Shared.Util.Models)
local Burst = require(script.Parent.Burst)

local LootRoll = {}
LootRoll.__index = LootRoll
local rng = Random.new()
local FLAT = CFrame.Angles(0, 0, math.rad(90))
local FLOAT = 1.2 -- studs above where the loot will lie, so it clears the rubble
local LAUNCH_HEIGHT = 42
local FASTEST, SLOWEST = 0.07, 0.32 -- seconds between flickers, first and last

function LootRoll.Rainbow(offset)
	return Color3.fromHSV((os.clock() * 0.6 + (offset or 0)) % 1, 0.75, 1)
end

local function rainbowTrail()
	local keys = {}
	for i = 0, 6 do
		keys[i + 1] = ColorSequenceKeypoint.new(i / 6, Color3.fromHSV(i / 7, 0.75, 1))
	end
	return ColorSequence.new(keys)
end

-- One item of every rarity in a random order, so the flicker says nothing about the real one
local function deck()
	local list = {}
	for _, rarity in LootConfig.Rarities do
		local pool = LootConfig.ByRarity[rarity.Id]
		local item = pool[rng:NextInteger(1, #pool)]
		local model = Models.Loot(item)
		model.PrimaryPart.Anchored = true
		table.insert(list, { Rarity = rarity, Model = model })
	end
	rng:Shuffle(list)
	return list
end

-- Height over the launch, t from 0 to 1: crouch, shoot up, hang, crash down
local function launchHeight(t)
	if t < 0.14 then
		return -0.7 * math.sin(t / 0.14 * math.pi)
	elseif t < 0.6 then
		local rise = (t - 0.14) / 0.46
		return LAUNCH_HEIGHT * (1 - (1 - rise) ^ 3)
	elseif t < 0.8 then
		return LAUNCH_HEIGHT
	end
	return LAUNCH_HEIGHT * (1 - ((t - 0.8) / 0.2) ^ 2)
end

function LootRoll:_tint(color)
	self.Disc.Color = color
	self.Lamp.Color = color
end

function LootRoll:_show(model)
	if self.Model and self.Model ~= model then
		self.Model.Parent = nil
	end
	self.Model = model
	model:PivotTo(CFrame.new(self.Position))
	model.Parent = self.Folder
end

function LootRoll:_launch()
	local color = self.Rarity.Color
	local real = Models.Loot(self.Item)
	real.PrimaryPart.Anchored = true
	table.insert(self.Made, real)
	self:_show(real)
	-- Only its outline shape shows until it lands
	local glow = Instance.new("Highlight")
	glow.FillTransparency, glow.OutlineColor = 0, Color3.new(1, 1, 1)
	glow.FillColor = color
	glow.DepthMode = Enum.HighlightDepthMode.Occluded
	glow.Adornee = real
	glow.Parent = self.Folder
	self.Glow = glow
	local top, bottom = Instance.new("Attachment"), Instance.new("Attachment")
	top.Position, bottom.Position = Vector3.new(0, 1.6, 0), Vector3.new(0, -1.6, 0)
	top.Parent, bottom.Parent = real.PrimaryPart, real.PrimaryPart
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = top, bottom
	trail.FaceCamera = true
	trail.Color = if self.IsRainbow then rainbowTrail() else ColorSequence.new(Color3.new(1, 1, 1), color)
	trail.Transparency = NumberSequence.new(0.1, 1)
	trail.Lifetime = 0.6
	trail.LightEmission, trail.LightInfluence = if self.IsRainbow then 0.15 else 0.7, 0
	trail.Parent = real.PrimaryPart
	Burst.Shockwave(self.Ground, 16, color, 0.4)
	Burst.Emit(self.Ground + Vector3.new(0, 1, 0), { { Burst.Dust(0.9, Color3.fromRGB(205, 198, 185)), 16 * Burst.Detail(self.Ground) } })
end

-- The rings and sparks that go with the real loot appearing
function LootRoll.Finale(ground, item)
	local rank = Reveal.Rank(item.Rarity)
	local color = LootConfig.RarityById[item.Rarity].Color
	if rank < 3 then
		return
	end
	local detail = math.max(Burst.Detail(ground), 0.2)
	local rainbow = rank >= Reveal.RainbowRank
	Burst.Shockwave(ground, 10 + rank * 5, color, 0.7)
	if rank >= Reveal.LaunchRank then
		Burst.Emit(ground + Vector3.new(0, 1, 0), { { Burst.Dust(1.2, Color3.fromRGB(205, 198, 185)), 24 * detail } })
	end
	for i = 1, if rainbow then 5 else 1 do
		local tint = if rainbow then Color3.fromHSV(i / 5, 0.75, 1) else color
		task.delay(i * 0.07, function()
			if rainbow then
				Burst.Shockwave(ground + Vector3.new(0, i * 0.3, 0), 14 + i * 6, tint, 0.7)
			end
			Burst.Emit(ground + Vector3.new(0, 3, 0), { { Burst.Sparks(0.8 + rank * 0.08, tint), rank * (if rainbow then 3 else 7) * detail } }, if rainbow then nil else tint) -- five lamps at once would white out the screen
		end)
	end
end

function LootRoll:_clean()
	self.Over = true
	self.Following:Disconnect()
	for _, model in self.Made do
		model:Destroy()
	end
	self.Folder:Destroy()
end

function LootRoll:Cancel()
	if not self.Over then
		self:_clean()
	end
end

function LootRoll:_place(ends)
	local now = os.clock()
	local rank = self.Rank
	local shake, spin
	if self.LaunchedAt then
		self.Height = launchHeight(math.clamp((now - self.LaunchedAt) / math.max(ends - self.LaunchedAt, 0.05), 0, 1))
		shake, spin = 0.1, now * 14
		if self.IsRainbow then
			local color = LootRoll.Rainbow()
			self.Glow.FillColor = color
			self:_tint(color)
		end
	else
		-- Every roll starts out the same. How much it shakes by the end is the hint.
		local progress = math.clamp((now - self.StartedAt) / math.max(self.RollEnds - self.StartedAt, 0.05), 0, 1)
		shake, spin = 0.03 + rank * 0.055 * progress ^ 2, now * 3
	end
	if GuiService.ReducedMotionEnabled then
		shake *= 0.2
	end
	self.Position = self.Base + Vector3.new(0, self.Height, 0)
	local function wobble(seed)
		return math.noise(now * 22, seed) * 2 * shake
	end
	if self.Model then
		self.Model:PivotTo(CFrame.new(self.Position + Vector3.new(wobble(1), wobble(2), wobble(3)))
			* CFrame.Angles(wobble(4) * 1.6, spin, wobble(5) * 1.6))
	end
end

function LootRoll.Play(item, position, revealAt, onStep)
	onStep = onStep or function() end
	local left = math.max(revealAt - workspace:GetServerTimeNow(), 0)
	local rank = Reveal.Rank(item.Rarity)
	local now = os.clock()
	local ends = now + left
	local launch = math.min(Reveal.Times(item.Rarity).Launch, left)
	local folder = Instance.new("Folder")
	folder.Name = "LootRoll"
	folder.Parent = workspace
	local self = setmetatable({
		Item = item, Rarity = LootConfig.RarityById[item.Rarity], Rank = rank, IsRainbow = rank >= Reveal.RainbowRank,
		Ground = position - Vector3.new(0, 2.5, 0), Base = position + Vector3.new(0, FLOAT, 0), Position = position, Height = 0,
		StartedAt = now, RollEnds = ends - launch, Folder = folder, Made = {}, Over = false,
	}, LootRoll)
	local cards = deck()
	for _, card in cards do
		table.insert(self.Made, card.Model)
	end
	self.Disc = Burst.Part({ Name = "Glow", Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon, Transparency = 0.45, Size = Vector3.new(0.15, 9, 9), CFrame = CFrame.new(self.Ground + Vector3.new(0, 0.15, 0)) * FLAT })
	self.Disc.Parent = folder
	self.Lamp = Instance.new("PointLight")
	self.Lamp.Brightness, self.Lamp.Range = 1.5, 16
	self.Lamp.Parent = self.Disc
	self.Following = RunService.RenderStepped:Connect(function()
		self:_place(ends)
	end)

	task.spawn(function()
		local index = 0
		while not self.Over and os.clock() < self.RollEnds do
			index += 1
			local card = cards[(index - 1) % #cards + 1]
			self:_show(card.Model)
			self:_tint(card.Rarity.Color)
			onStep(card.Rarity, "Step")
			local progress = (os.clock() - now) / math.max(self.RollEnds - now, 0.05)
			local pause = FASTEST + (SLOWEST - FASTEST) * math.clamp(progress, 0, 1) ^ 2
			task.wait(math.min(pause, self.RollEnds - os.clock()))
		end
		if self.Over then
			return
		end
		if launch > 0 then
			self:_tint(self.Rarity.Color)
			self:_launch()
			self.LaunchedAt = os.clock()
			onStep(self.Rarity, "Launch")
			task.wait(ends - os.clock())
			if self.Over then
				return
			end
		end
		self:_clean()
		LootRoll.Finale(self.Ground, item)
		onStep(self.Rarity, "Done")
	end)
	return self
end

return LootRoll
