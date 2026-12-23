--[[
	The whole look of the light, in one place. LightingSetup puts it on the map and
	LightingController turns the Phone list off on touch screens.
	Goal: soft, bright cartoon daylight. Shadows are blue and never black, and only the sky,
	neon and sparks are bright enough to bloom.
]]
local C = Color3.fromRGB

return {
	Base = {
		LightingStyle = Enum.LightingStyle.Realistic, -- crisp where things touch, softer further away
		PrioritizeLightingQuality = true,
		GlobalShadows = true,
		ShadowSoftness = 0.35,
		ClockTime = 14.4,
		GeographicLatitude = 20,
		Brightness = 2.7,
		-- Bounce light: blue from the sky in the shade, warm from the sand on sunny sides
		Ambient = C(134, 130, 148),
		OutdoorAmbient = C(162, 166, 190),
		ColorShift_Top = C(255, 236, 200),
		ColorShift_Bottom = C(60, 48, 34),
		EnvironmentDiffuseScale = 0.6,
		EnvironmentSpecularScale = 0.55,
		ExposureCompensation = 0,
	},
	-- New in Roblox (December 2026), so it is skipped where a client does not have it yet
	AmbientOcclusion = 0.7,

	Effects = {
		Atmosphere = { Density = 0.24, Offset = 0.1, Color = C(204, 228, 255), Decay = C(120, 170, 235), Glare = 0, Haze = 0.8 },
		BloomEffect = { Intensity = 0.25, Size = 18, Threshold = 1.8 },
		ColorCorrectionEffect = { Brightness = 0.01, Contrast = 0.06, Saturation = 0.17, TintColor = C(255, 252, 245) },
		SunRaysEffect = { Intensity = 0.03, Spread = 0.6 },
		ColorGradingEffect = { TonemapperPreset = Enum.TonemapperPreset.Default },
	},

	-- Coloured light bouncing around each tower floor. No shadows, so it is cheap.
	Bounce = { Brightness = 0.4, Range = 48, Ground = C(255, 226, 180) },

	-- Part name = how much sky it mirrors. Everything else stays matte.
	Shine = { GoldenSafe = 0.03, SafeEdge = 0.03, SafeRim = 0.03, Door = 0.04, Dial = 0.05, Hub = 0.05, Finial = 0.04, DiscoBall = 0.25, CabinWindow = 0.12 },

	-- Too far away, or too big, for a shadow to help
	NoShadow = { Cloud = true, Mountain = true, Hill = true, Meadow = true, Boundary = true },

	-- Touch screens also lose the shadows of small decoration
	Phone = {
		Off = { "SunRaysEffect" },
	},
}
