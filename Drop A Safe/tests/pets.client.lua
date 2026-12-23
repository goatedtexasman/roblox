--[[
	Pets, bought for pretend: they come out, follow, boost, and go home. Purchases are only pretend in
	"fresh" (Util/TestMode), so this skips itself in "play". While a "fresh" playtest runs:
	  node tools/studio.js run Client tests/pets.client.lua
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local remotes = game.ReplicatedStorage.Remotes
local Shared = game.ReplicatedStorage.Shared
local Config = require(Shared.Config.Pets)
local Game = require(Shared.Config.Game)
local Upgrades = require(Shared.Config.Upgrades)
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
	return ok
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
local function go(position)
	player.Character:PivotTo(CFrame.new(position))
	task.wait(0.7)
end
local function pet() return player:GetAttribute("Pet") end
local function speed() return player.Character.Humanoid.WalkSpeed end
local function model(id)
	return workspace:FindFirstChild(Config[id].Name) or workspace:FindFirstChild(id)
end
local function buy(id)
	remotes.BuyPet:FireServer(id)
	return waitFor(3, function() return pet() == id end)
end
for _, id in Config.Order do
	if Config[id].Id ~= 0 then return "SKIPPED: buying " .. id .. " would be real" end
end
waitFor(40, function() return player:GetAttribute("Plot") end)
local plot = map.Plots[player:GetAttribute("Plot")]

check("no pet at the start", pet() == nil)
remotes.ChoosePet:FireServer("Pig") -- not owned, must be refused
remotes.ChoosePet:FireServer({})
remotes.ChoosePet:FireServer("Order")
task.wait(0.5)
check("can't call a pet you don't own", pet() == nil, pet())

-- Pig: a fixed amount each second
local income = player:GetAttribute("Income") or 0
check("buy the pig, it comes out", buy("Pig"), pet())
check("pig pays", waitFor(2, function() return player:GetAttribute("Income") == income + Config.Pig.Boost.Income end), player:GetAttribute("Income"))
check("pig is drawn", waitFor(2, function() return model("Pig") end))
go(plot.PrimaryPart.Position + Vector3.new(0, 4, 0))
task.wait(1)
local root = player.Character.HumanoidRootPart
local away = (model("Pig"):GetPivot().Position - root.Position).Magnitude
check("pig keeps up", away < 9, away)

-- Hamster: faster with a safe
local plain = Game.WalkSpeed * Game.SafeSpeedMin
check("only one pet at a time", buy("Hamster") and waitFor(2, function() return player:GetAttribute("Income") == income end), player:GetAttribute("Income"))
go(map.Yard.Rusty.Position + Vector3.new(0, 4, 7))
map.Yard.Rusty.SafePrompt:InputHoldBegin()
task.wait(map.Yard.Rusty.SafePrompt.HoldDuration + 0.25)
map.Yard.Rusty.SafePrompt:InputHoldEnd()
waitFor(2, function() return player:GetAttribute("Carrying") == "Safe" end)
local share = math.min(1, (player:GetAttribute("Strength") + Config.Hamster.Boost.Strength) / Upgrades.Strength.Max)
local wanted = Game.WalkSpeed * (Game.SafeSpeedMin + (Game.SafeSpeedMax - Game.SafeSpeedMin) * share)
check("hamster hauls faster", waitFor(2, function() return math.abs(speed() - wanted) < 0.1 end), string.format("%.1f, plain %.1f", speed(), plain))
remotes.ChoosePet:FireServer("")
check("sent home", waitFor(2, function() return pet() == nil and not model("Hamster") end))
check("speed back to normal", waitFor(2, function() return math.abs(speed() - plain) < 0.1 end), speed())

-- Bulldog: thieves need longer, and the lock holds longer
check("buy the bulldog", buy("Bulldog"))
go(plot.LockPad.Position + Vector3.new(0, 4, 0))
local lockedFor = waitFor(3, function()
	local left = (plot:GetAttribute("LockedUntil") or 0) - workspace:GetServerTimeNow()
	return left > 0 and left
end)
check("lock holds longer", lockedFor and lockedFor > Game.LockSeconds + Config.Bulldog.Boost.LockSeconds - 4, lockedFor)

check("buy the raccoon", buy("Raccoon"))
return table.concat(results, "\n")
