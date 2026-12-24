-- Server entry point. Loads every service, then calls Init on all of them, then Start.
local Players = game:GetService("Players")
local Services = script.Parent.Services

require(game:GetService("ReplicatedStorage").Shared.Remotes) -- creates the RemoteEvents
require(script.Parent.World.Map) -- builds the map

-- DataService waits for the save to load. Everything after it only sees players who have their data.
local ORDER = {
	"CharacterService", "DataService", "PassService", "ProductService", "VaultService", "KeptService", "PlusService", "CodeService", "FriendService", "CarryService", "SprintService", "StunService", "LootService", "PlotService", "PetService",
	"PropService", "SafeService", "TowerService", "UpgradeService", "ZipService", "PanService", "EventService", "LeaderboardService", "DebugService",
	"CheckpointService", -- last, so it sees a leaving player before their hands are emptied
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

local joined = setmetatable({}, { __mode = "k" })
local function join(player)
	if joined[player] then
		return
	end
	joined[player] = true
	for _, service in loaded do
		-- A service returns false to stop the join
		if service.PlayerAdded and service.PlayerAdded(player) == false then
			return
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
-- Reverse order, so DataService saves last. An error in one service must not stop the save.
Players.PlayerRemoving:Connect(function(player)
	for i = #loaded, 1, -1 do
		if loaded[i].PlayerRemoving then
			local ok, err = pcall(loaded[i].PlayerRemoving, player)
			if not ok then
				warn("[Main] PlayerRemoving failed:", err)
			end
		end
	end
end)

for _, service in loaded do
	if service.Start then
		task.spawn(service.Start)
	end
end
