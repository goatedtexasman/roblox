--[[
	The safe as an actor in the cutscene, after its fall: it sits in the crater, breathes and rocks,
	swells with a flash each time the rarity goes up, and at the end it bursts.

	SafeActor.New(tier, ground, facing, parent) returns an actor. The caller runs actor:Update(dt)
	every frame and plays the sounds.
	  actor.Position   the middle of the safe right now, for a camera (without the trembling)
	  actor.Size       current scale, 1 = normal
	  actor.Height     studs above the ground, set by the caller
	  actor:Bump(color), actor:Rock(strength), actor:Glow(color?, amount), actor:Open(color), actor:Destroy()
]]
local Debris = game:GetService("Debris")
local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Models = require(Shared.Util.Models)
local Burst = require(script.Parent.Burst)
local Chunks = require(script.Parent.Chunks)

local SafeActor = {}
SafeActor.__index = SafeActor
local rng = Random.new()
local WHITE = Color3.new(1, 1, 1)
local DUST = Color3.fromRGB(205, 198, 185)
local FOOT = 2.8 -- from the middle down to the lowest point
local EDGE = 2.3 -- from the middle out to the edge it rocks on
local GROW = 1.09
local SETTLE, HOP, SQUASH, GROWING, FLASH, SWEEP = 0.4, 0.28, 0.2, 1, 0.35, 0.4 -- seconds
local SCALE_STEP = 0.006 -- ScaleTo touches every part, so smaller changes wait
local MAX_ROCK = math.rad(14)
local CHIPS = 6 -- a second, at full strength

function SafeActor.New(tier, ground, facing, parent)
	local folder = Instance.new("Folder")
	folder.Name = "SafeActor"
	local model = Models.Safe(tier)
	model.PrimaryPart.Anchored = true
	model.Parent = folder
	local glow = Instance.new("Highlight")
	glow.DepthMode = Enum.HighlightDepthMode.Occluded
	glow.OutlineColor = WHITE
	glow.Enabled = false
	glow.Adornee = model
	glow.Parent = folder
	local band = Burst.Part({ Name = "Band", Material = Enum.Material.Neon, Transparency = 1, Size = Vector3.one })
	band.Parent = folder
	local self = setmetatable({
		Tier = tier, Ground = ground, Base = CFrame.lookAt(ground, ground + facing),
		Folder = folder, Model = model, Highlight = glow, Band = band,
		Position = ground + Vector3.new(0, FOOT, 0), Size = 1, Height = 0,
		Age = 0, BumpAge = math.huge, Applied = 1, GrowFrom = 1, GrowTo = 1, Grown = 1,
		Strength = 0, Wanted = 0, Phase = 0, ChipDebt = 0,
		FlashColor = WHITE, GlowColor = WHITE, GlowAmount = 0,
		Opened = false, Over = false,
	}, SafeActor)
	self:Update(0)
	folder.Parent = parent
	return self
end

function SafeActor:_gone()
	return self.Opened or self.Over
end

function SafeActor:Bump(color)
	if self:_gone() then
		return
	end
	self.GrowFrom, self.GrowTo = self.Grown, self.GrowTo * GROW
	self.BumpAge = 0
	self.FlashColor = color
	self.Band.Color = color:Lerp(WHITE, 0.35)
	local floor = self.Ground + Vector3.new(0, self.Height, 0)
	Burst.Shockwave(floor, 8 * self.GrowTo, color, 0.45)
	Burst.Emit(self.Position, { { Burst.Sparks(0.55, color), 14 * Burst.Detail(self.Position) } }, color)
end

function SafeActor:Rock(strength)
	self.Wanted = math.clamp(strength, 0, 1)
end

function SafeActor:Glow(color, amount)
	self.GlowColor = color or WHITE
	self.GlowAmount = math.clamp(amount, 0, 1)
end

-- A small bit off one of the sides. It falls through the floor, so it needs no collisions.
function SafeActor:_chip(pose)
	local angle = rng:NextNumber(0, math.pi * 2)
	local out = Vector3.new(math.cos(angle), 0, math.sin(angle))
	local size = rng:NextNumber(0.3, 0.7) * self.Applied
	local chip = Burst.Part({
		Name = "Chip", Anchored = false, Material = self.Tier.Material,
		Color = self.Tier.Color:Lerp(WHITE, rng:NextNumber(0, 0.3)),
		Size = Vector3.new(size, size * 0.6, size),
		CFrame = CFrame.new(pose * ((out * 2.9 + Vector3.new(0, rng:NextNumber(-0.5, 2.4), 0)) * self.Applied)),
	})
	chip.AssemblyLinearVelocity = out * rng:NextNumber(8, 16) + Vector3.new(0, rng:NextNumber(22, 38), 0)
	chip.AssemblyAngularVelocity = rng:NextUnitVector() * 18
	TweenService:Create(chip, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.35), { Size = Vector3.one * 0.05 }):Play()
	Debris:AddItem(chip, 0.75)
end

-- The coloured flash and the steady glow share one Highlight
function SafeActor:_light()
	local flash = 0.8 * math.max(1 - self.BumpAge / FLASH, 0)
	local amount = math.max(flash, self.GlowAmount)
	local highlight = self.Highlight
	highlight.Enabled = amount > 0.01
	if highlight.Enabled then
		highlight.FillColor = self.GlowColor:Lerp(self.FlashColor, flash / (flash + self.GlowAmount))
		highlight.FillTransparency = 1 - amount
		highlight.OutlineTransparency = 1 - amount
	end
end

function SafeActor:_sweep(pose)
	local band = self.Band
	local t = self.BumpAge / SWEEP
	if t >= 1 then
		band.Transparency = 1
		return
	end
	local scale = self.Applied
	band.Size = Vector3.new(5.6, 0.7, 5.6) * scale
	band.CFrame = pose * CFrame.new(0, (-2.5 + 5.2 * t) * scale, 0)
	band.Transparency = 0.15 + 0.85 * t ^ 3
end

function SafeActor:Update(dt)
	if self:_gone() then
		return
	end
	self.Age += dt
	self.BumpAge += dt
	self.Strength += (self.Wanted - self.Strength) * (1 - math.exp(-8 * dt))
	self.Phase += dt * math.pi * 2 * (0.9 + 1.7 * self.Strength)
	local calm = if GuiService.ReducedMotionEnabled then 0.2 else 1

	-- Scale: growth that overshoots, breathing, and the squash as a hop lands
	local bump = self.BumpAge
	if bump < GROWING then
		self.Grown = self.GrowFrom + (self.GrowTo - self.GrowFrom) * (1 - math.exp(-5 * bump) * math.cos(18 * bump))
	else
		self.Grown = self.GrowTo
	end
	local hop, squash = 0, 0
	if bump < HOP then
		local t = bump / HOP
		hop = 4 * t * (1 - t)
	elseif bump < HOP + SQUASH then
		squash = 0.08 * math.sin((bump - HOP) / SQUASH * math.pi)
	end
	self.Size = self.Grown * (1 + 0.014 * math.sin(self.Age * 4.2) - squash)
	if math.abs(self.Size - self.Applied) > SCALE_STEP then
		self.Applied = self.Size
		self.Model:ScaleTo(self.Applied)
	end
	local scale = self.Applied

	local roll = MAX_ROCK * self.Strength * calm * math.sin(self.Phase)
	local pitch = 0
	if self.Age < SETTLE then
		local left = (1 - self.Age / SETTLE) ^ 2 * math.cos(self.Age * 16)
		roll += 0.24 * left
		pitch = 0.12 * left
	end
	-- It turns about whichever bottom edge is down, so it never sinks into the floor
	local edge = Vector3.new(-math.sign(roll), 0, math.sign(pitch)) * EDGE * scale
	local pose = self.Base * CFrame.new(edge + Vector3.new(0, self.Height + hop, 0))
		* CFrame.Angles(pitch, 0, roll) * CFrame.new(Vector3.new(0, FOOT * scale, 0) - edge)
	self.Position = pose.Position

	local shake = 0.16 * self.Strength ^ 2 * calm
	if shake > 0.001 then
		local function wobble(seed)
			return math.noise(self.Age * 22, seed) * 2 * shake
		end
		pose *= CFrame.new(wobble(1.5), 0, wobble(2.5)) * CFrame.Angles(0, wobble(3.5) * 0.4, 0)
	end
	self.Model:PivotTo(pose)
	self:_sweep(pose)
	self:_light()

	if self.Wanted >= 0.5 then
		self.ChipDebt = math.min(self.ChipDebt + dt * CHIPS * self.Wanted, 1)
		if self.ChipDebt >= 1 then
			self.ChipDebt = rng:NextNumber(-0.3, 0) -- uneven gaps look less like a machine
			if Burst.Detail(self.Position) > 0 then
				self:_chip(pose)
			end
		end
	end
end

function SafeActor:Open(color)
	if self:_gone() then
		return
	end
	self.Opened = true
	self.Highlight.Enabled = false
	self.Band.Transparency = 1
	self.Model.Parent = nil
	local tier, scale = self.Tier, self.Grown
	local middle, floor = self.Position, self.Ground + Vector3.new(0, self.Height, 0)
	local detail = Burst.Detail(middle)
	local low = middle - Vector3.new(0, 2, 0)
	Chunks.Throw(low, 10 * detail, tier.Color, tier.Material, 38)
	Chunks.Throw(low, 5 * detail, tier.Trim, Enum.Material.Metal, 46)
	Burst.FlashBall(middle, 8 * scale, WHITE)
	Burst.Shockwave(floor, 26 * scale, color, 0.6)
	if detail > 0 then
		Burst.Emit(floor + Vector3.new(0, 1, 0), { { Burst.Dust(1.1, DUST), 22 * detail } })
		Burst.Emit(middle, { { Burst.Sparks(1.1, color), 34 * detail } }) -- no lamp: it would tint everything around the loot
	end
end

function SafeActor:Destroy()
	if self.Over then
		return
	end
	self.Over = true
	self.Model:Destroy() -- Open takes it out of the folder
	self.Folder:Destroy()
end

return SafeActor
