-- The Frying Pan everyone spawns with. Bonk a thief to make them drop what they stole.
-- Looks come from Util/VaultState and Config/Pans. They all hit the same.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Pan = require(Shared.Util.Pan)
local Passes = require(Shared.Util.Passes)
local VaultState = require(Shared.Util.VaultState)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)
local StunService = require(script.Parent.StunService)

local PanService = {}

local function swing(player, tool)
	local character = player.Character
	local root = character and tool.Parent == character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not root or not humanoid or humanoid.Health <= 0 or CarryService.Get(player) or CarryService.IsBlocked(player) then
		return
	end
	tool:SetAttribute("Swings", (tool:GetAttribute("Swings") or 0) + 1) -- other clients move the arm
	Remotes.Sound:FireAllClients("PanSwing", root.Position)
	for _, other in Players:GetPlayers() do
		local target = other ~= player and other.Character and other.Character:FindFirstChild("HumanoidRootPart")
		if target then
			local offset = target.Position - root.Position
			if offset.Magnitude < Game.PanRange and (offset.Magnitude < 3 or offset.Unit:Dot(root.CFrame.LookVector) > 0.2) then
				if StunService.Bonk(other, root.CFrame.LookVector * 50 + Vector3.new(0, 30, 0), false) then
					Remotes.Sound:FireAllClients("PanHit", target.Position)
				end
			end
		end
	end
end

local function givePan(player)
	local tool = Instance.new("Tool")
	tool.Name = "Frying Pan"
	tool.CanBeDropped = false
	tool.Grip = CFrame.new(0, 0, 0.8) * CFrame.Angles(math.rad(-90), 0, 0) -- held by the end, pan up
	Pan.Build(tool, VaultState.Pan(player))
	local ready = 0
	tool.Activated:Connect(function()
		if os.clock() >= ready then
			ready = os.clock() + Game.PanCooldown
			swing(player, tool)
		end
	end)
	tool.Parent = player:WaitForChild("Backpack", 10)
end

function PanService.PlayerAdded(player)
	-- A new look: swap the parts of the pan they have
	local shown = VaultState.Pan(player)
	local function restyle()
		if VaultState.Pan(player) == shown then
			return
		end
		shown = VaultState.Pan(player)
		for _, holder in { player.Character, player:FindFirstChild("Backpack") } do
			local tool = holder and holder:FindFirstChild("Frying Pan")
			if tool then
				local held = tool.Parent == player.Character
				tool:Destroy()
				givePan(player)
				local humanoid = held and player.Character:FindFirstChildOfClass("Humanoid")
				local new = player.Backpack:FindFirstChild("Frying Pan")
				if humanoid and new then
					humanoid:EquipTool(new)
				end
			end
		end
	end
	for _, attribute in { Passes.Attribute("Vip"), "Pan", "Vault" } do
		player:GetAttributeChangedSignal(attribute):Connect(restyle)
	end
	player.CharacterAdded:Connect(function()
		givePan(player)
	end)
	if player.Character then
		givePan(player)
	end
end

return PanService
