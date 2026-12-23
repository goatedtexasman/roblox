-- The REBIRTH button in the corner of the upgrades page, and what happens on screen when it is done.
-- It wipes progress, so it takes two presses.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Banner = require(script.Parent.Parent.UI.Banner)
local Theme = require(script.Parent.Parent.UI.Theme)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local RebirthSign = {}
local player = Players.LocalPlayer
local BONUS = Upgrades.Rebirth.IncomeBonus * 100

function RebirthSign.New(parent, board)
	-- Active, so a press here never drags the tree behind it
	local frame = Theme.New("Frame", { Name = "Rebirth", Parent = parent, Active = true, ZIndex = 3, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0, AnchorPoint = Vector2.new(1, 0) }, { Theme.Corner() })
	local button = Theme.Button({ Name = "Button", Parent = frame })
	local line = Theme.Text({ Name = "Line", Parent = frame, TextWrapped = true, TextXAlignment = Enum.TextXAlignment.Center })
	local sign = {}
	local confirmUntil = 0

	local function price()
		return Upgrades.Rebirth.Cost(player:GetAttribute("Rebirths") or 0)
	end
	local function affordable()
		return (player:GetAttribute("Cash") or 0) >= price()
	end

	function sign.Refresh()
		local confirming = os.clock() < confirmUntil
		local can = affordable()
		button.Text = if confirming then "YES, REBIRTH" else "REBIRTH " .. Format.Cash(price())
		button.BackgroundColor3 = if not can then Theme.Off elseif confirming then Theme.Red else Theme.Gold
		button.TextColor3 = if can then Theme.Ink else Theme.Muted
		line.Text = if confirming then "You lose everything but abilities. Sure?" else string.format("+%d%% income forever\nYou keep abilities", BONUS)
		line.TextColor3 = if confirming then Theme.Red else Theme.Muted
	end

	function sign.Layout(small)
		local width, height, words = if small then 128 else 214, if small then 30 else 44, if small then 30 else 44
		local edge = if small then 4 else 8
		frame.Position, frame.Size = UDim2.new(1, -edge, 0, edge), UDim2.fromOffset(width, height + words + 6)
		button.Size, button.TextSize = UDim2.new(1, 0, 0, height), if small then 18 else 28
		line.Position, line.Size, line.TextSize = UDim2.fromOffset(4, height + 3), UDim2.new(1, -8, 0, words), if small then 12 else 17
	end

	button.Activated:Connect(function()
		if not affordable() then
			return
		end
		if os.clock() < confirmUntil then
			confirmUntil = 0
			Remotes.Rebirth:FireServer()
		else
			confirmUntil = os.clock() + 4
			task.delay(4.1, sign.Refresh)
		end
		sign.Refresh()
	end)

	local rebirths = player:GetAttribute("Rebirths")
	player:GetAttributeChangedSignal("Rebirths"):Connect(function()
		local before = rebirths
		rebirths = player:GetAttribute("Rebirths")
		if before and rebirths and rebirths > before then
			board.Close()
			Banner.Vault("REBIRTH", 2, string.format("+%d%% income forever", rebirths * BONUS))
			CameraFx.Fov(18)
			Sounds.Cue("Rebirth")
		end
		sign.Refresh()
	end)
	sign.Refresh()
	return sign
end

return RebirthSign
