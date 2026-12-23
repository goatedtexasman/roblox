-- One-shot effects at a point: particles with a light, a shockwave, a flash ball and a scorch mark.
local Debris = game:GetService("Debris")
local TweenService = game:GetService("TweenService")
local Layout = require(script.Parent.Parent.UI.Layout)

local Burst = {}
Burst.Smoke = "rbxasset://textures/particles/smoke_main.dds"
Burst.Sparkle = "rbxasset://textures/particles/sparkles_main.dds"
Burst.Fire = "rbxasset://textures/particles/fire_main.dds"

local FLAT = CFrame.Angles(0, 0, math.rad(90)) -- lays a cylinder on its side

-- A part only this client has. It never blocks rays or touches.
function Burst.Part(props)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	for key, value in props do
		p[key] = value
	end
	p.Parent = workspace
	return p
end

function Burst.Emitter(props)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Enabled = false
	for key, value in props do
		emitter[key] = value
	end
	return emitter
end

-- How much detail a point deserves: 1 close up, less far away, 0 when it is not worth drawing
function Burst.Detail(position)
	local camera = workspace.CurrentCamera
	local distance = if camera then (camera.CFrame.Position - position).Magnitude else 0
	local detail = if distance < 160 then 1 elseif distance < 350 then 0.5 elseif distance < 800 then 0.25 else 0
	return if Layout.Touch then detail * 0.6 else detail
end

-- list = { { emitter, count }, ... }
function Burst.Emit(position, list, light)
	local holder = Instance.new("Attachment")
	holder.Parent = workspace.Terrain
	holder.WorldPosition = position
	local longest = 0.5
	for _, entry in list do
		entry[1].Parent = holder
		longest = math.max(longest, entry[1].Lifetime.Max)
	end
	if light then
		local lamp = Instance.new("PointLight")
		lamp.Color, lamp.Brightness, lamp.Range = light, 8, 45
		lamp.Parent = holder
		TweenService:Create(lamp, TweenInfo.new(0.4), { Brightness = 0 }):Play()
	end
	-- A new emitter ignores Emit until it has been in the world for a moment
	task.delay(0.03, function()
		for _, entry in list do
			entry[1]:Emit(math.max(1, math.ceil(entry[2])))
		end
	end)
	Debris:AddItem(holder, longest + 0.5)
end

function Burst.Dust(scale, color)
	return Burst.Emitter({
		Texture = Burst.Smoke, Color = ColorSequence.new(color), LightInfluence = 1,
		Size = NumberSequence.new(3 * scale, 11 * scale),
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(0.4, 0.6), NumberSequenceKeypoint.new(1, 1) }),
		Lifetime = NumberRange.new(0.8, 1.7), Speed = NumberRange.new(12 * scale, 48 * scale), Drag = 3,
		SpreadAngle = Vector2.new(85, 85), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-50, 50),
		Acceleration = Vector3.new(0, 3, 0),
	})
end

function Burst.Sparks(scale, color)
	return Burst.Emitter({
		Texture = Burst.Sparkle, Color = ColorSequence.new(Color3.new(1, 1, 1), color), LightEmission = 1, LightInfluence = 0,
		Size = NumberSequence.new(1.4 * scale, 0),
		Lifetime = NumberRange.new(0.5, 1.1), Speed = NumberRange.new(35 * scale, 85 * scale), Drag = 1,
		SpreadAngle = Vector2.new(70, 70), RotSpeed = NumberRange.new(-300, 300),
		Acceleration = Vector3.new(0, -90, 0),
	})
end

function Burst.Shockwave(position, radius, color, seconds)
	local ring = Burst.Part({
		Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon, Color = color,
		Size = Vector3.new(0.6, 4, 4), CFrame = CFrame.new(position + Vector3.new(0, 0.5, 0)) * FLAT, Transparency = 0.2,
	})
	TweenService:Create(ring, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(0.1, radius * 2, radius * 2), Transparency = 1 }):Play()
	Debris:AddItem(ring, seconds + 0.1)
end

-- A thin ring running outwards, for when a Shockwave would paint the whole floor
function Burst.Ring(position, radius, color, seconds)
	local holder = Burst.Part({ Name = "Ring", Size = Vector3.one, Transparency = 1, CFrame = CFrame.new(position + Vector3.new(0, 0.4, 0)) })
	local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local bend = 0.5523 -- makes four curves a circle
	local first = radius * 0.3 -- any smaller and it is a blob
	local points = {}
	for i = 1, 4 do
		local turn = CFrame.Angles(0, i * math.pi / 2, 0)
		local point = Instance.new("Attachment")
		point.CFrame = turn * CFrame.new(0, 0, -first) -- its X axis runs along the ring
		point.Parent = holder
		TweenService:Create(point, info, { CFrame = turn * CFrame.new(0, 0, -radius) }):Play()
		points[i] = point
	end
	for i = 1, 4 do
		local beam = Instance.new("Beam")
		-- Seen from above, X points clockwise and the points run the other way round
		beam.Attachment0, beam.Attachment1 = points[i % 4 + 1], points[i]
		beam.FaceCamera, beam.Segments = true, 12
		beam.Color, beam.Transparency = ColorSequence.new(color), NumberSequence.new(0.1)
		beam.LightEmission, beam.LightInfluence = 0.4, 0
		beam.CurveSize0, beam.CurveSize1, beam.Width0, beam.Width1 = first * bend, first * bend, 1.2, 1.2
		beam.Parent = holder
		TweenService:Create(beam, info, { CurveSize0 = radius * bend, CurveSize1 = radius * bend, Width0 = 0, Width1 = 0 }):Play()
	end
	Debris:AddItem(holder, seconds + 0.1)
end

function Burst.FlashBall(position, radius, color)
	local ball = Burst.Part({ Shape = Enum.PartType.Ball, Material = Enum.Material.Neon, Color = color, Size = Vector3.one * radius * 0.6, Position = position, Transparency = 0.1 })
	TweenService:Create(ball, TweenInfo.new(0.16), { Size = Vector3.one * radius * 2, Transparency = 1 }):Play()
	Debris:AddItem(ball, 0.25)
end

function Burst.Scorch(position, radius)
	local mark = Burst.Part({
		Shape = Enum.PartType.Cylinder, Color = Color3.fromRGB(40, 38, 42), Size = Vector3.new(0.1, radius * 2, radius * 2),
		CFrame = CFrame.new(position + Vector3.new(0, 0.12, 0)) * FLAT, Transparency = 0.45,
	})
	TweenService:Create(mark, TweenInfo.new(2, Enum.EasingStyle.Linear, Enum.EasingDirection.In, 0, false, 4), { Transparency = 1 }):Play()
	Debris:AddItem(mark, 6.1)
end

return Burst
