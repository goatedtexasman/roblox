--[[
	Perks for Roblox Plus and Premium members: who has them, the daily free safe, and the gold name
	over their head. More cash is in PlotService and the shiny safes are in SafeService.
	Nothing about the membership is saved, because it can end. PlusDay is the last day they claimed.
]]
local MarketplaceService = game:GetService("MarketplaceService")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Plus)
local Plus = require(Shared.Util.Plus)
local Fonts = require(Shared.Util.Fonts)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)
local DataService = require(script.Parent.DataService)
local PassService = require(script.Parent.PassService)
local SafeService = require(script.Parent.SafeService)
local VaultService = require(script.Parent.VaultService)

local PlusService = {}
local pretend = setmetatable({}, { __mode = "k" }) -- Studio only
local GOLD = Color3.fromRGB(255, 205, 60)
local RED = Color3.fromRGB(255, 110, 110)

local function check(player)
	local has = player.HasRobloxSubscription or player.MembershipType == Enum.MembershipType.Premium
	if pretend[player] ~= nil then
		has = pretend[player]
	end
	local before = player:GetAttribute("Plus")
	player:SetAttribute("Plus", has)
	if has and before == false then
		Remotes.Toast:FireClient(player, "Plus perks are on", GOLD)
	end
end

-- Roblox's own name tag can't change colour, so members get one that looks like it
local function nameTag(player)
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not (head and humanoid) then
		return
	end
	local old = head:FindFirstChild("PlusName")
	if old then
		old:Destroy()
	end
	humanoid.DisplayDistanceType = if Plus.Has(player) then Enum.HumanoidDisplayDistanceType.None else Enum.HumanoidDisplayDistanceType.Viewer
	if not Plus.Has(player) then
		return
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "PlusName"
	gui.Size = UDim2.fromOffset(200, 24)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 1.9, 0)
	gui.MaxDistance = 100
	gui.PlayerToHideFrom = player
	gui.Adornee = head
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.FontFace = Fonts.Title
	text.TextSize = 20
	text.Text = player.DisplayName
	text.TextColor3 = GOLD
	text.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2
	stroke.Parent = text
	gui.Parent = head
end

function PlusService.Claim(player)
	if not DataService.Get(player) or not Plus.CanClaim(player) then
		return
	end
	local swap = player:GetAttribute("PlusSafe")
	if swap == nil then
		return -- Roblox has not said yet which one this player may have
	end
	if swap == false then
		DataService.Set(player, "PlusDay", Plus.Today())
		VaultService.AddBoost(player, Config.SwapBoost)
		return
	end
	local tier = Plus.DailySafe(player)
	if CarryService.Get(player) or not SafeService.Give(player, tier) then
		Remotes.Toast:FireClient(player, "Hands full", RED)
		Remotes.Sound:FireClient(player, "Error")
		return
	end
	DataService.Set(player, "PlusDay", Plus.Today())
	Remotes.Toast:FireClient(player, "Free " .. tier.Name .. ". Next one tomorrow", GOLD)
end

-- Studio only
function PlusService.Pretend(player, has)
	if RunService:IsStudio() then
		pretend[player] = has
		check(player)
	end
end

function PlusService.PlayerAdded(player)
	check(player)
	for _, property in { "HasRobloxSubscription", "MembershipType" } do
		player:GetPropertyChangedSignal(property):Connect(function()
			check(player)
		end)
	end
	local function spawned(character)
		character:WaitForChild("Head", 10)
		character:WaitForChild("Humanoid", 10)
		nameTag(player)
	end
	player.CharacterAdded:Connect(spawned)
	player:GetAttributeChangedSignal("Plus"):Connect(function()
		nameTag(player)
	end)
	if player.Character then
		task.spawn(spawned, player.Character)
	end
	task.spawn(function()
		local allowed
		while player.Parent and allowed == nil do
			allowed = PassService.OddsAllowed(player)
			if allowed == nil then
				task.wait(5)
			end
		end
		player:SetAttribute("PlusSafe", allowed)
	end)
end

function PlusService.Init()
	Remotes.ClaimPlus.OnServerEvent:Connect(PlusService.Claim)
	-- Perks start when Roblox changes the player's membership, never from the window closing
	Remotes.GetPlus.OnServerEvent:Connect(function(player)
		if not Plus.Has(player) then
			local ok, problem = pcall(function()
				MarketplaceService:PromptRobloxSubscriptionPurchase(player)
			end)
			if not ok then
				warn("[PlusService] Could not open the Plus window", problem)
			end
		end
	end)
end

return PlusService
