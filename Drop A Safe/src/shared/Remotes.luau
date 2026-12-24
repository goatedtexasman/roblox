--[[
	Every RemoteEvent in the game.
	Client to server: DropSafe(), BuyUpgrade(id), Rebirth(), BuyPass(id), OpenVault(), ChoosePan(id), GetPlus(), ClaimPlus(),
	                  Sprint(on), UseAbility(id), BuyPet(id), ChoosePet(id or ""), RedeemCode(text)
	Server to client: Toast(text, color?)
	                  Smashed({ Position, SafeId, Fall, Luck, LootId?, TwinId?, OwnerId?, Wrecked = {Vector3}, WreckCash (each),
	                            LootPosition, RevealAt? })  RevealAt is server time, nil when nobody owns the loot
	                  Bonked(velocity, seconds)
	                  RedeemCode(paid, words)  the answer to a promo code
	                  Sound(name, position?)  names are in client Effects/Sounds
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local NAMES = { "DropSafe", "BuyUpgrade", "BuyPerk", "Rebirth", "BuyPass", "OpenVault", "ChoosePan", "GetPlus", "ClaimPlus", "Sprint", "UseAbility", "BuyPet", "ChoosePet", "RedeemCode", "Toast", "Smashed", "Bonked", "Sound" }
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
