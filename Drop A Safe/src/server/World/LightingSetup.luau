-- Bright cartoon daylight. Safe to call again: it reuses its own effects.
local Lighting = game:GetService("Lighting")

local LightingSetup = {}
local C = Color3.fromRGB

local SETTINGS = {
	ClockTime = 14,
	Brightness = 2.6,
	Ambient = C(120, 120, 140),
	OutdoorAmbient = C(150, 155, 175),
	ColorShift_Top = C(255, 240, 210),
	EnvironmentDiffuseScale = 0.5,
	EnvironmentSpecularScale = 0.35,
	ExposureCompensation = 0,
	GlobalShadows = true,
	ShadowSoftness = 0.15,
}

local EFFECTS = {
	Atmosphere = { Density = 0.22, Offset = 0.1, Color = C(200, 228, 255), Decay = C(110, 170, 240), Glare = 0, Haze = 0.6 },
	BloomEffect = { Intensity = 0.35, Size = 20, Threshold = 1.6 },
	ColorCorrectionEffect = { Brightness = 0.01, Contrast = 0.08, Saturation = 0.18, TintColor = C(255, 253, 248) },
	SunRaysEffect = { Intensity = 0.04, Spread = 0.6 },
}

function LightingSetup.Apply()
	for key, value in SETTINGS do
		Lighting[key] = value
	end
	for class, props in EFFECTS do
		local effect = Lighting:FindFirstChildOfClass(class)
		if not effect then
			effect = Instance.new(class)
			effect.Parent = Lighting
		end
		for key, value in props do
			effect[key] = value
		end
	end
end

return LightingSetup
