-- The PETS side of the shop: one card per pet. Buy it, then call it out or send it home.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Pets)
local Passes = require(Shared.Util.Passes)
local Models = require(Shared.Util.Models)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local PassPrice = require(script.Parent.PassPrice)

local PetsPage = {}
local player = Players.LocalPlayer

local function state(id)
	return Passes.State(player, "Pet_" .. id)
end

function PetsPage.New(parent)
	local frame = Theme.New("Frame", { Name = "Pets", Parent = parent, Visible = false, BackgroundTransparency = 1 })
	local grid = Theme.New("UIGridLayout", { Parent = frame, SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center })
	local cards = {}
	for i, id in Config.Order do
		local pet = Config[id]
		local card = Theme.New("Frame", { Name = id, Parent = frame, LayoutOrder = i, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Corner() })
		local picture = Showcase.New({ Name = "Picture", Parent = card })
		Showcase.Set(picture, Models.Pet(id))
		local title = Theme.Text({ Name = "Title", Parent = card, FontFace = Theme.Font, Text = string.upper(pet.Name), TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top })
		local line = Theme.Text({ Name = "Line", Parent = card, Text = pet.Line, TextColor3 = Theme.Muted, TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top })
		local buy = Theme.Button({ Name = "Buy", Parent = card, AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -8, 1, -8) })
		buy.Activated:Connect(function()
			if state(id) == "ForSale" then
				Remotes.BuyPass:FireServer("Pet_" .. id)
			elseif state(id) == "Owned" then
				Remotes.ChoosePet:FireServer(if player:GetAttribute("Pet") == id then "" else id)
			end
		end)
		cards[id] = { Frame = card, Picture = picture, Title = title, Line = line, Buy = buy }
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
		local titleHeight, buyHeight = if small then 38 else 68, if small then 30 else 46
		for _, card in cards do
			card.Picture.Position, card.Picture.Size = UDim2.fromOffset(4, 4), UDim2.new(0.46, 0, 1, -8)
			card.Title.Position, card.Title.Size, card.Title.TextSize = UDim2.new(0.46, 8, 0, if small then 3 else 8), UDim2.new(0.54, -14, 0, titleHeight), if small then 18 else 32
			card.Line.Position, card.Line.Size, card.Line.TextSize = UDim2.new(0.46, 8, 0, titleHeight + (if small then 3 else 10)), UDim2.new(0.54, -14, 1, -titleHeight - buyHeight - 14), if small then 11 else 17
			card.Buy.Size, card.Buy.TextSize = UDim2.new(0.54, -16, 0, buyHeight), if small then 18 else 28
		end
	end

	function page.Refresh()
		for id, card in cards do
			local now = state(id)
			card.Frame.Visible = now ~= nil
			if now == "Owned" then
				local out = player:GetAttribute("Pet") == id
				card.Buy.Text = if out then "STAY" else "FOLLOW ME"
				card.Buy.BackgroundColor3 = if out then Theme.Off else Theme.Gold
				card.Buy.TextColor3 = if out then Theme.White else Theme.Ink
			elseif now and frame.Visible then
				card.Buy.BackgroundColor3, card.Buy.TextColor3 = Theme.Green, Theme.Ink
				task.spawn(function()
					local price = PassPrice.Text("Pet_" .. id)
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
		player:GetAttributeChangedSignal(Passes.Attribute("Pet_" .. id)):Connect(page.Refresh)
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
