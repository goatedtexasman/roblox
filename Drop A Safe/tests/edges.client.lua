--[[
	Upgrades, the top floor, getting knocked while stealing, and rebirth.
	While a playtest runs, give yourself cash first (server), then run this (client):
	  node tools/studio.js run Server tests/cash.server.lua
	  node tools/studio.js run Client tests/edges.client.lua
	It ends with a rebirth, which wipes the test player.
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local remotes = game.ReplicatedStorage.Remotes
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
end
local function waitFor(seconds, condition)
	local stop = os.clock() + seconds
	repeat
		local value = condition()
		if value then return value end
		task.wait(0.05)
	until os.clock() > stop
	return nil
end
local function go(position, facing)
	player.Character:PivotTo(CFrame.lookAt(position, position + (facing or Vector3.new(0, 0, -1))))
	task.wait(0.7) -- the server ignores a prompt until it has seen the teleport
end
local function use(prompt)
	-- Until it goes off, like a person would. A fixed time let go too early when Studio hitched.
	local done = false
	local connection = prompt.Triggered:Connect(function() done = true end)
	prompt:InputHoldBegin()
	local stop = os.clock() + prompt.HoldDuration + 1.5
	repeat task.wait() until done or os.clock() > stop
	connection:Disconnect()
	prompt:InputHoldEnd()
end

for _ = 1, 6 do remotes.BuyUpgrade:FireServer("Lift") end
for _ = 1, 15 do remotes.BuyUpgrade:FireServer("Strength") end
remotes.BuyUpgrade:FireServer("Slots")
remotes.BuyUpgrade:FireServer("Cash") -- not an upgrade, must be ignored
check("upgrades buy", waitFor(2, function() return player:GetAttribute("Lift") == 7 and player:GetAttribute("Strength") == 15 and player:GetAttribute("Slots") == 5 end))

go(map.Yard.Void.Position + Vector3.new(0, 4, 7))
use(map.Yard.Void.SafePrompt)
check("buy a Void Safe", waitFor(2, function() return player:GetAttribute("CarryId") == "Void" end))
for i = 0, 6 do
	go(map.Tower["Lift" .. i].Position + Vector3.new(0, 4, 0))
	use(map.Tower["Lift" .. i].LiftPrompt)
	task.wait(0.15)
end
check("ride to the top", player.Character:GetPivot().Y > 595, player.Character:GetPivot().Y)

-- A drop from the middle of the floor must bounce, not smash
local smashed
local connection = remotes.Smashed.OnClientEvent:Connect(function(info) smashed = info end)
-- Starts well inside, because a safe slides about 16 studs before it stops
go(Vector3.new(-18, 603.5, 14), Vector3.new(1, 0, 0))
remotes.DropSafe:FireServer()
local resting = waitFor(5, function()
	for _, safe in workspace.ActiveSafes:GetChildren() do
		local prompt = safe:FindFirstChild("PickupPrompt", true)
		if prompt then return prompt end
	end
	return nil
end)
check("a drop on the floor bounces", resting and not smashed, resting and resting.Parent.Position)
if resting then
	go(resting.Parent.Position + Vector3.new(0, 1, 5))
	use(resting)
	check("pick it back up", waitFor(2, function() return player:GetAttribute("CarryId") == "Void" end))
end

go(Vector3.new(24, 603.5, 0), Vector3.new(1, 0, 0))
remotes.DropSafe:FireServer()
waitFor(8, function() return smashed end)
connection:Disconnect()
check("600 stud drop smashes", smashed and smashed.Fall > 580, smashed and string.format("fall %.0f luck %.0f %s at %s", smashed.Fall, smashed.Luck, smashed.LootId, tostring(smashed.Position)))

-- Dying with stolen loot sends it back
local grandpa = map.Plots["Plot" .. #map.Plots:GetChildren()]
local function count()
	local n = 0
	for _, child in grandpa:GetChildren() do
		if child:GetAttribute("OwnerId") then n += 1 end
	end
	return n
end
go(grandpa.PrimaryPart.Position + Vector3.new(0, 4, 0))
local before = count()
local target
for _, child in grandpa:GetChildren() do
	if child:GetAttribute("OwnerId") then target = child break end
end
local name, spot = target.Name, target:GetPivot().Position
go(target.PrimaryPart.Position + Vector3.new(0, 1, 5))
use(target.PrimaryPart.StealPrompt)
waitFor(2, function() return player:GetAttribute("Carrying") == "Loot" end)
-- Grandpa restocks an empty pedestal every minute, which can land in the middle of this. So
-- follow the stolen item itself: gone from its pedestal, then back on the same one.
local during = count()
local taken = target.Parent == nil
player.Character.Humanoid.Health = 0
local function back()
	for _, child in grandpa:GetChildren() do
		if child:GetAttribute("OwnerId") and child.Name == name and (child:GetPivot().Position - spot).Magnitude < 1 then return true end
	end
	return false
end
check("dying returns stolen loot", waitFor(3, function() return player:GetAttribute("Carrying") == nil and back() end) and taken, before .. " > " .. during .. " > " .. count())

local plot = map.Plots[player:GetAttribute("Plot")]
check("respawn at own base", waitFor(10, function()
	local c = player.Character
	return c and c:FindFirstChild("Humanoid") and c.Humanoid.Health > 0 and (c:GetPivot().Position - plot.Spawn.Position).Magnitude < 15
end))
remotes.Rebirth:FireServer()
check("rebirth resets and counts", waitFor(3, function() return player:GetAttribute("Rebirths") == 1 and player:GetAttribute("Lift") == 1 and player:GetAttribute("Income") == 0 end))
return table.concat(results, "\n")
