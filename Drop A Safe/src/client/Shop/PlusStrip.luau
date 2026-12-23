-- The Roblox Plus strip under the pass cards: what members get, the button to join, and for members
-- the daily safe. The safe's odds are one press away, as Roblox requires.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Plus)
local Plus = require(Shared.Util.Plus)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)

local PlusStrip = {}
local player = Players.LocalPlayer

-- Returns { Frame, Button, Layout(small), Refresh() }
function PlusStrip.New(parent, showOdds)
	local frame = Theme.New("Frame", { Name = "Plus", Parent = parent, AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Corner() })
	local title = Theme.Text({ Name = "Title", Parent = frame, FontFace = Theme.Font, Text = "ROBLOX PLUS", TextColor3 = Theme.Gold })
	local line = Theme.Text({ Name = "Line", Parent = frame, TextColor3 = Theme.White, TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top })
	local odds = Theme.New("TextButton", {
		Name = "Odds", Parent = frame, Text = "ODDS", FontFace = Theme.Font, TextColor3 = Theme.White, BackgroundColor3 = Theme.Steel, BorderSizePixel = 0, AnchorPoint = Vector2.new(1, 0.5),
	}, { Theme.Corner() })
	local button = Theme.Button({ Name = "Go", Parent = frame, AnchorPoint = Vector2.new(1, 0.5) })
	local strip = { Frame = frame, Button = button }

	odds.Activated:Connect(showOdds)
	button.Activated:Connect(function()
		if not Plus.Has(player) then
			Remotes.GetPlus:FireServer()
		elseif Plus.CanClaim(player) then
			Remotes.ClaimPlus:FireServer()
		end
	end)

	function strip.Layout(small)
		local wide, oddsWide, tall = if small then 104 else 160, if small then 46 else 66, if small then 34 else 46
		frame.Size = UDim2.new(1, -8, 0, if small then 46 else 70)
		button.Size, button.Position, button.TextSize = UDim2.fromOffset(wide, tall), UDim2.new(1, -8, 0.5, 0), if small then 14 else 21
		odds.Size, odds.Position, odds.TextSize = UDim2.fromOffset(oddsWide, tall - 8), UDim2.new(1, -wide - 14, 0.5, 0), if small then 13 else 18
		local words = UDim2.new(1, -wide - oddsWide - 30, 0, if small then 16 else 26)
		title.Position, title.Size, title.TextSize = UDim2.fromOffset(10, if small then 3 else 6), words, if small then 15 else 24
		line.Position, line.Size, line.TextSize = UDim2.fromOffset(10, if small then 19 else 32), words + UDim2.fromOffset(0, if small then 8 else 8), if small then 10 else 14
	end

	function strip.Refresh()
		local member, claim, safe = Plus.Has(player), Plus.CanClaim(player), player:GetAttribute("PlusSafe")
		local daily = if safe == false then Config.SwapBoost .. " min of 2x cash a day" else "a free safe a day"
		line.Text = string.format("+%d%% base cash, %s, gold name, shiny safes", math.round((Config.IncomeMultiplier - 1) * 100), daily)
		odds.Visible = safe == true
		button.Text = if not member then "GET PLUS" elseif not claim then "TOMORROW" elseif safe == false then "2X CASH" else "FREE SAFE"
		local live = not member or claim
		button.Active = live
		button.BackgroundColor3, button.TextColor3 = if live then Theme.Green else Theme.Off, if live then Theme.Ink else Theme.Muted
	end
	for _, attribute in { "Plus", "PlusDay", "PlusSafe" } do
		player:GetAttributeChangedSignal(attribute):Connect(strip.Refresh)
	end
	strip.Refresh()
	return strip
end

return PlusStrip
