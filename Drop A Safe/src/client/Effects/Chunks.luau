-- Physical bits of wreckage. There is a hard cap on how many exist at once.
local Debris = game:GetService("Debris")
local TweenService = game:GetService("TweenService")
local Layout = require(script.Parent.Parent.UI.Layout)
local Burst = require(script.Parent.Burst)

local Chunks = {}
local rng = Random.new()
local live = 0

local function spread(low, high)
	return rng:NextNumber(low, high)
end

function Chunks.Throw(position, count, color, material, power)
	local room = (if Layout.Touch then 45 else 110) - live
	for _ = 1, math.min(math.ceil(count), room) do
		local size = spread(0.6, 2.4)
		local life = spread(1.8, 3)
		local chunk = Burst.Part({
			Anchored = false, CanCollide = true,
			CollisionGroup = "Safes", -- passes through players and other chunks, lands on the map
			Size = Vector3.new(size, size * spread(0.25, 1), size * spread(0.6, 1)),
			Color = color:Lerp(Color3.new(0, 0, 0), spread(0, 0.3)), Material = material,
			CFrame = CFrame.new(position + Vector3.new(spread(-2, 2), spread(1, 4), spread(-2, 2))) * CFrame.Angles(spread(0, 6), spread(0, 6), 0),
		})
		chunk.AssemblyLinearVelocity = Vector3.new(spread(-1, 1), spread(0.6, 1.7), spread(-1, 1)) * power
		chunk.AssemblyAngularVelocity = Vector3.new(spread(-20, 20), spread(-20, 20), spread(-20, 20))
		TweenService:Create(chunk, TweenInfo.new(0.4, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, life), { Size = Vector3.one * 0.05 }):Play()
		Debris:AddItem(chunk, life + 0.4)
		live += 1
		chunk.Destroying:Once(function()
			live -= 1
		end)
	end
end

return Chunks
