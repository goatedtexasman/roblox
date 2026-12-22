-- The one place that finds (or builds) Workspace.Map. Every service gets the map from here.
local World = require(game:GetService("ReplicatedStorage").Shared.Config.World)
local MapBuilder = require(script.Parent.MapBuilder)

local existing = workspace:FindFirstChild("Map")
if existing and existing:GetAttribute("Version") ~= World.Version then
	warn("[Map] The saved map is an older version, rebuilding it")
	existing:Destroy()
	existing = nil
end
local map = existing or MapBuilder.Build()
map.Parent = workspace

for _, name in { "GroundLoot", "ActiveSafes" } do
	if not workspace:FindFirstChild(name) then
		local f = Instance.new("Folder")
		f.Name = name
		f.Parent = workspace
	end
end

return map
