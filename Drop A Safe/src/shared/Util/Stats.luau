--[[
	What a player's upgrades, and anything else that boosts them, add up to. The only place these
	are worked out, so game passes and pets add their part here too.
	Reads nothing but player attributes, so the server and the client get the same numbers.
]]
local Config = script.Parent.Parent.Config
local Game = require(Config.Game)
local Upgrades = require(Config.Upgrades)
local Passes = require(script.Parent.Passes)
local Perks = require(script.Parent.Perks)
local Pets = require(script.Parent.Pets)
local Plus = require(script.Parent.Plus)

local Stats = {}

local function level(player, stat)
	return player:GetAttribute(stat) or Upgrades[stat].Start
end

function Stats.IncomeMultiplier(player)
	local rebirths = 1 + (player:GetAttribute("Rebirths") or 0) * Upgrades.Rebirth.IncomeBonus
	return rebirths * (1 + level(player, "Payday") * Upgrades.Payday.Each) * (1 + Perks.Bonus(player, "PerkMoney")) * Passes.Multiplier(player, "Cash") * Plus.IncomeMultiplier(player)
end

-- Cash per second from loot that earns this much before any boost. A pet adds its share last
function Stats.Income(player, total)
	local income = total * Stats.IncomeMultiplier(player)
	return income + math.max(income * Pets.Boost(player, "Income"), Pets.Boost(player, "IncomeLeast"))
end

-- Luck of a safe in this player's hands, before the fall and Lucky Minute multiply it.
-- options.NoPass leaves out the 2x Luck pass, for the page that compares the odds with and without.
function Stats.SafeLuck(player, luck, options)
	local pass = if options and options.NoPass then 1 else Passes.Multiplier(player, "Luck")
	return luck * (1 + level(player, "Luck") * Upgrades.Luck.Each) * (1 + Perks.Bonus(player, "PerkLuck")) * pass
end

-- 0 to 1: how far hauling speed is from SafeSpeedMin to SafeSpeedMax
function Stats.HaulShare(player)
	return math.min(level(player, "Strength") / Upgrades.Strength.Max, 1)
end

-- Share of walking speed while carrying loot that is yours
function Stats.LootSpeed(player)
	return Game.LootSpeed * (1 + Pets.Boost(player, "LootSpeed"))
end

-- Seconds of sprinting in a full meter
function Stats.StaminaSeconds(player)
	return Game.StaminaSeconds + level(player, "Stamina") * Upgrades.Stamina.Each
end

-- Studs per second right now, from what the player carries and whether they sprint
function Stats.Speed(player)
	local factor = 1
	local carrying = player:GetAttribute("Carrying")
	if carrying == "Safe" then
		factor = Game.SafeSpeedMin + (Game.SafeSpeedMax - Game.SafeSpeedMin) * Stats.HaulShare(player)
		factor *= 1 + Pets.Boost(player, "HaulSpeed")
	elseif carrying then
		factor = if player:GetAttribute("CarryStolen") then Game.StolenSpeed else Stats.LootSpeed(player)
	else
		factor = 1 + Pets.Boost(player, "EmptySpeed")
	end
	if player:GetAttribute("Sprinting") then
		factor *= Game.SprintSpeed
	end
	factor *= (1 + level(player, "Shoes") * Upgrades.Shoes.Each) * (1 + Perks.Bonus(player, "PerkSpeed"))
	return math.min(Game.WalkSpeed * factor, Game.TopSpeed)
end

--[[
	The sprint meter. The server sets StaminaLeft (seconds) and StaminaAt (server time) whenever
	Sprinting changes; in between, both sides work out the current amount here.
]]
function Stats.StaminaNow(player, now)
	local full = Stats.StaminaSeconds(player)
	local left = player:GetAttribute("StaminaLeft") or full
	local passed = math.max(now - (player:GetAttribute("StaminaAt") or now), 0)
	return math.clamp(left + (if player:GetAttribute("Sprinting") then -passed else passed * Game.StaminaRefill), 0, full)
end

return Stats
