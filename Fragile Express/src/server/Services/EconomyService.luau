--[[
	EconomyService
	Cash, Stars and the payout formula.

	Payout (design doc):
	  base pay x zone multiplier x result pay %   (Broken = flat 10%, no bonuses)
	  + 20% for a bullseye
	  + crew bonus: +10% per extra crew member, max +30%
	  x2 with the 2x Cash game pass (host's pass, GUESS)

	Who gets what (shared crew company, gtxm 2026-12-08):
	  host company wallet: the full payout
	  each guest: their own Stars + a 25% Paycheck into their own company
	  every crew member earns the result's Stars into their own profile
]]

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local DataService = require(script.Parent.DataService)
local CrewService = require(script.Parent.CrewService)

local EconomyService = {}

local doubleCash: { [Player]: boolean } = {}

function EconomyService.ResultFor(fraction: number): any
	for _, r in Config.DeliveryResults do
		if fraction >= r.MinFraction then
			return r
		end
	end
	return Config.DeliveryResults[#Config.DeliveryResults]
end

export type PayoutBreakdown = {
	Base: number,
	ZoneMultiplier: number,
	RarityMultiplier: number,
	ResultPay: number,
	Bullseye: boolean,
	CrewBonus: number,
	ComboLinks: number,
	ComboBonus: number,
	DoubleCash: boolean,
	Total: number,
}

-- Payout = base x zone x rarity x result %, then x (1 + bullseye + crew + combo bonuses), x2 for 2x Cash.
function EconomyService.ComputePayout(basePay: number, zone: number, resultPay: number, bullseye: boolean, crewSize: number, hasDouble: boolean, rarityPay: number?, comboLinks: number?): PayoutBreakdown
	local zoneMult = (Config.Zones[zone] and Config.Zones[zone].PayMultiplier) or 1
	local rarityMult = rarityPay or 1
	local amount = basePay * zoneMult * rarityMult * resultPay
	local bonus = 0
	-- Bonuses only on a real delivery; Broken's 10% comedy payout is flat.
	local delivered = resultPay > (Config.DeliveryResults[#Config.DeliveryResults].Pay or 0)
	if not delivered then
		bullseye = false
	end
	local crewBonus, links, comboBonus = 0, 0, 0
	if delivered then
		if bullseye then
			bonus += Config.DropZone.BullseyeBonus
		end
		crewBonus = math.min((crewSize - 1) * Config.Orders.CrewBonusPerMember, Config.Orders.CrewBonusMax)
		bonus += crewBonus
		-- A drop (Missed) or Broken ends the combo, so only a real delivery keeps it.
		links = math.clamp(comboLinks or 0, 0, Config.Catch.ComboMaxLinks)
		comboBonus = links * Config.Catch.ComboPerLink
		bonus += comboBonus
	end
	amount *= 1 + bonus
	if hasDouble then
		amount *= 2
	end
	return {
		Base = basePay,
		ZoneMultiplier = zoneMult,
		RarityMultiplier = rarityMult,
		ResultPay = resultPay,
		Bullseye = bullseye,
		CrewBonus = crewBonus,
		ComboLinks = links,
		ComboBonus = comboBonus,
		DoubleCash = hasDouble,
		Total = math.floor(amount + 0.5),
	}
end

-- Pays a finished delivery to a crew. Returns the breakdown plus what each
-- member got, for DeliveryResolved.
function EconomyService.PayCrew(host: Player, basePay: number, zone: number, result: any, bullseye: boolean, rarityPay: number?, comboLinks: number?)
	local members = CrewService.GetMembers(host)
	local breakdown = EconomyService.ComputePayout(basePay, zone, result.Pay, bullseye, #members, doubleCash[host] == true, rarityPay, comboLinks)
	local paid = {}
	for _, m in members do
		local cash = 0
		if m == host then
			cash = breakdown.Total
		else
			cash = math.floor(breakdown.Total * CrewService.PaycheckShare + 0.5)
		end
		DataService.Update(m, function(p)
			p.Cash += cash
			p.Stars += result.Stars
			if result.Name ~= "Broken" and result.Pay > 0 then
				p.Deliveries += 1
			end
		end)
		paid[tostring(m.UserId)] = { Cash = cash, Stars = result.Stars }
	end
	return breakdown, paid
end

function EconomyService.TrySpend(player: Player, amount: number): boolean
	local ok = false
	DataService.Update(player, function(p)
		if p.Cash >= amount then
			p.Cash -= amount
			ok = true
		end
	end)
	return ok
end

local function checkPass(player: Player)
	local id = Config.Economy.DoubleCashGamePassId
	if id == 0 then
		return
	end
	local ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, id)
	doubleCash[player] = ok and owns == true
	player:SetAttribute("HasDoubleCash", doubleCash[player])
end

function EconomyService.Init()
	Players.PlayerAdded:Connect(checkPass)
	for _, p in Players:GetPlayers() do
		task.spawn(checkPass, p)
	end
	Players.PlayerRemoving:Connect(function(p)
		doubleCash[p] = nil
	end)
	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, purchased)
		if purchased and passId == Config.Economy.DoubleCashGamePassId then
			doubleCash[player] = true
			player:SetAttribute("HasDoubleCash", true)
		end
	end)
end

return EconomyService
