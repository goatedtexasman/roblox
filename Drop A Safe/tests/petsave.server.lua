--[[
	Made-up Robux receipts for pets: given once, a second payment gives 2x cash instead, and the pet
	is still owned after a rejoin. Needs saving, so run it twice, with a stop in between:
	  node tools/studio.js saved     node tools/studio.js run Server tests/petsave.server.lua     node tools/studio.js stop
	It says which run it is. The first needs a test save that never had the raccoon.
]]
local Debug = game.ServerStorage.Debug
if not require(game.ReplicatedStorage.Shared.Util.TestMode) then return 'SKIPPED: start it with "saved"' end
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. "  [" .. tostring(detail) .. "]")
end
local player = game.Players:GetPlayers()[1]
local function get(name) return player:GetAttribute(name) end
local stop = os.clock() + 40
while not get("Plot") and os.clock() < stop do task.wait(0.2) end
local function send(purchase, product) return Debug:Invoke("Receipt", { PurchaseId = purchase, ProductId = product }) end
local id = game:GetService("HttpService"):GenerateGUID(false)
local RACCOON = -102 -- PetService's stand-in for the second pet

local again = get("Pet_Raccoon") == true
table.insert(results, if again then "RUN 2: bought in an earlier session" else "RUN 1: never bought")
if again then
	check("still owned after a rejoin, and out", get("Pet") == "Raccoon", get("Pet"))
else
	check("a receipt is accepted", send(id, RACCOON) == "PurchaseGranted", get("Pet_Raccoon"))
	check("the pet is owned and comes out", get("Pet_Raccoon") == true and get("Pet") == "Raccoon", get("Pet"))
	local boost = get("CashBoost")
	check("the same receipt again gives nothing", send(id, RACCOON) == "PurchaseGranted" and get("CashBoost") <= boost, get("CashBoost"))
end
local before = get("CashBoost")
check("paying twice gives 2x cash instead", send(id .. "b", RACCOON) == "PurchaseGranted" and get("CashBoost") > before + 1700, get("CashBoost") - before)
check("other pets are not owned", not get("Pet_Pig") and not get("Pet_Bulldog"), "")
return table.concat(results, "\n")
