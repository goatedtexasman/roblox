--[[
	Rebirth safes and rebirth upgrades: locked safes, points, what each upgrade does and that it
	survives a rebirth. In a "fresh" playtest, with tests/rebirth.server.lua running:
	  node tools/studio.js run Client tests/rebirth.client.lua
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local remotes = game.ReplicatedStorage.Remotes
local Shared = game.ReplicatedStorage.Shared
local Stats = require(Shared.Util.Stats)
local Perks = require(Shared.Util.Perks)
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
local function attr(name)
	return player:GetAttribute(name)
end
local function go(position, facing)
	player.Character:PivotTo(CFrame.lookAt(position, position + (facing or Vector3.new(0, 0, -1))))
	task.wait(0.4)
end
local function rich()
	return waitFor(8, function() return attr("Cash") >= 1e11 end)
end
local function rebirth()
	rich()
	local before, start = attr("Rebirths"), nil
	remotes.Rebirth:FireServer()
	waitFor(3, function() return attr("Rebirths") == before + 1 end)
	start = attr("Cash")
	return start
end
local function perk(id)
	local before = attr(id)
	remotes.BuyPerk:FireServer(id)
	return waitFor(1, function() return attr(id) > before end) ~= nil
end
-- Buys a safe off its stand and says whether it ended up overhead
local function grab(id)
	local stand = map.Yard:FindFirstChild(id)
	go(stand.Position + Vector3.new(0, 4, 7))
	local prompt = stand.SafePrompt
	prompt:InputHoldBegin()
	task.wait(prompt.HoldDuration + 0.3)
	prompt:InputHoldEnd()
	return waitFor(1.5, function() return attr("Carrying") == "Safe" end) ~= nil
end
local function smash()
	local smashed
	local connection = remotes.Smashed.OnClientEvent:Connect(function(info) smashed = info end)
	go(Vector3.new(24, 48.5, 0), Vector3.new(1, 0, 0))
	remotes.DropSafe:FireServer()
	waitFor(6, function() return smashed end)
	connection:Disconnect()
	task.wait(1)
	return smashed
end

waitFor(40, function() return attr("Plot") and player.Character end)
task.wait(2)
rich()
check("starts with no rebirths", attr("Rebirths") == 0, attr("Rebirths"))
check("Emerald is locked", not grab("Emerald"))
check("no points, no upgrade", not perk("PerkCash"))

rebirth()
check("a rebirth gives a point", Perks.Points(player) == 1, Perks.Points(player))
check("too dear is refused", not perk("PerkSpeed"))
check("Head Start bought", perk("PerkCash"))
check("points are spent", Perks.Points(player) == 0 and not perk("PerkMoney"))
rich()
check("Emerald opens at 1", grab("Emerald"))
check("Emerald smashes", smash() ~= nil)
check("Galaxy still locked", not grab("Galaxy"))

local start = rebirth()
check("Head Start gives $2K", start == 2000, start)
while attr("Rebirths") < 5 do rebirth() end
rich()
check("Galaxy opens at 5", grab("Galaxy"))
check("Galaxy smashes", smash() ~= nil)
check("Royal still locked", not grab("Royal"))
while attr("Rebirths") < 10 do rebirth() end
rich()

local income, luck, speed = Stats.IncomeMultiplier(player), Stats.SafeLuck(player, 100), player.Character.Humanoid.WalkSpeed
check("Golden Touch", perk("PerkMoney") and math.abs(Stats.IncomeMultiplier(player) / income - 1.25) < 0.001, Stats.IncomeMultiplier(player) / income)
check("Lucky Charm", perk("PerkLuck") and math.abs(Stats.SafeLuck(player, 100) / luck - 1.2) < 0.001, Stats.SafeLuck(player, 100) / luck)
check("Turbo Legs", perk("PerkSpeed") and waitFor(2, function() return player.Character.Humanoid.WalkSpeed > speed * 1.03 end), player.Character.Humanoid.WalkSpeed / speed)
check("Keep Floors opens floor 2 at once", perk("PerkFloor") and waitFor(1, function() return attr("Lift") == 2 end), attr("Lift"))
rich()
check("Royal opens at 10", grab("Royal"))
check("Royal smashes", smash() ~= nil)
rebirth()
check("upgrades survive a rebirth", attr("PerkMoney") == 1 and attr("PerkLuck") == 1 and attr("PerkSpeed") == 1 and attr("PerkCash") == 1 and attr("PerkFloor") == 1 and attr("Lift") == 2, attr("Lift"))
return table.concat(results, "\n")
