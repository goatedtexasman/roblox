-- Buying upgrades and rebirthing.
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local PerkConfig = require(Shared.Config.Perks)
local Perks = require(Shared.Util.Perks)
local Tree = require(Shared.Util.Tree)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CheckpointService = require(script.Parent.CheckpointService)
local PlotService = require(script.Parent.PlotService)
local CarryService = require(script.Parent.CarryService)
local LootService = require(script.Parent.LootService)
local SafeService = require(script.Parent.SafeService)

local UpgradeService = {}

function UpgradeService.Buy(player, id)
	if type(id) ~= "string" or not table.find(Upgrades.Order, id) then
		return
	end
	local data = DataService.Get(player)
	local upgrade = Upgrades[id]
	if not data then
		return
	end
	local function get(stat)
		return data[stat]
	end
	local node = Tree.NodeFor(id, get) -- nil once it is at its maximum
	if not node or Tree.State(node, get) ~= "Open" then
		return
	end
	if DataService.Spend(player, upgrade.Cost(data[id])) then
		DataService.Set(player, id, data[id] + 1)
		CheckpointService.Step(player, "Bought an upgrade")
		Remotes.Toast:FireClient(player, if upgrade.Ability then "New ability: " .. upgrade.Name else upgrade.Name .. " upgraded", Color3.fromRGB(120, 255, 130))
	else
		Remotes.Toast:FireClient(player, "Not enough cash", Color3.fromRGB(255, 110, 110))
		Remotes.Sound:FireClient(player, "Error")
	end
end

-- The floors "Keep Floors" gives, never taking one away
local function keepFloors(player, data)
	local floor = Upgrades.Lift.Start + data.PerkFloor
	if data.Lift < floor then
		DataService.Set(player, "Lift", floor)
	end
end

function UpgradeService.BuyPerk(player, id)
	if type(id) ~= "string" or not table.find(PerkConfig.Order, id) then
		return
	end
	local data = DataService.Get(player)
	local perk = PerkConfig[id]
	if not data or data[id] >= perk.Max or Perks.Points(player) < perk.Cost then
		return
	end
	DataService.Set(player, id, data[id] + 1)
	keepFloors(player, data)
	DataService.SaveNow(player)
end

function UpgradeService.Rebirth(player)
	local data = DataService.Get(player)
	if not data or not DataService.Spend(player, Upgrades.Rebirth.Cost(data.Rebirths)) then
		return
	end
	local held = CarryService.Get(player)
	if held and held.Stolen then
		CarryService.Drop(player) -- goes back to its owner
	elseif held then
		CarryService.Take(player).Model:Destroy()
	end
	LootService.ClearOwned(player)
	SafeService.ClearOwned(player)
	for _, id in Upgrades.Order do
		if not Upgrades[id].Ability then
			DataService.Set(player, id, Upgrades[id].Start)
		end
	end
	DataService.Set(player, "Cash", PerkConfig.PerkCash.Cash[data.PerkCash] or 0)
	DataService.Set(player, "Rebirths", data.Rebirths + 1)
	keepFloors(player, data)
	PlotService.Reset(player)
	Remotes.Toast:FireClient(player, "Everything earns more now", Color3.fromRGB(255, 220, 90))
end

function UpgradeService.Init()
	Remotes.BuyUpgrade.OnServerEvent:Connect(UpgradeService.Buy)
	Remotes.BuyPerk.OnServerEvent:Connect(UpgradeService.BuyPerk)
	Remotes.Rebirth.OnServerEvent:Connect(UpgradeService.Rebirth)
end

return UpgradeService
