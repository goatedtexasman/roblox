-- Lighter lighting on touch screens: cheaper shadows, and none on small decoration.
-- Only changes what this player sees, and goes back if they switch to a mouse or gamepad.
local Lighting = game:GetService("Lighting")
local CollectionService = game:GetService("CollectionService")
local Config = require(game:GetService("ReplicatedStorage").Shared.Config.Lighting)
local Layout = require(script.Parent.Parent.UI.Layout)

local LightingController = {}
local phone = false

local function setShadow(part)
	part.CastShadow = not phone
end

local function update()
	if phone == Layout.Touch then
		return
	end
	phone = Layout.Touch
	for key, value in Config.Phone.Base do
		Lighting[key] = if phone then value else Config.Base[key]
	end
	for _, class in Config.Phone.Off do
		local effect = Lighting:FindFirstChildOfClass(class)
		if effect then
			effect.Enabled = not phone
		end
	end
	for _, part in CollectionService:GetTagged("SmallShadow") do
		setShadow(part)
	end
end

function LightingController.Start()
	-- The map can arrive after this starts
	CollectionService:GetInstanceAddedSignal("SmallShadow"):Connect(setShadow)
	Layout.Bind(update)
end

return LightingController
