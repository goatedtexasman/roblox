--[[
	A slowly turning sunburst that stands behind something and always faces the camera.

	Rays.New(parent) returns rays, invisible until placed:
	  rays:Place(center, eye, radius, color, strength)   every frame; strength 0 to 1 fades them
	  rays:Rainbow(on)   every ray cycles through its own hue instead of color
	  rays:Destroy()
]]
local Burst = require(script.Parent.Burst)

local Rays = {}
Rays.__index = Rays
local COUNT = 16
local SHORT = 0.72 -- every other ray is this much of the full length
local SPREAD = 0.21 -- width at the tip per stud of length; about half of each ray's slice, the rest is gap
local BEHIND = 3 -- studs behind the center, seen from the eye
local TURN = 0.25 -- radians per second
local HUES, HUE_SPEED = 60, 0.3
local WHITE = Color3.new(1, 1, 1)

-- Where along the ray, and how opaque it is there at full strength
local FADE = { { 0, 0.75 }, { 0.4, 0.6 }, { 0.75, 0.3 }, { 1, 0 } }

local function tint(color)
	return ColorSequence.new(color:Lerp(WHITE, 0.35), color)
end

-- Made once, so cycling the rainbow creates nothing
local rainbow = {}
for i = 1, HUES do
	rainbow[i] = tint(Color3.fromHSV((i - 1) / HUES, 0.75, 1))
end

local function fade(strength)
	local keys = {}
	for i, key in FADE do
		keys[i] = NumberSequenceKeypoint.new(key[1], 1 - key[2] * strength)
	end
	return NumberSequence.new(keys)
end

function Rays.New(parent)
	local part = Burst.Part({ Name = "Rays", Size = Vector3.one, Transparency = 1 })
	local middle = Instance.new("Attachment")
	middle.Parent = part
	local list = {}
	for i = 1, COUNT do
		local angle = (i - 1) / COUNT * math.pi * 2
		local tip = Instance.new("Attachment")
		tip.Parent = part
		local beam = Instance.new("Beam")
		beam.Enabled = false
		beam.Attachment0, beam.Attachment1 = middle, tip
		beam.FaceCamera = true
		beam.Segments = 8 -- the fade is only worked out at the segment ends
		beam.LightEmission, beam.LightInfluence = 0.25, 0 -- more washes out the loot in front
		beam.Width0 = 0.05
		beam.Parent = part
		list[i] = {
			Beam = beam, Tip = tip, Hue = 0,
			Direction = Vector3.new(math.cos(angle), math.sin(angle), 0),
			Length = if i % 2 == 0 then SHORT else 1,
		}
	end
	part.Parent = parent
	return setmetatable({ Part = part, List = list, Shown = false, IsRainbow = false, Radius = 0, Step = 0, Color = nil }, Rays)
end

function Rays:_show(shown)
	if self.Shown ~= shown then
		self.Shown = shown
		for _, ray in self.List do
			ray.Beam.Enabled = shown
		end
	end
end

function Rays:_paint(color)
	if self.IsRainbow then
		local now = os.clock() * HUE_SPEED
		for i, ray in self.List do
			local hue = math.floor((now + i / COUNT) % 1 * HUES) + 1
			if ray.Hue ~= hue then
				ray.Hue = hue
				ray.Beam.Color = rainbow[hue]
			end
		end
	elseif self.Color ~= color then
		self.Color = color
		local colors = tint(color)
		for _, ray in self.List do
			ray.Beam.Color = colors
		end
	end
end

function Rays:Place(center: Vector3, eye: Vector3, radius: number, color: Color3, strength: number)
	local away = center - eye
	local step = math.round(math.clamp(strength, 0, 1) * 50) -- 50 levels are smooth enough
	if step == 0 or radius <= 0 or away.Magnitude < 0.01 then
		self:_show(false)
		return
	end
	self.Part.CFrame = CFrame.lookAt(center + away.Unit * BEHIND, eye) * CFrame.Angles(0, 0, os.clock() * TURN % (math.pi * 2))
	if math.abs(self.Radius - radius) > 0.02 then
		self.Radius = radius
		for _, ray in self.List do
			local length = radius * ray.Length
			ray.Tip.Position = ray.Direction * length
			ray.Beam.Width1 = length * SPREAD
		end
	end
	if self.Step ~= step then
		self.Step = step
		local transparency = fade(step / 50)
		for _, ray in self.List do
			ray.Beam.Transparency = transparency
		end
	end
	self:_paint(color)
	self:_show(true)
end

function Rays:Rainbow(on: boolean)
	if self.IsRainbow == on then
		return
	end
	self.IsRainbow = on
	-- Forget what was painted, so the next Place paints every ray again
	self.Color = nil
	for _, ray in self.List do
		ray.Hue = 0
	end
end

function Rays:Destroy()
	self.Part:Destroy()
end

return Rays
