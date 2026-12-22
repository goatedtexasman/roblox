-- Server entry point. Loads every service, then calls Init on all of them, then Start.
local Players = game:GetService("Players")
local Services = script.Parent.Services

require(game:GetService("ReplicatedStorage").Shared.Remotes) -- creates the RemoteEvents
require(script.Parent.World.Map) -- builds the map

local ORDER = {
	"DataService", "CharacterService", "CarryService", "StunService", "LootService", "PlotService",
	"PropService", "SafeService", "TowerService", "UpgradeService", "PanService", "EventService", "DebugService",
}

local loaded = {}
for _, name in ORDER do
	table.insert(loaded, require(Services[name]))
end
for _, service in loaded do
	if service.Init then
		service.Init()
	end
end

local function join(player)
	for _, service in loaded do
		if service.PlayerAdded then
			service.PlayerAdded(player)
		end
		if not player.Parent then
			return
		end
	end
end
Players.PlayerAdded:Connect(join)
for _, player in Players:GetPlayers() do
	task.spawn(join, player)
end
-- Reverse order, so DataService saves last
Players.PlayerRemoving:Connect(function(player)
	for i = #loaded, 1, -1 do
		if loaded[i].PlayerRemoving then
			loaded[i].PlayerRemoving(player)
		end
	end
end)

for _, service in loaded do
	if service.Start then
		task.spawn(service.Start)
	end
end
