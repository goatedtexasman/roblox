--[[
	Main (ServerScriptService.Server.Main) - the only server Script.
	Creates remotes, builds the greybox map if needed, then starts services in
	dependency order.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = require(ReplicatedStorage.Shared.Remotes)
Remotes.Init()

local Services = script.Parent:WaitForChild("Services")

local built, buildErr = pcall(function()
	require(Services.MapBuilder).BuildIfEmpty()
end)
if not built then
	warn("[Main] MapBuilder failed:", buildErr)
end

local order = {
	"DataService",
	"CrewService",
	"ZoneService",
	"EconomyService",
	"UpgradeService",
	"PackageService",
	"OrderService",
	"RagdollService",
	"ComboTracker",
	"LauncherSystem",
	"OnboardingFlow",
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
