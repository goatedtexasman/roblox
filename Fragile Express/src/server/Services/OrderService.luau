--[[
	OrderService
	Each crew sees 3 orders on the Order Board (generated for the host, shared
	with guests). One order is active per crew at a time; any crew member can
	launch it.

	Remotes
	  AcceptOrder (C->S) (offerId: string)  take an offer; (nil) drops the active order
	  OrdersUpdated (S->C) (state: OrderState)  sent to every crew member on change
	  DeliveryResolved (S->C) (result: DeliveryResolvedInfo)  to every crew member

	Delivery rules (design doc)
	  Perfect / Good / Dented / Broken by Integrity left; Missed if not in zone.
	  Missed: order stays active with no penalty, next launch gets a fresh package.
	    (GUESS: doc says "goes back on the board"; keeping it active is one click
	    fewer and has the same effect.)
	  Broken: order ends, flat 10% comedy payout (no bonuses, 0 Stars), slot refills.
	  Fish Tank (UprightOnly) resting upside down counts as Broken.
	  Pizza (TimeLimit): order fails if not delivered within 60 s of accepting.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CrewService = require(script.Parent.CrewService)
local EconomyService = require(script.Parent.EconomyService)
local PackageService = require(script.Parent.PackageService)
local DropZone = require(script.Parent.DropZone)

local OrderService = {}

local offers: { [Player]: { any } } = {} -- host -> offers
local activeOrder: { [Player]: any } = {} -- host -> order
local rng = Random.new()

-- What clients receive. Never includes the DropZonePart instance itself
-- (it would replicate fine, but positions keep the payload simple for UI).
local function publicOrder(o: any): any
	if not o then
		return nil
	end
	return {
		Id = o.Id,
		PackageType = o.PackageType,
		PackageName = o.PackageName,
		Integrity = o.Integrity,
		Weight = o.Weight,
		Rule = o.Rule,
		Zone = o.Zone,
		ZoneName = o.ZoneName,
		DestinationName = o.DestinationName,
		DropZonePosition = o.DropZonePart.Position,
		BasePay = o.BasePay,
		EstimatedPay = o.EstimatedPay,
		TimeLimit = o.TimeLimit,
		Deadline = o.Deadline, -- workspace:GetServerTimeNow() time, or nil
		Attempts = o.Attempts,
	}
end

local function pickPackage(maxZone: number): string?
	local pool = {}
	for id, def in Config.PackageData do
		if def.MinZone <= maxZone then
			table.insert(pool, id)
		end
	end
	table.sort(pool)
	if #pool == 0 then
		return nil
	end
	return pool[rng:NextInteger(1, #pool)]
end

local function makeOffer(host: Player): any?
	local maxZone = CrewService.GetZoneUnlocked(host)
	local zones = DropZone.GetUnlocked(maxZone)
	if #zones == 0 then
		return nil
	end
	local zonePart = zones[rng:NextInteger(1, #zones)]
	local zoneNum = DropZone.ZoneOf(zonePart)
	-- Packages up to the zone's tier (a Suburbs order may still be Socks).
	local typeId = pickPackage(zoneNum)
	if not typeId then
		return nil
	end
	local def = Config.PackageData[typeId]
	local zoneDef = Config.Zones[zoneNum] or Config.Zones[1]
	return {
		Id = HttpService:GenerateGUID(false),
		PackageType = typeId,
		PackageName = def.DisplayName,
		Integrity = def.Integrity,
		Weight = def.Weight,
		Rule = def.Rule,
		Zone = zoneNum,
		ZoneName = zoneDef.Name,
		DestinationName = DropZone.NameOf(zonePart),
		DropZonePart = zonePart,
		BasePay = def.BasePay,
		EstimatedPay = math.floor(def.BasePay * zoneDef.PayMultiplier),
		TimeLimit = def.TimeLimit,
		Attempts = 0,
	}
end

local function fillOffers(host: Player)
	local list = offers[host] or {}
	offers[host] = list
	-- Drop offers whose zone vanished (map edits in Studio).
	for i = #list, 1, -1 do
		if not list[i].DropZonePart:IsDescendantOf(workspace) then
			table.remove(list, i)
		end
	end
	while #list < Config.Orders.OffersPerPlayer do
		local o = makeOffer(host)
		if not o then
			break
		end
		table.insert(list, o)
	end
end

local function markZones()
	local byZone: { [BasePart]: { string } } = {}
	for _, o in activeOrder do
		byZone[o.DropZonePart] = byZone[o.DropZonePart] or {}
		table.insert(byZone[o.DropZonePart], o.Id)
	end
	for _, part in DropZone.GetAll() do
		local ids = byZone[part]
		part:SetAttribute("ActiveForOrders", if ids then table.concat(ids, ",") else "")
	end
end

function OrderService.Broadcast(host: Player)
	fillOffers(host)
	local state = {
		HostUserId = host.UserId,
		Offers = {},
		Active = publicOrder(activeOrder[host]),
	}
	for i, o in offers[host] do
		state.Offers[i] = publicOrder(o)
	end
	local o = activeOrder[host]
	for _, m in CrewService.GetMembers(host) do
		m:SetAttribute("OrderId", if o then o.Id else "")
		m:SetAttribute("OrderPackage", if o then o.PackageName else "")
		m:SetAttribute("OrderDestination", if o then o.DestinationName else "")
		m:SetAttribute("OrderDeadline", if o then o.Deadline or 0 else 0)
		Remotes.Get("OrdersUpdated"):FireClient(m, state)
	end
	markZones()
end

function OrderService.GetActive(player: Player): any?
	return activeOrder[CrewService.GetHost(player)]
end

local function endOrder(host: Player)
	local o = activeOrder[host]
	if o then
		PackageService.CancelOrder(o.Id)
	end
	activeOrder[host] = nil
end

local function accept(player: Player, offerId: any)
	local host = CrewService.GetHost(player)
	if offerId == nil then
		endOrder(host)
		OrderService.Broadcast(host)
		return
	end
	if type(offerId) ~= "string" then
		return
	end
	if activeOrder[host] then
		Remotes.Get("Notify"):FireClient(player, "Finish or drop your current order first.", "bad")
		return
	end
	local list = offers[host]
	if not list then
		return
	end
	for i, o in list do
		if o.Id == offerId then
			table.remove(list, i)
			if o.TimeLimit then
				o.Deadline = workspace:GetServerTimeNow() + o.TimeLimit
			end
			o.AcceptedBy = player
			activeOrder[host] = o
			OrderService.Broadcast(host)
			return
		end
	end
end

local function resolve(host: Player, o: any, resultName: string, info: any)
	local members = CrewService.GetMembers(host)
	for _, m in members do
		Remotes.Get("DeliveryResolved"):FireClient(m, info)
	end
	if resultName ~= "Missed" or info.Reason == "TimeUp" then
		activeOrder[host] = nil
	end
	OrderService.Broadcast(host)
end

local function onOutcome(record: any, outcome: any)
	local o = record.Order
	local host: Player? = nil
	for h, active in activeOrder do
		if active == o then
			host = h
			break
		end
	end
	if not host then
		return -- order was cancelled meanwhile
	end

	local result
	if outcome.Kind == "Missed" then
		result = Config.MissedResult
	elseif outcome.Kind == "Broken" then
		result = EconomyService.ResultFor(0)
	else
		result = EconomyService.ResultFor(outcome.Fraction)
		if o.Rule == "UprightOnly" and not outcome.Upright then
			result = EconomyService.ResultFor(0)
			outcome.Reason = "UpsideDown"
		end
	end

	local breakdown, paid = nil, {}
	if result.Name ~= "Missed" then
		breakdown, paid = EconomyService.PayCrew(host, o.BasePay, o.Zone, result, outcome.Bullseye)
	end

	resolve(host, o, result.Name, {
		OrderId = o.Id,
		Result = result.Name, -- DeliveryResult: Perfect | Good | Dented | Broken | Missed
		Reason = outcome.Reason, -- nil | "OutsideZone" | "DidNotSettle" | "Lost" | "UpsideDown" | "TimeUp" | "CarrierLeft"
		PackageName = o.PackageName,
		DestinationName = o.DestinationName,
		IntegrityFraction = outcome.Fraction,
		Bullseye = outcome.Bullseye,
		Stars = result.Stars,
		Payout = breakdown, -- { Base, ZoneMultiplier, ResultPay, Bullseye, CrewBonus, DoubleCash, Total } or nil
		Paid = paid, -- { [tostring(userId)] = { Cash, Stars } }
		Position = outcome.Position,
		OrderContinues = result.Name == "Missed",
	})
end

local function checkDeadlines()
	local now = workspace:GetServerTimeNow()
	for host, o in activeOrder do
		if o.Deadline and now > o.Deadline then
			PackageService.CancelOrder(o.Id)
			resolve(host, o, "Missed", {
				OrderId = o.Id,
				Result = "Missed",
				Reason = "TimeUp",
				PackageName = o.PackageName,
				DestinationName = o.DestinationName,
				IntegrityFraction = 0,
				Bullseye = false,
				Stars = 0,
				Paid = {},
				OrderContinues = false,
			})
		end
	end
end

function OrderService.Init()
	PackageService.OnOutcome = onOutcome

	Remotes.Get("AcceptOrder").OnServerEvent:Connect(accept)

	-- Order Board prompts. The client UI opens the board on OrdersUpdated with OpenBoard = true.
	local function hookBoard(inst: Instance)
		local part = if inst:IsA("BasePart") then inst else (inst:IsA("Model") and inst.PrimaryPart) or nil
		if not part or part:FindFirstChild("OrderPrompt") then
			return
		end
		local prompt = Instance.new("ProximityPrompt")
		prompt.Name = "OrderPrompt"
		prompt.ActionText = "Orders"
		prompt.ObjectText = "Order Board"
		prompt.HoldDuration = 0
		prompt.MaxActivationDistance = 12
		prompt.Parent = part
		prompt.Triggered:Connect(function(player)
			local host = CrewService.GetHost(player)
			OrderService.Broadcast(host)
			Remotes.Get("OpenOrderBoard"):FireClient(player)
		end)
	end
	for _, inst in CollectionService:GetTagged(Config.Tags.OrderBoard) do
		hookBoard(inst)
	end
	CollectionService:GetInstanceAddedSignal(Config.Tags.OrderBoard):Connect(hookBoard)

	CrewService.CrewChanged:Connect(function(host)
		-- A player who became a guest drops their own order.
		if not CrewService.IsHost(host) then
			endOrder(host)
			offers[host] = nil
			OrderService.Broadcast(CrewService.GetHost(host))
		else
			OrderService.Broadcast(host)
		end
	end)

	Players.PlayerAdded:Connect(function(player)
		DataService.WaitFor(player)
		if player.Parent then
			OrderService.Broadcast(player)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		endOrder(player)
		offers[player] = nil
		markZones()
	end)

	-- Re-roll offers when the zone unlock changes (Stars crossed a threshold).
	DataService.Changed:Connect(function(player)
		local last = player:GetAttribute("_OfferZone")
		local now = CrewService.GetZoneUnlocked(player)
		if last ~= now then
			player:SetAttribute("_OfferZone", now)
			if last ~= nil and CrewService.IsHost(player) then
				offers[player] = nil
				Remotes.Get("Notify"):FireClient(player, `New zone unlocked: {Config.Zones[now].Name}!`, "good")
				OrderService.Broadcast(player)
			end
		end
	end)

	task.spawn(function()
		while true do
			task.wait(0.5)
			checkDeadlines()
		end
	end)
end

return OrderService
