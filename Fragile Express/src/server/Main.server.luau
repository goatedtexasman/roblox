--[[
	Main (ServerScriptService.Server.Main) - the only server Script.
	Creates remotes, builds the dev map if needed, then starts services in
	dependency order.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = require(ReplicatedStorage.Shared.Remotes)
Remotes.Init()

local Services = script.Parent:WaitForChild("Services")

require(Services.DevMapBuilder).BuildIfEmpty()

local order = {
	"DataService",
	"CrewService",
	"EconomyService",
	"UpgradeService",
	"PackageService",
	"OrderService",
	"RagdollService",
	"LauncherSystem",
}

for _, name in order do
	local ok, err = pcall(function()
		require(Services[name]).Init()
	end)
	if not ok then
		warn(`[Main] {name} failed to start: {err}`)
	end
end

print("[Fragile Express] server ready")
