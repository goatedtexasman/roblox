--[[
	Made-up Robux receipts for vault boxes: given once, never twice, and in the save.
	Needs saving, and vault boxes without ids:
	  node tools/studio.js saved     then     node tools/studio.js run Server tests/receipts.server.lua
]]
local Debug = game.ServerStorage.Debug
local Vault = require(game.ReplicatedStorage.Shared.Config.Vault)
if Vault.Boxes[2].Id ~= 0 then return "SKIPPED: the vault has real ids now" end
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
return table.concat(results, "\n")
