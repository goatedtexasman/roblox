-- The PETS side of the shop: one card per pet. Buy it once, then bring it out or send it home.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Pets)
local Pets = require(Shared.Util.Pets)
local Models = require(Shared.Util.Models)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local PassPrice = require(script.Parent.PassPrice)

local PetsPage = {}
local player = Players.LocalPlayer

local function state(id)
	return Pets.State(player, id)
end

function PetsPage.New(parent)
	local frame = Theme.New("Frame", { Name = "Pets", Parent = parent, Visible = false, BackgroundTransparency = 1 })
	local yard = Theme.New("Frame", { Name = "Cards", Parent = frame, BackgroundTransparency = 1 })
	-- People need to know this before they pay for a second one
	local rule = Theme.Text({ Name = "Rule", Parent = frame, Text = "One pet follows you at a time. Only that pet's boost works.", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), TextXAlignment = Enum.TextXAlignment.Center })
	local grid = Theme.New("UIGridLayout", { Parent = yard, SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center })
	local cards = {}
	for i, id in Config.Order do
		local pet = Config[id]
		local card = Theme.New("Frame", { Name = id, Parent = yard, LayoutOrder = i, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Corner() })
		local ring = Theme.New("UIStroke", { Parent = card, Enabled = false, Thickness = 3, Color = Theme.Gold, ApplyStrokeMode = Enum.ApplyStrokeMode.Border })
		local picture = Showcase.New({ Name = "Picture", Parent = card })
		Showcase.Set(picture, Models.Pet(id))
		-- The boost sits right under the name, however many rows the name takes
		local words = Theme.New("Frame", { Name = "Words", Parent = card, BackgroundTransparency = 1 }, {
			Theme.New("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
		})
		local title = Theme.Text({ Name = "Title", Parent = words, LayoutOrder = 1, FontFace = Theme.Font, Text = string.upper(pet.Name), TextWrapped = true, AutomaticSize = Enum.AutomaticSize.Y, Size = UDim2.fromScale(1, 0) })
		local big = Theme.Text({ Name = "Big", Parent = words, LayoutOrder = 2, FontFace = Theme.Font, Text = pet.Big, TextColor3 = Theme.Gold, AutomaticSize = Enum.AutomaticSize.Y, Size = UDim2.fromScale(1, 0) })
		local line = Theme.Text({ Name = "Line", Parent = words, LayoutOrder = 3, Text = pet.Line, TextWrapped = true, AutomaticSize = Enum.AutomaticSize.Y, Size = UDim2.fromScale(1, 0) })
		local buy = Theme.Button({ Name = "Buy", Parent = card, Text = "BUY" })
		buy.Activated:Connect(function()
			if state(id) == "ForSale" then
				Remotes.BuyPet:FireServer(id)
			elseif state(id) == "Owned" then
				Remotes.ChoosePet:FireServer(if player:GetAttribute("Pet") == id then "" else id)
			end
		end)
		cards[id] = { Frame = card, Picture = picture, Words = words, Title = title, Big = big, Ring = ring, Line = line, Buy = buy }
	end

	local page = { Frame = frame }

	-- Hidden until at least one pet is for sale
	function page.Ready()
		for _, id in Config.Order do
			if state(id) then
				return true
			end
		end
		return false
	end

	-- Two by two, the pet on the left of its card
	function page.Layout(small)
		grid.CellPadding = UDim2.fromOffset(8, 8)
		grid.CellSize = UDim2.new(0.5, -4, 0.5, -4)
		local ruleHeight = if small then 20 else 36
		yard.Size = UDim2.new(1, 0, 1, -ruleHeight)
		rule.Size, rule.TextSize = UDim2.new(1, 0, 0, ruleHeight), if small then 13 else 20
		local buyHeight = if small then 30 else 50
		for _, card in cards do
			card.Title.TextSize, card.Big.TextSize, card.Line.TextSize = if small then 17 else 32, if small then 17 else 32, if small then 11 else 18
			card.Buy.TextSize = if small then 16 else 30
			if small then
				-- The button goes under the pet, so the words keep the whole height
				card.Picture.Position, card.Picture.Size = UDim2.fromOffset(4, 2), UDim2.new(0, 80, 1, -buyHeight - 6)
				card.Buy.AnchorPoint, card.Buy.Position, card.Buy.Size = Vector2.new(0, 1), UDim2.new(0, 4, 1, -4), UDim2.fromOffset(80, buyHeight)
				card.Words.Position, card.Words.Size = UDim2.fromOffset(92, 4), UDim2.new(1, -96, 1, -8)
			else
				card.Picture.Position, card.Picture.Size = UDim2.fromOffset(4, 4), UDim2.new(0.5, 0, 1, -8)
				card.Buy.AnchorPoint, card.Buy.Position, card.Buy.Size = Vector2.new(1, 1), UDim2.new(1, -8, 1, -8), UDim2.new(0.5, -16, 0, buyHeight)
				card.Words.Position, card.Words.Size = UDim2.new(0.5, 8, 0, 14), UDim2.new(0.5, -14, 1, -buyHeight - 14)
			end
		end
	end

	function page.Refresh()
		for id, card in cards do
			local now = state(id)
			card.Frame.Visible = now ~= nil
			card.Ring.Enabled = now == "Owned" and player:GetAttribute("Pet") == id
			if now == "Owned" then
				local out = player:GetAttribute("Pet") == id
				card.Buy.Text = if out then "SEND HOME" else "BRING OUT"
				card.Buy.BackgroundColor3 = if out then Theme.Off else Theme.Gold
				card.Buy.TextColor3 = if out then Theme.White else Theme.Ink
			elseif now and frame.Visible then
				card.Buy.BackgroundColor3, card.Buy.TextColor3 = Theme.Green, Theme.Ink
				task.spawn(function()
					local price = PassPrice.Of(Config[id], Enum.InfoType.Product)
					if state(id) == "ForSale" then
						card.Buy.Text = price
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
		return nil
	end

	for _, id in Config.Order do
		player:GetAttributeChangedSignal(Pets.Attribute(id)):Connect(page.Refresh)
	end
	player:GetAttributeChangedSignal("Pet"):Connect(function()
		page.Refresh()
		if frame.Visible and player:GetAttribute("Pet") then
			Sounds.Cue("GrabLoot")
		end
	end)
	page.Refresh()
	return page
end

return PetsPage
