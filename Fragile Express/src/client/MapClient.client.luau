--[[
	MapClient
	Local-only map state for this player:
	  - Zone gates (tag "ZoneGate", attribute Zone) open when the crew's
	    ZoneUnlocked reaches that zone. Characters are client-owned, so a gate
	    that stops colliding here lets this player walk through.
	  - The Beacon on the crew's active Drop Zone lights up (ActiveForOrders
	    holds the order id, the player attribute OrderId is ours).
	  - The Cannon's label says how to get it until the company owns one.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local player = Players.LocalPlayer

local function zoneUnlocked(): number
	local z = player:GetAttribute("ZoneUnlocked")
	return if type(z) == "number" then z else 1
end

local function refreshGates()
	local unlocked = zoneUnlocked()
	for _, gate in CollectionService:GetTagged(Config.Tags.ZoneGate) do
		if gate:IsA("BasePart") then
			local open = unlocked >= (gate:GetAttribute("Zone") or 99)
			gate.CanCollide = not open
			gate.LocalTransparencyModifier = if open then 1 else 0
			local label = gate:FindFirstChild("Label")
			if label and label:IsA("BillboardGui") then
				label.Enabled = not open
			end
		end
	end
end

local function refreshCannon()
	local owns = player:GetAttribute("OwnsLauncher_Cannon") == true
	for _, m in CollectionService:GetTagged(Config.Tags.Launcher) do
		if m:GetAttribute("Tier") == "Cannon" and m.PrimaryPart then
			local gui = m.PrimaryPart:FindFirstChild("Label")
			local label = gui and gui:FindFirstChildOfClass("TextLabel")
			if label then
				local cost = Config.LauncherTiers.Cannon.Cost
				label.Text = if owns
					then "CANNON"
					elseif zoneUnlocked() >= Config.LauncherTiers.Cannon.RequiresZone then `CANNON  ·  buy in Upgrades ${cost}`
					else `CANNON  ·  unlock {Config.Zones[Config.LauncherTiers.Cannon.RequiresZone].Name} first`
			end
		end
	end
end

player.AttributeChanged:Connect(function(attr)
	if attr == "ZoneUnlocked" then
		refreshGates()
		refreshCannon()
	elseif attr == "OwnsLauncher_Cannon" then
		refreshCannon()
	end
end)
CollectionService:GetInstanceAddedSignal(Config.Tags.ZoneGate):Connect(refreshGates)
CollectionService:GetInstanceAddedSignal(Config.Tags.Launcher):Connect(function()
	task.defer(refreshCannon)
end)
refreshGates()
refreshCannon()

-- Beacons: pulse the active pad's beam.
local t = 0
RunService.RenderStepped:Connect(function(dt)
	t += dt
	local orderId = player:GetAttribute("OrderId")
	for _, zone in CollectionService:GetTagged(Config.Tags.DropZone) do
		local beacon = zone:FindFirstChild("Beacon")
		if beacon and beacon:IsA("BasePart") then
			local ids = zone:GetAttribute("ActiveForOrders")
			local on = type(orderId) == "string" and orderId ~= "" and type(ids) == "string" and string.find(ids, orderId, 1, true) ~= nil
			beacon.Transparency = if on then 0.45 + 0.2 * math.sin(t * 4) else 1
		end
	end
end)
