--[[
	The vault: opening boxes, the timed 2x cash they give, and choosing a pan.
	Saved: Vault = boxes open so far, CashBoost = seconds of 2x cash left, Pan = chosen look, "" for the usual one.
]]
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Vault = require(Shared.Config.Vault)
local Pans = require(Shared.Config.Pans)
local VaultState = require(Shared.Util.VaultState)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local ProductService = require(script.Parent.ProductService)

local VaultService = {}
local GOLD = Color3.fromRGB(255, 220, 90)

-- Timed 2x cash
function VaultService.AddBoost(player, minutes)
	DataService.Set(player, "CashBoost", DataService.Get(player).CashBoost + minutes * 60)
	Remotes.Toast:FireClient(player, "2x cash for " .. minutes .. " more minutes", GOLD)
end

local function give(player, box)
	if box.Boost then
		VaultService.AddBoost(player, box.Boost)
	else
		DataService.Set(player, "Pan", box.Pan)
		Remotes.Toast:FireClient(player, Pans[box.Pan].Name .. " is yours", GOLD)
	end
end

-- Box n was paid for (or free). Gives it, and any before it that are somehow still shut.
local function opened(player, n)
	local data = DataService.Get(player)
	if not data then
		return false
	end
	if data.Vault >= n then -- paid for twice
		VaultService.AddBoost(player, Vault.Boxes[n].Boost or Vault.SpareBoost)
		return true
	end
	for i = data.Vault + 1, n do
		give(player, Vault.Boxes[i])
	end
	DataService.Set(player, "Vault", n)
	return true
end

function VaultService.Open(player)
	local data = DataService.Get(player)
	if not data or not VaultState.Ready() then
		return
	end
	local n = data.Vault + 1
	local box = Vault.Boxes[n]
	if not box then
		return
	end
	if box.Price == 0 or box.Id == 0 then -- Ready() only allows a missing id in Studio
		opened(player, n)
	else
		MarketplaceService:PromptProductPurchase(player, box.Id)
	end
end

function VaultService.ChoosePan(player, id)
	if type(id) == "string" and DataService.Get(player) and (id == "" or VaultState.HasPan(player, id)) then
		DataService.Set(player, "Pan", id)
	end
end

function VaultService.Init()
	for n, box in Vault.Boxes do
		-- Without an id: a stand-in number, so tests can send a made-up receipt
		local id = if (box.Id or 0) ~= 0 then box.Id elseif RunService:IsStudio() then -n else nil
		if id and box.Price > 0 then
			ProductService.Register(id, function(player)
				return opened(player, n)
			end)
		end
	end
	Remotes.OpenVault.OnServerEvent:Connect(VaultService.Open)
	Remotes.ChoosePan.OnServerEvent:Connect(VaultService.ChoosePan)
end

function VaultService.Start()
	while true do
		local passed = task.wait(1)
		for _, player in Players:GetPlayers() do
			local data = DataService.Get(player)
			if data and data.CashBoost > 0 then
				DataService.Set(player, "CashBoost", math.max(0, data.CashBoost - passed))
			end
		end
	end
end

return VaultService
