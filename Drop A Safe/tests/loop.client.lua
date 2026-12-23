--[[
	Plays the whole core loop as the local player, through the same prompts and remotes a person uses.
	While a playtest runs:  node tools/studio.js run Client tests/loop.client.lua
	Prints one PASS / FAIL line per step.
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local remotes = game.ReplicatedStorage.Remotes
local results = {}

local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail then "  [" .. tostring(detail) .. "]" else ""))
	return ok
end
local function waitFor(seconds, condition)
	local stop = os.clock() + seconds
	repeat
		local value = condition()
		if value then
			return value
		end
		task.wait(0.05)
	until os.clock() > stop
	return nil
end
local function go(position, facing)
	player.Character:PivotTo(CFrame.lookAt(position, position + (facing or Vector3.new(0, 0, -1))))
	task.wait(0.35)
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
local function attr(name)
	return player:GetAttribute(name)
end
waitFor(40, function() return attr("Plot") end)
local plot = map.Plots[attr("Plot")]
local function plotLoot(p)
	for _, child in p:GetChildren() do
		if child:IsA("Model") and child:GetAttribute("OwnerId") and child.PrimaryPart then
			return child
		end
	end
	return nil
end

-- Safe
go(map.Yard.Rusty.Position + Vector3.new(0, 4, 7))
use(map.Yard.Rusty.SafePrompt)
check("grab a free safe", waitFor(2, function() return attr("Carrying") == "Safe" end))
check("hauling is slower", player.Character.Humanoid.WalkSpeed < 15, player.Character.Humanoid.WalkSpeed)

-- Lift
go(map.Tower.Lift0.Position + Vector3.new(0, 4, 0))
use(map.Tower.Lift0.LiftPrompt)
check("lift to floor 1", waitFor(2, function() return player.Character:GetPivot().Y > 44 end), player.Character:GetPivot().Y)
go(map.Tower.Lift1.Position + Vector3.new(0, 4, 0))
use(map.Tower.Lift1.LiftPrompt)
task.wait(0.3)
check("floor 2 is locked", player.Character:GetPivot().Y < 60, player.Character:GetPivot().Y)

-- Drop
go(Vector3.new(24, 48.5, 0), Vector3.new(1, 0, 0))
local smashed
local connection = remotes.Smashed.OnClientEvent:Connect(function(info) smashed = info end)
remotes.DropSafe:FireServer()
waitFor(5, function() return smashed end)
connection:Disconnect()
if check("safe smashes", smashed ~= nil) then
	check("fall height counts", smashed.Fall > 35 and smashed.Fall < 60, string.format("fall %.1f luck %.2f wrecked %d", smashed.Fall, smashed.Luck, #smashed.Wrecked))
end

-- Loot
local loot = waitFor(2, function()
	for _, model in workspace.GroundLoot:GetChildren() do
		if model:GetAttribute("OwnerId") == player.UserId then
			return model
		end
	end
	return nil
end)
if check("loot lands", loot ~= nil, loot and loot.Name) then
	check("it is a mystery at first", (loot:GetAttribute("RevealAt") or 0) > workspace:GetServerTimeNow())
	waitFor(12, function() return loot.PrimaryPart.GrabPrompt.Enabled end)
	go(loot.PrimaryPart.Position + Vector3.new(0, 1, 4))
	use(loot.PrimaryPart.GrabPrompt)
	check("grab the loot", waitFor(2, function() return attr("Carrying") == "Loot" end))
	go(plot.PrimaryPart.Position + Vector3.new(0, 4, 0))
	check("base pays income", waitFor(2, function() return attr("Carrying") == nil and attr("Income") > 0 end), attr("Income"))
	local before = attr("Cash")
	task.wait(2.2)
	check("cash goes up", attr("Cash") > before, attr("Cash"))
end

-- Steal from Grandpa
local grandpa = map.Plots["Plot" .. #map.Plots:GetChildren()]
local target = plotLoot(grandpa)
if check("Grandpa has loot", target ~= nil, target and target.Name) then
	local income = attr("Income")
	go(target.PrimaryPart.Position + Vector3.new(0, 1, 5))
	use(target.PrimaryPart.StealPrompt)
	check("steal it", waitFor(2, function() return attr("Carrying") == "Loot" end))
	go(plot.PrimaryPart.Position + Vector3.new(0, 4, 0))
	check("stolen loot pays", waitFor(2, function() return attr("Income") > income end), attr("Income"))
end

-- Sell
local mine = plotLoot(plot)
if mine then
	local before, income = attr("Cash"), attr("Income")
	go(mine.PrimaryPart.Position + Vector3.new(0, 1, -5))
	check("own loot offers Sell, not Steal", mine.PrimaryPart.SellPrompt.Enabled and not mine.PrimaryPart.StealPrompt.Enabled)
	use(mine.PrimaryPart.SellPrompt)
	check("sell it", waitFor(2, function() return attr("Income") < income and attr("Cash") > before end), attr("Cash"))
end

-- Lock
go(plot.LockPad.Position + Vector3.new(0, 3, 0))
check("lock the base", waitFor(3, function() return (plot:GetAttribute("LockedUntil") or 0) > workspace:GetServerTimeNow() end))

return table.concat(results, "\n")
