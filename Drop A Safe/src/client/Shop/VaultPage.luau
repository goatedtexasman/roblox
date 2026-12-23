-- The VAULT tab: a wall of safe-deposit boxes, opened in order. Every reward and price is on show
-- from the start. Pans that are out can be picked here.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Vault = require(Shared.Config.Vault)
local Pans = require(Shared.Config.Pans)
local Pan = require(Shared.Util.Pan)
local VaultState = require(Shared.Util.VaultState)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local PassModels = require(script.Parent.PassModels)
local PassPrice = require(script.Parent.PassPrice)

local VaultPage = {}
local player = Players.LocalPlayer
local COLUMNS = 3

local function picture(box)
	if box.Boost then
		return PassModels.Boost()
	end
	local model = Instance.new("Model")
	model.PrimaryPart = Pan.Build(model, box.Pan)
	-- Stood up at an angle, with the cooking side to the front
	local handle = model.PrimaryPart
	handle.PivotOffset = (CFrame.Angles(0, 0, math.rad(-35)) * CFrame.Angles(math.rad(90), 0, 0)):Inverse()
	return model
end

function VaultPage.New(parent)
	local rows = math.ceil(#Vault.Boxes / COLUMNS)
	local frame = Theme.New("Frame", { Name = "Vault", Parent = parent, Visible = false, BackgroundTransparency = 1 }, {
		Theme.New("UIGridLayout", {
			CellPadding = UDim2.fromOffset(6, 6), CellSize = UDim2.new(1 / COLUMNS, -6, 1 / rows, -6), SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	})
	local boxes = {}
	for n, box in Vault.Boxes do
		local cell = Theme.New("Frame", { Name = "Box" .. n, Parent = frame, LayoutOrder = n, BorderSizePixel = 0 }, { Theme.Corner() })
		local rim = Theme.Stroke(2, Theme.Gold, true)
		rim.Parent = cell
		local view = Showcase.New({ Name = "Picture", Parent = cell })
		Showcase.Set(view, picture(box))
		local title = Theme.Text({
			Name = "Title", Parent = cell, FontFace = Theme.Font, TextXAlignment = Enum.TextXAlignment.Center, TextWrapped = true,
			Text = if box.Boost then (if box.Boost >= 60 then box.Boost // 60 .. " HR 2X CASH" else box.Boost .. " MIN 2X CASH") else string.upper(Pans[box.Pan].Name),
		})
		local button = Theme.Button({ Name = "Open", Parent = cell, AnchorPoint = Vector2.new(0.5, 1) })
		button.Activated:Connect(function()
			local open = player:GetAttribute("Vault") or 0
			if n == open + 1 then
				Remotes.OpenVault:FireServer()
			elseif n <= open and box.Pan then
				Remotes.ChoosePan:FireServer(if VaultState.Pan(player) == box.Pan then "" else box.Pan)
			end
		end)
		boxes[n] = { Cell = cell, Rim = rim, View = view, Title = title, Button = button }
	end

	local page = { Frame = frame, Ready = VaultState.Ready }

	function page.Layout(small)
		for _, entry in boxes do
			local titleHeight, buttonHeight = if small then 15 else 26, if small then 22 else 32
			-- Phones have wide, short boxes: the picture goes on the left
			if small then
				entry.View.Position, entry.View.Size = UDim2.fromOffset(2, 2), UDim2.new(0.38, 0, 1, -4)
				entry.Title.Position, entry.Title.Size = UDim2.new(0.38, 2, 0, 4), UDim2.new(0.62, -6, 1, -buttonHeight - 10)
				entry.Button.Position, entry.Button.Size = UDim2.new(0.69, 0, 1, -5), UDim2.new(0.62, -10, 0, buttonHeight)
			else
				entry.View.Position, entry.View.Size = UDim2.fromOffset(4, 4), UDim2.new(1, -8, 1, -titleHeight - buttonHeight - 12)
				entry.Title.Position, entry.Title.Size = UDim2.new(0, 0, 1, -titleHeight - buttonHeight - 8), UDim2.new(1, 0, 0, titleHeight)
				entry.Button.Position, entry.Button.Size = UDim2.new(0.5, 0, 1, -6), UDim2.new(1, -16, 0, buttonHeight)
			end
			entry.Title.TextSize, entry.Button.TextSize = if small then 13 else 22, if small then 15 else 22
		end
	end

	local function look(entry, text, back, ink)
		entry.Button.Text, entry.Button.BackgroundColor3, entry.Button.TextColor3 = text, back, ink
	end
	local function draw()
		if not frame.Visible then
			return
		end
		local open = player:GetAttribute("Vault") or 0
		for n, box in Vault.Boxes do
			local entry = boxes[n]
			local nextUp, done = n == open + 1, n <= open
			entry.Cell.BackgroundColor3 = if done then Theme.Inset else Theme.Steel
			entry.Rim.Enabled = nextUp
			entry.View.ImageTransparency = if done or nextUp then 0 else 0.5
			entry.Title.TextColor3 = if done or nextUp then Theme.White else Theme.Muted
			entry.Button.Active = nextUp or (done and box.Pan ~= nil)
			if done and box.Pan then
				local using = VaultState.Pan(player) == box.Pan
				look(entry, if using then "IN HAND" else "USE", if using then Theme.Off else Theme.Gold, if using then Theme.Muted else Theme.Ink)
			elseif done then
				look(entry, "OPENED", Theme.Off, Theme.Muted)
			else
				local back, ink = if nextUp then Theme.Green else Theme.Off, if nextUp then Theme.Ink else Theme.Muted
				look(entry, if box.Price == 0 then "FREE" else entry.Button.Text, back, ink)
				if box.Price > 0 then
					task.spawn(function()
						local price = PassPrice.Of(box, Enum.InfoType.Product)
						if n > (player:GetAttribute("Vault") or 0) then
							entry.Button.Text = price
						end
					end)
				end
			end
		end
	end
	page.Refresh = draw

	function page.First()
		local entry = boxes[math.min((player:GetAttribute("Vault") or 0) + 1, #boxes)]
		return entry.Button
	end

	local before = player:GetAttribute("Vault")
	player:GetAttributeChangedSignal("Vault"):Connect(function()
		local now = player:GetAttribute("Vault")
		if before and now > before then
			Sounds.Cue("Upgrade")
		end
		before = now
		draw()
	end)
	player:GetAttributeChangedSignal("Pan"):Connect(draw)
	return page
end

return VaultPage
