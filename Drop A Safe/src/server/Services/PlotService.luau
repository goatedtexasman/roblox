--[[
	Player bases: claiming one, placing loot on pedestals, income, selling, stealing, locking.
	The last plot belongs to Grandpa, an NPC anyone can rob, so stealing works in empty servers.

	A stolen item stays in the owner's data until the thief gets it home. If the thief is
	bonked, dies or leaves, or the owner leaves, it goes straight back.
]]
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local LootConfig = require(Shared.Config.Loot)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Luck = require(Shared.Util.Luck)
local Passes = require(Shared.Util.Passes)
local Pets = require(Shared.Util.Pets)
local Stats = require(Shared.Util.Stats)
local PassConfig = require(Shared.Config.Passes)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CheckpointService = require(script.Parent.CheckpointService)
local CarryService = require(script.Parent.CarryService)
local CharacterService = require(script.Parent.CharacterService)
local map = require(script.Parent.Parent.World.Map)

local PlotService = {}
local plots = {} -- [index] = { Model, Owner = Player?, Npc = bool, Slots = { [n] = { Item, Model, Thief = Player? } }, LockReadyAt }
local plotOf = {}
local RED = Color3.fromRGB(255, 110, 110)
local GREEN = Color3.fromRGB(120, 255, 130)
local GOLD = Color3.fromRGB(255, 205, 60)

local function toast(player, text, color, sound)
	Remotes.Toast:FireClient(player, text, color)
	if sound then
		Remotes.Sound:FireClient(player, sound)
	end
end

local function isLocked(plot)
	return workspace:GetServerTimeNow() < (plot.Model:GetAttribute("LockedUntil") or 0)
end

local function salePrice(player, item)
	return item.Income * Game.SellSeconds * Passes.Multiplier(player, "Cash")
end

local function updateIncome(plot)
	if not plot.Owner then
		return
	end
	local total = 0
	for _, slot in plot.Slots do
		if not slot.Thief then
			total += slot.Item.Income
		end
	end
	plot.Owner:SetAttribute("Income", Stats.Income(plot.Owner, total))
end

-- How long a thief must hold; the owner's pet can slow them down
local function stealSeconds(plot)
	return Game.StealHoldSeconds * (1 + (if plot.Owner then Pets.Boost(plot.Owner, "StealTime") else 0))
end

local function updatePedestals(plot)
	local open = if plot.Owner then plot.Owner:GetAttribute("Slots") else (if plot.Npc then 5 else 0)
	for n = 1, 10 do
		local slot = plot.Model["Slot" .. n]
		local look = slot:FindFirstChildWhichIsA("MeshPart") or slot -- the model drawn over it, if imported
		look.Transparency = if n <= open then 0 else 0.8
	end
end

local steal, sell

local function display(plot, n)
	local slot = plot.Slots[n]
	local model = Models.Loot(slot.Item)
	slot.Model = model
	model.PrimaryPart.Anchored = true
	model:PivotTo(plot.Model["Slot" .. n].CFrame * CFrame.new(0, 3.4, 0))
	model:SetAttribute("OwnerId", if plot.Owner then plot.Owner.UserId else 0)
	Models.PedestalLabel(model, slot.Item)
	local function prompt(name, action, hold, offsetY, key, callback)
		local p = Instance.new("ProximityPrompt")
		p.Name = name
		p.ActionText = action
		p.ObjectText = slot.Item.Name
		p.HoldDuration = hold
		p.KeyboardKeyCode = key
		p.UIOffset = Vector2.new(0, offsetY)
		p.MaxActivationDistance = 8
		p.RequiresLineOfSight = false
		p.Parent = model.PrimaryPart
		-- Time the hold here too: exploiters can skip it. After a lag spike an honest hold looks
		-- short, so wait out what is missing (less half a second) instead of refusing it.
		local heldSince = {}
		p.PromptButtonHoldBegan:Connect(function(player)
			heldSince[player] = os.clock()
		end)
		p.Triggered:Connect(function(player)
			local since = heldSince[player]
			heldSince[player] = nil
			if not since then
				return
			end
			local missing = p.HoldDuration - 0.5 - (os.clock() - since)
			if missing > 0 then
				task.wait(missing)
			end
			if plot.Slots[n] ~= slot or slot.Thief then
				return -- someone else was faster
			end
			if CharacterService.Near(player, model.PrimaryPart, p.MaxActivationDistance) then
				callback(player, plot, n)
			end
		end)
	end
	-- The client hides the one that does not apply to the local player
	prompt("StealPrompt", "Steal", stealSeconds(plot), 0, Enum.KeyCode.E, steal)
	if plot.Owner then
		prompt("SellPrompt", "Sell for " .. Format.Cash(salePrice(plot.Owner, slot.Item)), 1, 0, Enum.KeyCode.E, sell)
	end
	model.Parent = plot.Model
end

local function put(plot, n, item)
	plot.Slots[n] = { Item = item }
	display(plot, n)
	if plot.Owner then
		DataService.Get(plot.Owner).Loot[tostring(n)] = item.Id
	end
	updateIncome(plot)
end

local function clear(plot, n)
	local slot = plot.Slots[n]
	if slot and slot.Model then
		slot.Model:Destroy()
	end
	plot.Slots[n] = nil
	local data = plot.Owner and DataService.Get(plot.Owner)
	if data then
		data.Loot[tostring(n)] = nil
	end
	updateIncome(plot)
end

local function freeSlot(plot)
	for n = 1, plot.Owner:GetAttribute("Slots") do
		if not plot.Slots[n] then
			return n
		end
	end
	return nil
end

function sell(player, plot, n)
	if player ~= plot.Owner then
		return
	end
	local item = plot.Slots[n].Item
	local cash = salePrice(player, item)
	clear(plot, n)
	DataService.AddCash(player, cash)
	toast(player, "Sold " .. item.Name .. " for " .. Format.Cash(cash), GREEN, "Sell")
end

function steal(player, plot, n)
	if player == plot.Owner then
		return
	end
	if isLocked(plot) then
		toast(player, "Locked", RED, "Error")
		return
	end
	if CarryService.Get(player) then
		toast(player, "Hands full", RED, "Error")
		return
	end
	local slot = plot.Slots[n]
	local given = CarryService.Give(player, {
		Kind = "Loot", Id = slot.Item.Id, Name = slot.Item.Name, Model = Models.Loot(slot.Item), Item = slot.Item, Stolen = true,
		OnDrop = function()
			-- Back on its pedestal
			slot.Thief = nil
			if plot.Slots[n] == slot then
				display(plot, n)
				updateIncome(plot)
				if plot.Owner then
					toast(plot.Owner, "Your " .. slot.Item.Name .. " is back", GREEN, "Returned")
				end
			end
		end,
		OnDelivered = function()
			if plot.Slots[n] == slot then
				clear(plot, n)
				if plot.Owner then
					toast(plot.Owner, player.DisplayName .. " got away with your " .. slot.Item.Name, RED, "Lost")
				end
			end
		end,
	})
	if not given then
		return
	end
	slot.Thief = player
	slot.Model:Destroy()
	slot.Model = nil
	updateIncome(plot)
	if plot.Owner then
		toast(plot.Owner, player.DisplayName .. " is stealing your " .. slot.Item.Name .. "!", RED)
	end
end

local function insidePlot(plot, position)
	local offset = plot.Model.PrimaryPart.CFrame:PointToObjectSpace(position)
	local half = plot.Model.PrimaryPart.Size / 2
	return math.abs(offset.X) < half.X and math.abs(offset.Z) < half.Z and offset.Y > -5 and offset.Y < 25
end

local fullWarned = {}
local function checkDelivery(plot)
	local player = plot.Owner
	local item = player and CarryService.Get(player)
	local root = player and player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (item and item.Kind == "Loot" and root and insidePlot(plot, root.Position)) then
		return
	end
	local n = freeSlot(plot)
	if not n then
		-- Worse than everything on show: sell it, or the player is stuck holding it
		local worst = math.huge
		for _, slot in plot.Slots do
			worst = math.min(worst, slot.Item.Income)
		end
		if item.Item.Income <= worst then
			local cash = salePrice(player, item.Item)
			CarryService.Take(player)
			item.Model:Destroy()
			if item.OnDelivered then
				item.OnDelivered()
			end
			DataService.AddCash(player, cash)
			toast(player, "Base full. Sold " .. item.Name .. " for " .. Format.Cash(cash), GREEN, "Sell")
			return
		end
		if os.clock() - (fullWarned[player] or 0) > 4 then
			fullWarned[player] = os.clock()
			Remotes.Sound:FireClient(player, "Error") -- the guide sign already says why
		end
		return
	end
	CarryService.Take(player)
	item.Model:Destroy()
	if item.OnDelivered then
		item.OnDelivered()
	end
	put(plot, n, item.Item)
	CheckpointService.Step(player, "Put loot on base")
	toast(player, item.Name .. ": +" .. Format.Cash(item.Item.Income * Stats.IncomeMultiplier(player)) .. "/s", GREEN, "Deliver")
end

function PlotService.CancelTheftsFrom(plot)
	for _, slot in plot.Slots do
		if slot.Thief then
			CarryService.Drop(slot.Thief)
		end
	end
end

-- Call after anything that Stats.Income reads has changed
function PlotService.RefreshIncome(player)
	if plotOf[player] then
		updateIncome(plotOf[player])
	end
end

function PlotService.SendHome(player)
	local plot = plotOf[player]
	if plot and player.Character then
		player.Character:PivotTo(plot.Model.Spawn.CFrame + Vector3.new(0, 4, 0))
	end
end

-- Empties the base (rebirth)
function PlotService.Reset(player)
	local plot = plotOf[player]
	if plot then
		PlotService.CancelTheftsFrom(plot)
		for n = 1, 10 do
			clear(plot, n)
		end
		updatePedestals(plot)
	end
end

local function lock(plot)
	local now = workspace:GetServerTimeNow()
	if now < plot.LockReadyAt then
		return
	end
	local seconds = Game.LockSeconds * (1 + Pets.Boost(plot.Owner, "LockTime"))
	plot.LockReadyAt = now + seconds + Game.LockCooldown
	plot.Model:SetAttribute("LockedUntil", now + seconds)
	plot.Model:SetAttribute("LockReadyAt", plot.LockReadyAt)
	plot.Model.Shield.Transparency = 0.2
	toast(plot.Owner, "Base locked, " .. seconds .. "s", GREEN, "Lock")
	task.delay(seconds + 0.1, function() -- just after, or the shield could stay up
		if not isLocked(plot) then
			plot.Model.Shield.Transparency = 1
		end
	end)
end

-- A pass changed: new income and sale prices, and a gold name for VIPs
local function applyPasses(plot)
	local player = plot.Owner
	plot.Model.Sign.SurfaceGui.Text.TextColor3 = if Passes.Has(player, "Vip") then GOLD else plot.SignColor
	updateIncome(plot)
	for _, slot in plot.Slots do
		local prompt = slot.Model and slot.Model.PrimaryPart:FindFirstChild("SellPrompt")
		if prompt then
			prompt.ActionText = "Sell for " .. Format.Cash(salePrice(player, slot.Item))
		end
	end
end

-- Another pet is out: new income, and thieves may need longer or shorter
function PlotService.RefreshPet(player)
	local plot = plotOf[player]
	if plot then
		updateIncome(plot)
		for _, slot in plot.Slots do
			local prompt = slot.Model and slot.Model.PrimaryPart:FindFirstChild("StealPrompt")
			if prompt then
				prompt.HoldDuration = stealSeconds(plot)
			end
		end
	end
end

local function toSpawn(plot, character)
	character:WaitForChild("HumanoidRootPart", 10)
	task.wait(0.15) -- let Roblox finish its own spawn placement
	character:PivotTo(plot.Model.Spawn.CFrame + Vector3.new(0, 4, 0))
end

function PlotService.Init()
	for _, model in map.Plots:GetChildren() do
		local index = model:GetAttribute("Index")
		local plot = { Model = model, Slots = {}, LockReadyAt = 0, SignColor = model.Sign.SurfaceGui.Text.TextColor3 }
		plots[index] = plot
		model.LockPad.Touched:Connect(function(hit)
			local player = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent)
			if player and player == plot.Owner then
				lock(plot)
			end
		end)
	end
	local npc = plots[#plots]
	npc.Npc = true
	npc.Model.Sign.SurfaceGui.Text.Text = "Grandpa's Garage"
	npc.Model.LockPad:Destroy()
	for _, plot in plots do
		updatePedestals(plot)
	end
end

function PlotService.PlayerAdded(player)
	local plot
	for _, candidate in plots do
		if not candidate.Owner and not candidate.Npc then
			plot = candidate
			break
		end
	end
	if not plot then
		player:Kick("This server is full. Please join another one.")
		return
	end
	plot.Owner = player
	plotOf[player] = plot
	plot.Model:SetAttribute("OwnerId", player.UserId)
	plot.Model.Sign.SurfaceGui.Text.Text = player.DisplayName .. "'s Base"
	player:SetAttribute("Plot", plot.Model.Name)
	updatePedestals(plot)

	local data = DataService.Get(player)
	for key, id in table.clone(data.Loot) do
		if LootConfig.ById[id] then
			put(plot, tonumber(key), LootConfig.ById[id])
		else
			data.Loot[key] = nil -- item was removed from the game
		end
	end
	applyPasses(plot)

	if data.LastSeen > 0 then
		local away = math.min(os.time() - data.LastSeen, Game.OfflineMaxHours * 3600)
		local earned = math.floor(away * player:GetAttribute("Income") / Passes.CashBoost(player) * Game.OfflineShare * (if Passes.Has(player, "Vip") then PassConfig.Vip.AwayMultiplier else 1))
		if earned > 0 then
			DataService.AddCash(player, earned)
			task.delay(4, toast, player, "Your loot earned " .. Format.Cash(earned) .. " while you were away!", GREEN)
		end
	end

	player:GetAttributeChangedSignal("Slots"):Connect(function()
		updatePedestals(plot)
	end)
	for _, attribute in { "Payday", "PerkMoney" } do
		player:GetAttributeChangedSignal(attribute):Connect(function()
			PlotService.RefreshIncome(player)
		end)
	end
	for _, attribute in { Passes.Attribute("Cash"), Passes.Attribute("Vip"), "Plus" } do
		player:GetAttributeChangedSignal(attribute):Connect(function()
			if plot.Owner == player then
				applyPasses(plot)
			end
		end)
	end
	local boosted = Passes.CashBoost(player)
	player:GetAttributeChangedSignal("CashBoost"):Connect(function() -- every second, so only act on a start or an end
		if Passes.CashBoost(player) ~= boosted and plot.Owner == player then
			boosted = Passes.CashBoost(player)
			applyPasses(plot)
		end
	end)
	player.CharacterAdded:Connect(function(character)
		toSpawn(plot, character)
	end)
	if player.Character then
		task.spawn(toSpawn, plot, player.Character)
	end
end

function PlotService.PlayerRemoving(player)
	local plot = plotOf[player]
	if not plot then
		return
	end
	CarryService.Drop(player) -- anything they were stealing goes back first
	PlotService.CancelTheftsFrom(plot)
	for n, slot in plot.Slots do
		if slot.Model then
			slot.Model:Destroy()
		end
	end
	-- Data is left alone here: DataService saves it right after this
	plot.Slots = {}
	plot.Owner = nil
	plot.LockReadyAt = 0
	plot.Model:SetAttribute("OwnerId", nil)
	plot.Model:SetAttribute("LockedUntil", nil)
	plot.Model:SetAttribute("LockReadyAt", nil)
	plot.Model.Shield.Transparency = 1
	plot.Model.Sign.SurfaceGui.Text.Text = "Empty base"
	plot.Model.Sign.SurfaceGui.Text.TextColor3 = plot.SignColor
	updatePedestals(plot)
	plotOf[player] = nil
	fullWarned[player] = nil
end

function PlotService.Start()
	task.spawn(function()
		local npc = plots[#plots]
		local rng = Random.new()
		while true do
			for n = 1, 5 do
				if not npc.Slots[n] then
					put(npc, n, Luck.Roll(1, rng))
					break
				end
			end
			-- Fill up fast at server start, then trickle
			task.wait(if npc.Slots[5] or time() > 30 then Game.NpcRestockSeconds else 0.1)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(1)
			for player in plotOf do
				local income = player:GetAttribute("Income") or 0
				if income > 0 then
					DataService.AddCash(player, income)
				end
			end
		end
	end)
	while true do
		task.wait(0.15)
		for _, plot in plots do
			checkDelivery(plot)
		end
	end
end

return PlotService
