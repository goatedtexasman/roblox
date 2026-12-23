--[[
	The opening, in the wreck where the safe landed. The safe is still whole. It thumps once for every
	rarity it climbs, bigger each time, and stops at the real one. Then it rocks and cracks. From
	Legendary up it shoots into the air and crashes back down. It bursts, loot flickers past, and the
	real loot (LootController) appears at RevealAt. Mythic and Secret go rainbow.
	Everyone nearby sees this; the times of each act are in Config/Reveal.

	LootRoll.Play(spec) with spec = { Item, Tier = row of Config/Safes, Position = where the loot lies,
	RevealAt, Facing? = flat direction the safe looks, OnEvent? } returns a roll:
	  roll.Focus     what a camera should look at
	  roll.Size      how big the safe is now, 1 = normal
	  roll.Height    how far it has shot up, in studs
	  roll.Close     0 while the safe is whole, 1 once only the loot is left
	  roll:Cancel()  stop and clear everything up
	OnEvent(event, rarity): "Step" for each rarity, "Launch", "Open" when it bursts, "Done" at the end.
	The light rays stay behind the loot for the Hold time after that.
]]
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Reveal = require(Shared.Config.Reveal)
local Models = require(Shared.Util.Models)
local OddsTag = require(script.Parent.Parent.UI.OddsTag)
local Burst = require(script.Parent.Burst)
local Rays = require(script.Parent.Rays)
local SafeActor = require(script.Parent.SafeActor)

local LootRoll = {}
LootRoll.__index = LootRoll
local rng = Random.new()
local WHITE = Color3.new(1, 1, 1)
local LAUNCH_HEIGHT = 42
local FLICKERS = 7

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
		table.insert(list, pool[rng:NextInteger(1, #pool)])
	end
	rng:Shuffle(list)
	return list
end

-- Height over the launch, t from 0 to 1: shoot up, hang, crash down
local function launchHeight(t)
	if t < 0.5 then
		return LAUNCH_HEIGHT * (1 - (1 - t / 0.5) ^ 3)
	elseif t < 0.78 then
		return LAUNCH_HEIGHT
	end
	return LAUNCH_HEIGHT * (1 - ((t - 0.78) / 0.22) ^ 2)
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

function LootRoll:_climb(rank)
	local rarity = LootConfig.Rarities[rank]
	self.Color = rarity.Color
	if rank > 1 then
		self.Actor:Bump(rarity.Color)
	end
	self.Rays:Rainbow(rank >= Reveal.RainbowRank)
	self.Tag:Set(rarity.OneIn, rarity.Color)
	self.OnEvent("Step", rarity)
end

function LootRoll:_launch()
	self.Act = "Launch"
	self.ActAt = os.clock()
	local rainbow = self.Rank >= Reveal.RainbowRank
	-- The trail hangs on its own part, because the safe turns while it flies
	local carrier = Burst.Part({ Name = "Trail", Transparency = 1, Size = Vector3.one, Position = self.Actor.Position })
	carrier.Parent = self.Folder
	local left, right = Instance.new("Attachment"), Instance.new("Attachment")
	left.Position, right.Position = Vector3.new(0, 2.4, 0), Vector3.new(0, -2.4, 0)
	left.Parent, right.Parent = carrier, carrier
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = left, right
	trail.FaceCamera = true
	trail.Color = if rainbow then rainbowTrail() else ColorSequence.new(WHITE, self.Color)
	trail.Transparency = NumberSequence.new(0.1, 1)
	trail.Lifetime = 0.6
	trail.LightEmission, trail.LightInfluence = if rainbow then 0.15 else 0.7, 0
	trail.Parent = carrier
	self.Carrier = carrier
	self.Tag:Destroy()
	self.Tag = nil
	Burst.Shockwave(self.Ground, 18, self.Color, 0.4)
	Burst.Emit(self.Ground + Vector3.new(0, 1, 0), { { Burst.Dust(0.9, Color3.fromRGB(205, 198, 185)), 16 * Burst.Detail(self.Ground) } })
	self.OnEvent("Launch", self.Rarity)
end

function LootRoll:_open()
	self.Act = "Flick"
	self.Height = 0
	self.Actor.Height = 0
	self.Actor:Open(self.Color)
	self.OpenedAt = os.clock()
	if self.Tag then
		self.Tag:Destroy()
		self.Tag = nil
	end
	self.OnEvent("Open", self.Rarity)
end

function LootRoll:_update(dt)
	local now = os.clock()
	local camera = workspace.CurrentCamera
	if self.Actor then
		if self.Act == "Tease" then
			local t = math.clamp((now - self.ActAt) / self.ActLength, 0, 1)
			self.Actor:Rock(0.35 + 0.65 * t)
			self.Actor:Glow(nil, math.max(0, t - 0.6) * 2)
		elseif self.Act == "Launch" then
			self.Height = launchHeight(math.clamp((now - self.ActAt) / self.ActLength, 0, 1))
			self.Actor.Height = self.Height
			self.Actor:Glow(if self.Rank >= Reveal.RainbowRank then LootRoll.Rainbow() else self.Color, 0.6)
			self.Carrier.Position = self.Actor.Position
		end
		if self.Act == "Climb" then
			self.Actor:Rock(0.06 * self.Rung) -- every rarity makes it harder to keep shut
		end
		self.Actor:Update(dt)
		if not self.OpenedAt then
			self.Focus, self.Size = self.Actor.Position, self.Actor.Size
		end
	end
	if self.OpenedAt then
		local near = 1 - math.exp(-12 * dt)
		self.Focus = self.Focus:Lerp(self.Rest, near)
		self.Close += (1 - self.Close) * near
	end
	if self.Card then
		self.Card:PivotTo(CFrame.new(self.Rest) * CFrame.Angles(0, now * 6, 0))
	end
	if self.Tag then
		self.Tag:Place(self.Focus + Vector3.new(0, 3.4 * self.Size + 1, 0))
	end
	if camera then
		-- They grow with every rarity, flare up when it bursts and fade out at the end
		local strength = 0.35 + 0.08 * self.Rung
		if self.OpenedAt then
			strength += 0.4 * math.exp(-4 * (now - self.OpenedAt))
		end
		if self.Act == "Hold" then
			strength = math.min(strength, 0.5) -- behind the loot, not over it
			strength *= math.clamp((self.HoldEnds - now) / 0.4, 0, 1)
		end
		self.Rays:Place(self.Focus, camera.CFrame.Position, 9 + self.Rung * 0.9, self.Color:Lerp(WHITE, 0.45), math.min(strength, 1))
	end
end

function LootRoll:Cancel()
	if self.Gone then
		return
	end
	self.Gone = true
	self.Following:Disconnect()
	self.Actor:Destroy()
	self.Rays:Destroy()
	if self.Tag then
		self.Tag:Destroy()
	end
	self.Folder:Destroy()
end

function LootRoll:_run(ends, pace, times)
	local due = os.clock()
	-- Waits for the end of an act. Returns false when the roll was cancelled meanwhile.
	local function act(seconds)
		due += seconds * pace
		if due > os.clock() then
			task.wait(due - os.clock())
		end
		return not self.Gone
	end
	if not act(times.Land / 2) then
		return
	end
	self:_climb(1)
	if not act(times.Land / 2) then
		return
	end
	for rank = 2, self.Rank do
		self.Rung = rank
		self:_climb(rank)
		if not act(Reveal.Hops[rank]) then
			return
		end
	end
	self.Act, self.ActAt, self.ActLength = "Tease", os.clock(), math.max(times.Tease * pace, 0.05)
	if not act(times.Tease) then
		return
	end
	if times.Launch > 0 then
		self.ActLength = math.max(times.Launch * pace, 0.05)
		self:_launch()
		if not act(times.Launch) then
			return
		end
	end
	self:_open()
	for i = 1, FLICKERS do
		if self.Card then
			self.Card:Destroy()
		end
		self.Card = Models.Loot(self.Cards[(i - 1) % #self.Cards + 1])
		self.Card.PrimaryPart.Anchored = true
		self.Card:PivotTo(CFrame.new(self.Rest))
		self.Card.Parent = self.Folder
		-- Slower and slower, adding up to the whole act
		if not act(times.Flick * i / (FLICKERS * (FLICKERS + 1) / 2)) then
			return
		end
	end
	if ends > os.clock() then
		task.wait(ends - os.clock())
	end
	if self.Gone then
		return
	end
	self.Card:Destroy()
	self.Card = nil
	self.Act, self.HoldEnds = "Hold", os.clock() + times.Hold
	LootRoll.Finale(self.Ground, self.Item)
	self.OnEvent("Done", self.Rarity)
	task.wait(times.Hold)
	self:Cancel()
end

function LootRoll.Play(spec)
	local item = spec.Item
	local rank = Reveal.Rank(item.Rarity)
	local times = Reveal.Times(item.Rarity)
	local left = math.max(spec.RevealAt - workspace:GetServerTimeNow(), 0)
	local ground = spec.Position - Vector3.new(0, 2.6, 0)
	local facing = spec.Facing
	if not facing then
		local camera = workspace.CurrentCamera
		local flat = (camera.CFrame.Position - ground) * Vector3.new(1, 0, 1)
		facing = if flat.Magnitude > 0.1 then flat.Unit else Vector3.zAxis
	end
	local folder = Instance.new("Folder")
	folder.Name = "LootRoll"
	folder.Parent = workspace
	local actor = SafeActor.New(spec.Tier, ground, facing, folder)
	local self = setmetatable({
		Item = item, Rarity = LootConfig.RarityById[item.Rarity], Rank = rank, OnEvent = spec.OnEvent or function() end,
		Ground = ground, Rest = spec.Position + Vector3.new(0, 0.8, 0), Focus = actor.Position, Size = 1, Height = 0, Close = 0,
		Folder = folder, Actor = actor, Rays = Rays.New(folder), Tag = OddsTag.New(folder), Cards = deck(),
		Color = LootConfig.Rarities[1].Color, Rung = 1, Act = "Climb", Gone = false,
	}, LootRoll)
	self.Following = RunService.RenderStepped:Connect(function(dt)
		self:_update(dt)
	end)
	-- The message took a moment to arrive, so every act runs a touch faster to end on time
	task.spawn(self._run, self, os.clock() + left, left / times.Mystery, times)
	return self
end

return LootRoll
