-- Roblox's invite window, and the small sign that offers it after a really good drop.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local SocialService = game:GetService("SocialService")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Friends)
local LootConfig = require(Shared.Config.Loot)
local Models = require(Shared.Util.Models)
local Reveal = require(Shared.Config.Reveal)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local Sign = require(script.Parent.Parent.UI.Sign)

local InviteController = {}
local player = Players.LocalPlayer
local AFTER_CUTSCENE = 0.5
local AFTER_SKIP = 4 -- skipping shows the loot on a safe door instead (RevealController), in the same spot
local SHOWN_SECONDS = 10
local screen, current
local lastAsked = -math.huge

-- May this player invite people? Waits for Roblox. Always yes in Studio, so it can be seen there.
function InviteController.Allowed()
	if RunService:IsStudio() then
		return true
	end
	local ok, allowed = pcall(function()
		return SocialService:CanSendGameInviteAsync(player)
	end)
	return ok and allowed
end

function InviteController.Prompt()
	local ok, problem = pcall(function()
		SocialService:PromptGameInvite(player)
	end)
	if not ok then
		warn("[InviteController] Could not open the invite window:", problem)
	end
end

local function close(sign)
	if current == sign then
		current = nil
		sign:Destroy()
	end
end

-- A sign with the loot on it
function InviteController.Offer(item)
	if current then
		close(current)
	end
	local small = Layout.Small
	local height = if small then 58 else 92
	local rest = UDim2.new(0.5, 0, 0, if small then 46 else 84)
	local sign = Sign.Board({ Name = "Offer", Parent = screen, Active = true, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, -height - 60), Size = UDim2.fromOffset(if small then 330 else 520, height) }, if small then 3 else 5)
	current = sign
	local picture = Showcase.New({ Name = "Loot", Parent = sign, Position = UDim2.fromOffset(4, 4), Size = UDim2.new(0, height - 8, 1, -8) })
	Showcase.Set(picture, Models.Loot(item))
	local paid = (player:GetAttribute("Friends") or 0) >= Config.Max
	local words = UDim2.new(1, -height - (if small then 138 else 204), 0, if small then 26 else 40)
	Theme.Text({ Name = "Title", Parent = sign, FontFace = Theme.Font, Text = "SHOW A FRIEND", TextColor3 = Theme.Gold, TextSize = if small then 20 else 34, Position = UDim2.fromOffset(height, if small then 5 else 10), Size = words })
	Theme.Text({
		Name = "Line", Parent = sign, Text = if paid then "Invite someone to see it" else Config.Boost .. " min of 2x cash per new friend", TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top,
		TextSize = if small then 11 else 17, Position = UDim2.fromOffset(height, if small then 29 else 50), Size = words,
	})
	local invite = Theme.Button({
		Name = "Invite", Parent = sign, Text = "INVITE", TextSize = if small then 20 else 30, AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, if small then -38 else -56, 0.5, 0), Size = if small then UDim2.fromOffset(92, 36) else UDim2.fromOffset(136, 52),
	})
	local no = Theme.New("TextButton", {
		Name = "Close", Parent = sign, Text = "X", FontFace = Theme.Font, TextSize = if small then 16 else 22, TextColor3 = Theme.Gold, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0,
		AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -6, 0.5, 0), Size = if small then UDim2.fromOffset(26, 36) else UDim2.fromOffset(40, 52),
	}, { Theme.Corner() })
	invite.Activated:Connect(function()
		close(sign)
		InviteController.Prompt()
	end)
	no.Activated:Connect(function()
		close(sign)
	end)
	TweenService:Create(sign, TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = rest }):Play()
	task.delay(SHOWN_SECONDS, close, sign)
end

local function onSmashed(info)
	local item = info.LootId and LootConfig.ById[info.LootId]
	if info.OwnerId ~= player.UserId or not item or Reveal.Rank(item.Rarity) < Config.AskRank or os.clock() - lastAsked < Config.AskEvery then
		return
	end
	lastAsked = os.clock()
	if not InviteController.Allowed() then
		return
	end
	-- The cutscene ends a moment after the reveal, or earlier if it was skipped
	local revealAt = info.RevealAt or 0
	while player:GetAttribute("Cutscene") do
		task.wait(0.1)
	end
	local watched = workspace:GetServerTimeNow() > revealAt
	task.wait(if watched then AFTER_CUTSCENE else AFTER_SKIP)
	while player:GetAttribute("Cutscene") do -- they already dropped another one
		task.wait(0.5)
	end
	InviteController.Offer(item)
end

function InviteController.Start()
	screen = Theme.Screen("Invite", 4) -- under the shop
	Remotes.Smashed.OnClientEvent:Connect(onSmashed)
end

return InviteController
