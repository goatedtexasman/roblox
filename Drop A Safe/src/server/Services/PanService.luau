-- The Frying Pan everyone spawns with. Bonk a thief to make them drop what they stole.
-- A VIP's is gold. It hits just the same.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Passes = require(Shared.Util.Passes)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)
local StunService = require(script.Parent.StunService)

local PanService = {}
local IRON = Color3.fromRGB(70, 72, 80)
local GOLD = Color3.fromRGB(255, 195, 45)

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
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.4, 0.4, 2.4)
	handle.Color = Color3.fromRGB(40, 40, 45)
	handle.CanCollide = false
	handle.Massless = true
	handle.Parent = tool
	local pan = Instance.new("Part")
	pan.Shape = Enum.PartType.Cylinder
	pan.Size = Vector3.new(0.4, 2.4, 2.4)
	pan.Name = "Pan"
	pan.Color = if Passes.Has(player, "Vip") then GOLD else IRON
	pan.Material = Enum.Material.Metal
	pan.CanCollide = false
	pan.Massless = true
	pan.CFrame = handle.CFrame * CFrame.new(0, 0, -2.2) * CFrame.Angles(0, 0, math.rad(90))
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1 = handle, pan
	weld.Parent = pan
	pan.Parent = tool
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
	-- Bought just now: colour the one they are holding or carrying
	player:GetAttributeChangedSignal(Passes.Attribute("Vip")):Connect(function()
		for _, holder in { player.Character, player:FindFirstChild("Backpack") } do
			local tool = holder and holder:FindFirstChild("Frying Pan")
			if tool then
				tool.Pan.Color = if Passes.Has(player, "Vip") then GOLD else IRON
			end
		end
	end)
	player.CharacterAdded:Connect(function()
		givePan(player)
	end)
	if player.Character then
		givePan(player)
	end
end

return PanService
