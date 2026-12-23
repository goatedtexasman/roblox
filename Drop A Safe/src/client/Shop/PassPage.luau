-- The PASSES tab: one card per game pass this player can have, and Roblox Plus under them.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Passes)
local Passes = require(Shared.Util.Passes)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local OddsPage = require(script.Parent.OddsPage)
local PassModels = require(script.Parent.PassModels)
local PassPrice = require(script.Parent.PassPrice)
local PlusStrip = require(script.Parent.PlusStrip)

local PassPage = {}
local player = Players.LocalPlayer

function PassPage.New(parent, board)
	local page = {}
	local odds = OddsPage.New(parent, function() -- the only place luck can be bought
		board.Show(page)
	end)
	local frame = Theme.New("Frame", { Name = "Passes", Parent = parent, Visible = false, BackgroundTransparency = 1 })
	local row = Theme.New("Frame", { Name = "Cards", Parent = frame, BackgroundTransparency = 1 }, {
		Theme.New("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local cards = {}
	for i, id in Config.Order do
		local pass = Config[id]
		local card = Theme.New("Frame", { Name = id, Parent = row, LayoutOrder = i, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0, Size = UDim2.new(1 / 3, -6, 1, 0) }, { Theme.Corner() })
		local picture = Showcase.New({ Name = "Picture", Parent = card })
		Showcase.Set(picture, PassModels[id](), 0.3)
		local title = Theme.Text({ Name = "Title", Parent = card, FontFace = Theme.Font, Text = string.upper(pass.Name), TextXAlignment = Enum.TextXAlignment.Center })
		local line = Theme.Text({ Name = "Line", Parent = card, Text = pass.Line, TextColor3 = Theme.Muted, TextWrapped = true, TextXAlignment = Enum.TextXAlignment.Center, TextYAlignment = Enum.TextYAlignment.Top })
		local buy = Theme.Button({ Name = "Buy", Parent = card, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -10) })
		buy.Activated:Connect(function()
			if pass.ChangesOdds then
				board.Show(odds)
			else
				Remotes.BuyPass:FireServer(id)
			end
		end)
		cards[id] = { Frame = card, Picture = picture, Title = title, Line = line, Buy = buy }
	end

	page.Frame = frame
	board.Add(odds, page)
	local plus = PlusStrip.New(frame, function()
		board.Show(odds)
	end)

	function page.Layout(small)
		plus.Layout(small)
		row.Size = UDim2.new(1, 0, 1, if small then -52 else -78)
		local titleHeight, lineHeight, buyHeight = if small then 24 else 40, if small then 32 else 48, if small then 36 else 54
		for _, card in cards do
			local words = titleHeight + lineHeight + buyHeight + (if small then 16 else 26)
			card.Picture.Position, card.Picture.Size = UDim2.fromOffset(6, 6), UDim2.new(1, -12, 1, -words - 6)
			card.Title.Position, card.Title.Size, card.Title.TextSize = UDim2.new(0, 0, 1, -words), UDim2.new(1, 0, 0, titleHeight), if small then 23 else 40
			card.Line.Position, card.Line.Size, card.Line.TextSize = UDim2.new(0, 8, 1, titleHeight - words), UDim2.new(1, -16, 0, lineHeight), if small then 11 else 17
			card.Buy.Size, card.Buy.TextSize = UDim2.new(1, -20, 0, buyHeight), if small then 21 else 32
		end
	end

	function page.Refresh()
		plus.Refresh()
		for id, card in cards do
			local state = Passes.State(player, id)
			card.Frame.Visible = state ~= nil
			if state == "Owned" then
				-- Luck's owner can always look up what their odds are now
				card.Buy.Text = if Config[id].ChangesOdds then "ODDS" else "YOURS"
				card.Buy.BackgroundColor3 = if Config[id].ChangesOdds then Theme.Gold else Theme.Off
				card.Buy.TextColor3 = if Config[id].ChangesOdds then Theme.Ink else Theme.Muted
				card.Buy.Active = Config[id].ChangesOdds == true
			elseif state and frame.Visible then
				-- Green always buys. Luck opens its odds first, so it is gold
				card.Buy.BackgroundColor3, card.Buy.TextColor3, card.Buy.Active = if Config[id].ChangesOdds then Theme.Gold else Theme.Green, Theme.Ink, true
				task.spawn(function()
					local price = PassPrice.Text(id)
					if Passes.State(player, id) == "ForSale" then
						card.Buy.Text = if Config[id].ChangesOdds then "ODDS  " .. price else price
					end
				end)
			end
		end
	end

	-- For gamepads
	function page.First()
		for _, id in Config.Order do
			if cards[id].Frame.Visible then
				return cards[id].Buy
			end
		end
		return plus.Button
	end

	for _, id in Config.Order do
		player:GetAttributeChangedSignal(Passes.Attribute(id)):Connect(page.Refresh)
	end
	page.Refresh()
	return page
end

return PassPage
