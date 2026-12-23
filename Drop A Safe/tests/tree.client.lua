--[[
	The upgrade tree and the abilities: what is for sale when, sprinting, Express Lift, Zip Home,
	and that a rebirth keeps abilities. While a "fresh" playtest runs:
	  node tools/studio.js run Client tests/tree.client.lua
	Run it before giving cash: it checks that being poor and buying out of order both fail. It asks
	you to run tests/cash.server.lua if there is no cash yet. It ends with a rebirth.
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local Shared = game.ReplicatedStorage.Shared
local remotes = game.ReplicatedStorage.Remotes
local Tree = require(Shared.Util.Tree)
local Stats = require(Shared.Util.Stats)
local Upgrades = require(Shared.Config.Upgrades)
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
local function has(stat, level)
	return waitFor(2, function() return player:GetAttribute(stat) == level end) ~= nil
end
local function state(id)
	return Tree.State(Tree.ById[id], Tree.Reader(player))
end

if player:GetAttribute("Cash") < 1e8 then
	remotes.BuyUpgrade:FireServer("Shoes")
	task.wait(0.5)
	check("no cash, no upgrade", player:GetAttribute("Shoes") == 0)
	return table.concat(results, "\n") .. "\nNow run tests/cash.server.lua, then this again"
end

-- Order
check("the tree starts closed", state("Floor2") == "Open" and state("Floor3") == "Mystery" and state("Floor4") == "Hidden" and state("Express") == "Hidden")
for _, id in { "Express", "Twin", "Zip", "SecondWind", "Stamina" } do remotes.BuyUpgrade:FireServer(id) end
task.wait(0.5)
check("nothing out of order", player:GetAttribute("Express") == 0 and player:GetAttribute("Twin") == 0 and player:GetAttribute("Zip") == 0 and player:GetAttribute("SecondWind") == 0 and player:GetAttribute("Stamina") == 0)

local function buy(stat, times)
	for _ = 1, times or 1 do remotes.BuyUpgrade:FireServer(stat) end
end
local speed = player.Character.Humanoid.WalkSpeed
buy("Shoes", 2)
check("shoes make you faster", has("Shoes", 2) and waitFor(1, function() return player.Character.Humanoid.WalkSpeed > speed + 1 end), player.Character.Humanoid.WalkSpeed)
check("half a branch opens the next", state("Speed1") == "Owned" and state("Stamina1") == "Open" and state("Stamina2") == "Mystery")

-- Sprinting
local humanoid = player.Character.Humanoid
local walk = humanoid.WalkSpeed
remotes.Sprint:FireServer(true)
check("sprint is faster", waitFor(1, function() return humanoid.WalkSpeed > walk * 1.4 end), humanoid.WalkSpeed)
local started = os.clock()
local full = Stats.StaminaSeconds(player)
waitFor(full + 3, function() return not player:GetAttribute("Sprinting") end)
check("sprint runs out", math.abs(os.clock() - started - full) < 0.6, os.clock() - started)
remotes.Sprint:FireServer(true)
task.wait(0.4)
check("no sprint on an empty meter", not player:GetAttribute("Sprinting"))
buy("Stamina", 4)
check("more stamina", has("Stamina", 4) and Stats.StaminaSeconds(player) == full + 4 * Upgrades.Stamina.Each)

-- Abilities
buy("Lift", 4) buy("Express") buy("Slots", 2) buy("Zip") buy("Luck", 4) buy("Twin") buy("SecondWind")
check("abilities buy", has("Express", 1) and has("Zip", 1) and has("Twin", 1) and has("SecondWind", 1))
check("luck counts", math.abs(Stats.SafeLuck(player, 10, { NoPass = true }) - 14) < 0.01)

local function go(position)
	player.Character:PivotTo(CFrame.new(position))
	task.wait(0.7)
end
local lift = map.Tower.Lift0
go(lift.Position + Vector3.new(0, 4, 0))
check("the ground lift names the best floor", lift.LiftPrompt.ObjectText == "Floor 5", lift.LiftPrompt.ObjectText)
lift.LiftPrompt:InputHoldBegin()
task.wait(lift.LiftPrompt.HoldDuration + 0.2)
lift.LiftPrompt:InputHoldEnd()
check("express goes to floor 5", waitFor(2, function() return player.Character:GetPivot().Y > 318 end), player.Character:GetPivot().Y)

local home = map.Plots[player:GetAttribute("Plot")].Spawn.Position
remotes.UseAbility:FireServer("Zip")
check("zip home", waitFor(2, function() return (player.Character:GetPivot().Position - home).Magnitude < 12 end))
go(lift.Position + Vector3.new(0, 4, 0))
remotes.UseAbility:FireServer("Zip")
task.wait(0.7)
check("zip has to cool down", (player.Character:GetPivot().Position - home).Magnitude > 20)

buy("Payday", 10)
check("payday to the end", has("Payday", 10) and math.abs(Stats.IncomeMultiplier(player) - 2 * require(game.ReplicatedStorage.Shared.Util.Plus).IncomeMultiplier(player)) < 0.01, Stats.IncomeMultiplier(player))
remotes.Rebirth:FireServer()
check("rebirth keeps abilities, resets the rest", waitFor(3, function()
	return player:GetAttribute("Rebirths") == 1 and player:GetAttribute("Payday") == 0 and player:GetAttribute("Shoes") == 0 and player:GetAttribute("Lift") == 1
end) and player:GetAttribute("Zip") == 1 and player:GetAttribute("Express") == 1)
return table.concat(results, "\n")
