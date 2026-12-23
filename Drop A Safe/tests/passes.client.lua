--[[
	The game passes, bought for pretend: prices, the odds page, double cash, double luck, VIP.
	Purchases are only pretend in "fresh" (Util/TestMode). With "play" they are real, so this skips itself.
	While a "fresh" playtest runs:
	  node tools/studio.js run Client tests/passes.client.lua
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local remotes = game.ReplicatedStorage.Remotes
local Shared = game.ReplicatedStorage.Shared
local Config = require(Shared.Config.Passes)
local LootConfig = require(Shared.Config.Loot)
local Luck = require(Shared.Util.Luck)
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
local function go(position, facing)
	player.Character:PivotTo(CFrame.lookAt(position, position + (facing or Vector3.new(0, 0, -1))))
	task.wait(0.7)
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
local function buy(id)
	remotes.BuyPass:FireServer(id)
	return waitFor(3, function() return player:GetAttribute("Pass_" .. id) == "Owned" end)
end
for _, id in Config.Order do
	if Config[id].Id ~= 0 then return "SKIPPED: " .. id .. " is a real pass now" end
end
waitFor(40, function() return player:GetAttribute("Plot") end)
local plot = map.Plots[player:GetAttribute("Plot")]

check("cash and VIP are for sale", player:GetAttribute("Pass_Cash") == "ForSale" and player:GetAttribute("Pass_Vip") == "ForSale")
check("luck is for sale", waitFor(10, function() return player:GetAttribute("Pass_Luck") == "ForSale" end), player:GetAttribute("Pass_Luck"))
remotes.BuyPass:FireServer("Rebirth") -- not a pass, must be ignored
remotes.BuyPass:FireServer({})

-- The odds shown must be the odds rolled
local rng = Random.new(7)
for _, luck in { 1.75, 40, 2750 } do
	local rolls, seen, worst, total = 60000, {}, 0, 0
	for _ = 1, rolls do
		local id = Luck.Roll(luck, rng).Rarity
		seen[id] = (seen[id] or 0) + 1
	end
	for id, chance in Luck.Chances(luck) do
		total += chance
		worst = math.max(worst, math.abs((seen[id] or 0) / rolls - chance))
	end
	check("odds match rolls at luck " .. luck, worst < 0.01 and math.abs(total - 1) < 1e-9, string.format("off by %.4f", worst))
end

-- Every item is on the odds page
local odds = player.PlayerGui.Shop.Panel.Odds.List
local missing = 0
for _, item in LootConfig.Items do
	if not odds:FindFirstChild(item.Name) then missing += 1 end
end
check("every item has odds", missing == 0, missing)

-- Cash: steal something from Grandpa for an income
local grandpa = map.Plots["Plot" .. #map.Plots:GetChildren()]
local target = waitFor(10, function()
	for _, child in grandpa:GetChildren() do
		if child:IsA("Model") and child:GetAttribute("OwnerId") and child.PrimaryPart then return child end
	end
	return nil
end)
go(target.PrimaryPart.Position + Vector3.new(0, 1, 5))
use(target.PrimaryPart.StealPrompt)
waitFor(2, function() return player:GetAttribute("Carrying") == "Loot" end)
go(plot.PrimaryPart.Position + Vector3.new(0, 4, 0))
check("an income to double", waitFor(3, function() return (player:GetAttribute("Income") or 0) > 0 end), player:GetAttribute("Income"))
local income = player:GetAttribute("Income")
local mine
for _, child in plot:GetChildren() do
	if child:IsA("Model") and child:GetAttribute("OwnerId") == player.UserId and child.PrimaryPart then mine = child end
end
local prompt = mine.PrimaryPart.SellPrompt
local words = prompt.ActionText
check("buy 2x Cash", buy("Cash"))
check("income doubles", waitFor(2, function() return player:GetAttribute("Income") == income * 2 end), player:GetAttribute("Income"))
check("sale price doubles", waitFor(2, function() return prompt.ActionText ~= words end), words .. " > " .. prompt.ActionText)

-- Luck: the server must count it
check("buy 2x Luck", buy("Luck"))
go(map.Yard.Rusty.Position + Vector3.new(0, 4, 7))
use(map.Yard.Rusty.SafePrompt)
waitFor(2, function() return player:GetAttribute("Carrying") == "Safe" end)
go(Vector3.new(24, 48.5, 0), Vector3.new(1, 0, 0))
local smashed
local connection = remotes.Smashed.OnClientEvent:Connect(function(info)
	if info.OwnerId == player.UserId then smashed = info end
end)
local minute = workspace:GetAttribute("LuckMultiplier")
remotes.DropSafe:FireServer()
waitFor(6, function() return smashed end)
connection:Disconnect()
check("a drop is twice as lucky", smashed and math.abs(smashed.Luck - Luck.ForFall(smashed.Fall) * 2 * minute) < 0.01, smashed and smashed.Luck)

-- VIP
local sign = plot.Sign.SurfaceGui.Text
local function panColor()
	local pan = player.Backpack:FindFirstChild("Frying Pan") or player.Character:FindFirstChild("Frying Pan")
	local part = pan and pan:FindFirstChild("Pan")
	return part and part.Color
end
local Pans = require(Shared.Config.Pans)
check("buy VIP", buy("Vip"))
check("gold sign", waitFor(2, function() return sign.TextColor3 == Color3.fromRGB(255, 205, 60) end))
check("gold pan", waitFor(2, function() return panColor() == Pans.Gold.Color end))

-- The vault, box by box
local Vault = require(Shared.Config.Vault)
local before = player:GetAttribute("Income")
remotes.ChoosePan:FireServer("Void") -- not out yet, must be ignored
remotes.OpenVault:FireServer()
check("the free box opens", waitFor(3, function() return player:GetAttribute("Vault") == 1 end))
check("its 2x cash works on top of the pass", waitFor(2, function() return player:GetAttribute("Income") == before * 2 end), player:GetAttribute("Income"))
check("the boost runs down", waitFor(4, function() return player:GetAttribute("CashBoost") < Vault.Boxes[1].Boost * 60 - 1.5 end), player:GetAttribute("CashBoost"))
check("a shut pan can't be used", panColor() == Pans.Gold.Color)
for n = 2, #Vault.Boxes do
	remotes.OpenVault:FireServer()
	waitFor(2, function() return player:GetAttribute("Vault") == n end)
end
check("every box opens in order", player:GetAttribute("Vault") == #Vault.Boxes, player:GetAttribute("Vault"))
check("the last pan is in hand", waitFor(2, function() return panColor() == Pans.Void.Color end))
remotes.OpenVault:FireServer() -- nothing left, must be ignored
remotes.ChoosePan:FireServer("Pizza")
check("pick another pan", waitFor(2, function() return panColor() == Pans.Pizza.Color end))
remotes.ChoosePan:FireServer("")
check("back to the usual pan", waitFor(2, function() return panColor() == Pans.Gold.Color end))
check("still nine boxes", player:GetAttribute("Vault") == #Vault.Boxes)

-- Roblox Plus: run tests/plus.server.lua first, which turns it on
if player:GetAttribute("Plus") then
	check("gold name", player.Character.Head:FindFirstChild("PlusName") ~= nil)
	check("Roblox's own name is off", player.Character.Humanoid.DisplayDistanceType == Enum.HumanoidDisplayDistanceType.None)
	remotes.ClaimPlus:FireServer()
	check("the daily safe is in hand", waitFor(3, function() return player:GetAttribute("Carrying") == "Safe" end), player:GetAttribute("CarryId"))
	local safe = player.Character:FindFirstChildWhichIsA("Model")
	check("and it shines", safe and safe:FindFirstChild("Glints", true) ~= nil)
	check("only once a day", player:GetAttribute("PlusDay") == math.floor(workspace:GetServerTimeNow() / 86400))
else
	table.insert(results, "SKIPPED  Roblox Plus: not a member")
end
return table.concat(results, "\n")
