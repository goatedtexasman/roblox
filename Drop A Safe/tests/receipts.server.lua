--[[
	Made-up Robux receipts for vault boxes and 2x Luck: given once, never twice, and in the save.
	Run it twice, with a stop in between, to see that 2x Luck is still owned after a rejoin:
	  node tools/studio.js saved     then     node tools/studio.js run Server tests/receipts.server.lua
]]
local Debug = game.ServerStorage.Debug
local Vault = require(game.ReplicatedStorage.Shared.Config.Vault)
if Vault.Boxes[2].Id ~= 0 then return "SKIPPED: start it with \"saved\"" end
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. "  [" .. tostring(detail) .. "]")
end
local player = game.Players:GetPlayers()[1]
local id = game:GetService("HttpService"):GenerateGUID(false)
local function boost() return player:GetAttribute("CashBoost") end
local function send(purchase, product) return Debug:Invoke("Receipt", { PurchaseId = purchase, ProductId = product }) end

local before = boost()
check("a receipt is accepted", send(id, -2) == "PurchaseGranted", player:GetAttribute("Vault"))
check("it gives the reward", boost() > before + 300, boost() - before)
local after = boost()
check("the same receipt again is accepted", send(id, -2) == "PurchaseGranted", "")
check("but gives nothing more", boost() <= after, boost() - after)
check("an unknown product is not taken", send(id .. "x", 12345) == "NotProcessedYet", "")

-- 2x Luck, a product that is kept
local LUCK = -201 -- PassService's StandIn
local function luck() return player:GetAttribute("Pass_Luck") end
local function waitForLuck(state)
	local stop = os.clock() + 10
	while luck() ~= state and os.clock() < stop do task.wait(0.1) end
	return luck() == state
end
if player:GetAttribute("Kept_Luck") then
	check("RUN 2: 2x Luck still owned after a rejoin", waitForLuck("Owned"), luck())
else
	check("RUN 1: 2x Luck is for sale", waitForLuck("ForSale"), luck())
	check("paying gives it", send(id .. "l", LUCK) == "PurchaseGranted" and waitForLuck("Owned"), luck())
end
after = boost()
check("paying for it twice gives 2x cash instead", send(id .. "m", LUCK) == "PurchaseGranted" and boost() > after + 1700, boost() - after)
return table.concat(results, "\n")
