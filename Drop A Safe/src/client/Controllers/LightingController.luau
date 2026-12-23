-- Lighter lighting on touch screens: no sun rays, and no shadows on small decoration.
-- Roblox lets only Studio change LightingStyle, so that one is the same for everybody.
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
