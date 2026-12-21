--!nonstrict
-- Mock: a fake server for previewing the UI in Studio when ReplicatedStorage.Remotes is missing
-- (no gameplay scripts in the place). It imitates the gameplay server's remotes and attributes.
-- Never runs in a live game: Remotes.MockMode is only set inside Studio.
--
-- Preview keys:  O = Order Board   L = sit in / leave a fake launcher   R = random delivery result

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

local Remotes = require(script.Parent.Remotes)
local GameConfig = require(script.Parent.GameConfig)

return function()
	local player = Players.LocalPlayer
	local N = Remotes.Names

	-- local-only leaderstats + attributes (same names the server uses)
	local stats = player:FindFirstChild("leaderstats") or Instance.new("Folder")
	stats.Name = "leaderstats"
	local cash = stats:FindFirstChild("Cash") or Instance.new("IntValue")
	cash.Name = "Cash"
	cash.Value = 250
	cash.Parent = stats
	local stars = stats:FindFirstChild("Stars") or Instance.new("IntValue")
	stars.Name = "Stars"
	stars.Value = 4
	stars.Parent = stats
	stats.Parent = player
	player:SetAttribute("CrewHostUserId", player.UserId)
	player:SetAttribute("CrewSize", 1)
	player:SetAttribute("CompanyCash", cash.Value)
	player:SetAttribute("ZoneUnlocked", 2)
	player:SetAttribute("OwnedSkins", "RocketSlingshot")
	for id in GameConfig.Upgrades do
		player:SetAttribute("Upgrade_" .. id, 0)
	end
	player:SetAttribute("LaunchMode", "Package")

	local function addCash(n)
		cash.Value += n
		player:SetAttribute("CompanyCash", cash.Value)
	end

	local n = 0
	local function offer(pkg, name, integrity, pay, dest, zone, rule, timeLimit)
		n += 1
		return { Id = "mock" .. n, PackageName = name, PackageType = pkg, Integrity = integrity, BasePay = pay, EstimatedPay = pay, DestinationName = dest, Zone = zone, ZoneName = GameConfig.Zones[zone].Name, Rule = rule, TimeLimit = timeLimit, Attempts = 0 }
	end
	local function newOffers()
		return {
			offer("Pizza", "Pizza", 60, 35, "Rosa's Diner", 1, "TimeLimit", 60),
			offer("China", "Grandma's China", 25, 225, "12 Maple Court", 2),
			offer("FishTank", "Fish Tank", 40, 150, "Pet Palace", 2, "UprightOnly"),
		}
	end
	local offers = newOffers()
	local active = nil
	local function broadcast()
		Remotes.emitLocal(N.OrdersUpdated, { HostUserId = player.UserId, Offers = offers, Active = active })
	end
	task.delay(1, broadcast)

	Remotes.mockServerHandler(N.AcceptOrder, function(id)
		if id == nil then
			active = nil
			offers = newOffers()
			broadcast()
			return
		end
		for i, o in offers do
			if o.Id == id then
				table.remove(offers, i)
				if o.TimeLimit then
					o.Deadline = workspace:GetServerTimeNow() + o.TimeLimit
				end
				active = o
				broadcast()
				Remotes.emitLocal(N.Notify, "Order accepted: " .. o.PackageName, "good")
			end
		end
	end)

	Remotes.mockServerHandler(N.JoinCrew, function(hostUserId)
		Remotes.emitLocal(N.Notify, if hostUserId then "Joined the crew!" else "You're running your own company again.", "good")
	end)

	-- Launcher -------------------------------------------------------------
	local function sit(on)
		player:SetAttribute("OperatingLauncher", if on then "mock-launcher" else "")
		player:SetAttribute("Charging", false)
	end

	local function fire(power)
		player:SetAttribute("LauncherReadyAt", workspace:GetServerTimeNow() + 4 * (1 - 0.08 * (player:GetAttribute("Upgrade_Reload") or 0)))
		if player:GetAttribute("LaunchMode") == "Self" then
			sit(false)
			Remotes.emitLocal(N.Notify, "Wheee! (self-launch)", "info")
			return
		end
		if not active then
			Remotes.emitLocal(N.Notify, "Take an order at the Order Board first, or switch to Self launch.", "bad")
			return
		end
		local o = active
		o.Attempts += 1
		broadcast()
		-- fake flight: sweet spot near 70% power
		local miss = math.abs(power - 0.7)
		local maxI = o.Integrity + 6 * (player:GetAttribute("Upgrade_BubbleWrap") or 0)
		local left = maxI
		for _ = 1, 3 do
			task.wait(0.4)
			left = math.max(0, left - maxI * miss * 0.6)
			Remotes.emitLocal(N.PackageDamaged, { OrderId = o.Id, Integrity = left, MaxIntegrity = maxI, Damage = 1 })
		end
		task.wait(0.4)
		local frac = left / maxI
		local result = if miss > 0.45 then "Missed" elseif frac >= 0.8 then "Perfect" elseif frac >= 0.4 then "Good" elseif frac > 0 then "Dented" else "Broken"
		local mult = ({ Perfect = 1.25, Good = 1, Dented = 0.5, Broken = 0, Missed = 0 })[result]
		local starsEarned = ({ Perfect = 3, Good = 2, Dented = 1, Broken = 0, Missed = 0 })[result]
		local bullseye = miss < 0.05
		local total = math.floor(o.BasePay * mult * (if bullseye then 1.2 else 1) + 0.5)
		addCash(total)
		stars.Value += starsEarned
		local continues = result == "Missed"
		if not continues then
			active = nil
			offers = newOffers()
		end
		Remotes.emitLocal(N.DeliveryResolved, {
			OrderId = o.Id,
			Result = result,
			Reason = if continues then "OutsideZone" else nil,
			PackageName = o.PackageName,
			DestinationName = o.DestinationName,
			IntegrityFraction = frac,
			Bullseye = bullseye,
			Stars = starsEarned,
			Payout = if continues then nil else { Base = o.BasePay, ZoneMultiplier = 1, ResultPay = mult, Bullseye = bullseye, CrewBonus = 0, DoubleCash = false, Total = total },
			Paid = { [tostring(player.UserId)] = { Cash = total, Stars = starsEarned } },
			OrderContinues = continues,
		})
		broadcast()
	end

	Remotes.mockServerHandler(N.LaunchRequest, function(action, arg)
		if action == "Charge" then
			if (player:GetAttribute("LauncherReadyAt") or 0) > workspace:GetServerTimeNow() then
				return
			end
			player:SetAttribute("ChargeStart", workspace:GetServerTimeNow())
			player:SetAttribute("Charging", true)
		elseif action == "Release" then
			if not player:GetAttribute("Charging") then
				return
			end
			local l = GameConfig.Launcher
			local t = math.max(0, (arg or workspace:GetServerTimeNow()) - player:GetAttribute("ChargeStart")) / l.MeterFillTime
			local phase = t % 2
			local power = math.max(if phase <= 1 then phase else 2 - phase, l.MinPower)
			player:SetAttribute("Charging", false)
			print(("[FragileUI mock] Release power=%.2f"):format(power))
			fire(power)
		elseif action == "Mode" then
			player:SetAttribute("LaunchMode", arg)
		elseif action == "Exit" then
			sit(false)
		end
	end)

	-- Upgrades / launchers ---------------------------------------------------
	Remotes.mockServerHandler(N.BuyUpgrade, function(id)
		task.wait(0.3)
		local cost
		if GameConfig.Upgrades[id] then
			local lvl = player:GetAttribute("Upgrade_" .. id) or 0
			cost = GameConfig.UpgradeCost(id, lvl)
			if cost and cash.Value >= cost then
				addCash(-cost)
				player:SetAttribute("Upgrade_" .. id, lvl + 1)
				Remotes.emitLocal(N.Notify, ("%s upgraded to level %d!"):format(GameConfig.Upgrades[id].DisplayName, lvl + 1), "good")
				return
			end
		elseif GameConfig.LauncherTiers[id] then
			cost = GameConfig.LauncherTiers[id].Cost
			if cash.Value >= cost then
				addCash(-cost)
				player:SetAttribute("OwnsLauncher_" .. id, true)
				Remotes.emitLocal(N.Notify, GameConfig.LauncherTiers[id].DisplayName .. " bought!", "good")
				return
			end
		end
		Remotes.emitLocal(N.Notify, "Not enough Cash.", "bad")
	end)

	Remotes.mockServerHandler(N.EquipSkin, function(key)
		player:SetAttribute("EquippedSkin", key)
		Remotes.emitLocal(N.Notify, "Skin equipped!", "good")
	end)

	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		if input.KeyCode == Enum.KeyCode.O then
			broadcast()
			Remotes.emitLocal(N.OpenOrderBoard)
		elseif input.KeyCode == Enum.KeyCode.L then
			sit(player:GetAttribute("OperatingLauncher") ~= "mock-launcher")
		elseif input.KeyCode == Enum.KeyCode.R then
			local names = { "Perfect", "Good", "Dented", "Broken", "Missed" }
			local r = names[math.random(1, #names)]
			Remotes.emitLocal(N.DeliveryResolved, {
				Result = r,
				PackageName = "Egg Crate",
				IntegrityFraction = math.random(),
				Bullseye = math.random() < 0.4,
				Stars = ({ Perfect = 3, Good = 2, Dented = 1, Broken = 0, Missed = 0 })[r],
				Payout = { Total = math.random(10, 300), CrewBonus = 0.2, DoubleCash = true },
				OrderContinues = r == "Missed",
				Reason = if r == "Missed" then "DidNotSettle" else nil,
			})
		end
	end)

	task.delay(2, function()
		Remotes.emitLocal(N.Notify, "PREVIEW MODE: O = Order Board, L = launcher, R = random result", "info")
	end)
end
