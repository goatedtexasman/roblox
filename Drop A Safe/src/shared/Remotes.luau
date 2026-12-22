--[[
	Every RemoteEvent in the game.
	Client to server: DropSafe(), BuyUpgrade(id), Rebirth()
	Server to client: Toast(text, color?)
	                  Smashed({ Position, SafeId, Fall, Luck, LootId?, OwnerId?, Wrecked = {Vector3} })
	                  Bonked(velocity, seconds)
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local NAMES = { "DropSafe", "BuyUpgrade", "Rebirth", "Toast", "Smashed", "Bonked" }
local Remotes = {}

local folder
if RunService:IsServer() then
	folder = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder")
	folder.Name = "Remotes"
	for _, name in NAMES do
		if not folder:FindFirstChild(name) then
			local remote = Instance.new("RemoteEvent")
			remote.Name = name
			remote.Parent = folder
		end
	end
	folder.Parent = ReplicatedStorage
else
	folder = ReplicatedStorage:WaitForChild("Remotes")
end
for _, name in NAMES do
	Remotes[name] = folder:WaitForChild(name)
end

return Remotes
