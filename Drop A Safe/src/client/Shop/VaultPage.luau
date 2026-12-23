-- The VAULT tab: a wall of numbered deposit boxes, opened in order. Every reward and price is on
-- show from the start. Pans that are out can be picked here.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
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
local BRASS = Theme.Gold:Lerp(Theme.Inset, 0.62) -- the last door
local HINT_SECONDS = 1.2

local function minutes(count)
	return if count > 60 then count // 60 .. " HOURS" elseif count == 60 then "1 HOUR" else count .. " MIN"
end

-- Leaning by `lean` degrees, with the cooking side to the front
local function panModel(id, lean)
	local model = Instance.new("Model")
	model.PrimaryPart = Pan.Build(model, id)
	model.PrimaryPart.PivotOffset = (CFrame.Angles(0, 0, math.rad(-lean)) * CFrame.Angles(math.rad(90), 0, 0)):Inverse()
	return model
end

local function padlock(parent)
	local lock = Theme.New("Frame", { Name = "Lock", Parent = parent, BackgroundTransparency = 1, Size = UDim2.fromOffset(12, 16), AnchorPoint = Vector2.new(0.5, 0.5) })
	Theme.New("Frame", { Name = "Loop", Parent = lock, BackgroundTransparency = 1, Position = UDim2.fromOffset(3, 1), Size = UDim2.fromOffset(6, 10) }, { Theme.Corner(3), Theme.Stroke(2, Theme.Muted, true) })
	Theme.New("Frame", { Name = "Body", Parent = lock, BackgroundColor3 = Theme.Muted, BorderSizePixel = 0, Position = UDim2.fromOffset(0, 7), Size = UDim2.fromOffset(12, 9) }, { Theme.Corner(2) })
	return lock
end

function VaultPage.New(parent)
	local rows = math.ceil(#Vault.Boxes / COLUMNS)
	local frame = Theme.New("Frame", { Name = "Vault", Parent = parent, Visible = false, BackgroundTransparency = 1 }, {
		Theme.New("UIGridLayout", {
			CellPadding = UDim2.fromOffset(6, 6), CellSize = UDim2.new(1 / COLUMNS, -6, 1 / rows, -6), SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	})
	local boxes = {}
	local page = { Frame = frame, Ready = VaultState.Ready }

	local function nextBox()
		return (player:GetAttribute("Vault") or 0) + 1
	end

	-- Someone wants a later box: point at the one that comes first
	local function hint(entry)
		local first = boxes[nextBox()]
		entry.HintUntil = os.clock() + HINT_SECONDS
		entry.Price.Text = "BOX " .. nextBox() .. " FIRST"
		entry.Lock.Visible = false
		Sounds.Cue("Error")
		first.Rim.Thickness = 7
		TweenService:Create(first.Rim, TweenInfo.new(0.6, Enum.EasingStyle.Bounce), { Thickness = 2 }):Play()
		task.delay(HINT_SECONDS, page.Refresh)
	end

	local piles, pileSize = 0, nil
	for _, box in Vault.Boxes do
		piles += if box.Boost then 1 else 0
	end
	pileSize = select(2, PassModels.Pile(piles):GetBoundingBox())
	piles = 0

	for n, box in Vault.Boxes do
		local last = n == #Vault.Boxes
		local cell = Theme.New("TextButton", { Name = "Box" .. n, Parent = frame, LayoutOrder = n, Text = "", AutoButtonColor = false, BorderSizePixel = 0 }, { Theme.Corner() })
		local rim = Theme.Stroke(2, Theme.Gold, true)
		rim.Parent = cell
		-- What makes it a door: a pressed edge, rivets, hinges and a stamped number
		local door = Theme.New("Frame", { Name = "Door", Parent = cell, BackgroundTransparency = 1, Position = UDim2.fromOffset(6, 5), Size = UDim2.new(1, -12, 1, -10) }, {
			Theme.Corner(), Theme.New("UIStroke", { Thickness = 1.5, Color = if last then Theme.Gold else Theme.SteelLight, Transparency = 0.45 }),
		})
		local rivets = {}
		for x = 0, 1 do
			for y = 1 - x, 1 do -- the number is in the top left corner
				table.insert(rivets, Theme.New("Frame", {
					Name = "Rivet", Parent = door, AnchorPoint = Vector2.new(x, y), Position = UDim2.new(x, 5 - 10 * x, y, 5 - 10 * y), Size = UDim2.fromOffset(6, 6),
					BackgroundColor3 = if last then Theme.Gold else Theme.SteelLight, BorderSizePixel = 0,
				}, { Theme.Corner(3) }))
			end
		end
		for y = 0, 1 do
			Theme.New("Frame", {
				Name = "Hinge", Parent = cell, AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, -2, 0.28 + 0.44 * y, 0), Size = UDim2.new(0, 7, 0.15, 0),
				BackgroundColor3 = if last then Theme.Gold else Theme.SteelLight, BorderSizePixel = 0,
			}, { Theme.Corner(2) })
		end
		local number = Theme.Text({ Name = "Number", Parent = cell, FontFace = Theme.Font, Text = tostring(n), TextColor3 = if last then Theme.Gold else Theme.SteelLight, TextYAlignment = Enum.TextYAlignment.Top })
		local glow
		if box.Pan then
			glow = Theme.New("Frame", { Name = "Glow", Parent = cell, AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = Pans[box.Pan].Color, BackgroundTransparency = 0.72, BorderSizePixel = 0 }, { Theme.Corner(200), Theme.New("UIAspectRatioConstraint", {}) })
		end
		local view = Showcase.New({ Name = "Picture", Parent = cell })
		if box.Boost then
			piles += 1
			Showcase.Set(view, PassModels.Pile(piles), 0.4, pileSize) -- one scale, so more time is a bigger pile
		end
		local title = Theme.Text({ Name = "Title", Parent = cell, FontFace = Theme.Font, TextXAlignment = Enum.TextXAlignment.Center, Text = if box.Boost then minutes(box.Boost) else string.upper(Pans[box.Pan].Name) })
		local line = Theme.Text({ Name = "Line", Parent = cell, TextColor3 = Theme.Muted, TextXAlignment = Enum.TextXAlignment.Center, Text = if box.Boost then "of 2x cash" else "new look" })
		local price = Theme.Text({ Name = "Price", Parent = cell, FontFace = Theme.Font, TextColor3 = Theme.Muted, TextXAlignment = Enum.TextXAlignment.Center, AnchorPoint = Vector2.new(0.5, 1) })
		local lock = padlock(cell)
		local button = Theme.Button({ Name = "Open", Parent = cell, AnchorPoint = Vector2.new(0.5, 1) })
		local entry = { Cell = cell, Rim = rim, Door = door, Rivets = rivets, Number = number, Glow = glow, View = view, Title = title, Line = line, Price = price, Lock = lock, Button = button, HintUntil = 0 }
		boxes[n] = entry

		local function press()
			local first = nextBox()
			if n == first then
				Remotes.OpenVault:FireServer()
			elseif n > first then
				hint(entry)
			elseif box.Pan then
				Remotes.ChoosePan:FireServer(if VaultState.Pan(player) == box.Pan then "" else box.Pan)
			end
		end
		button.Activated:Connect(press)
		cell.Activated:Connect(function()
			if n > nextBox() then
				press()
			end
		end)
	end

	function page.Layout(small)
		for n, entry in boxes do
			local box = Vault.Boxes[n]
			if box.Pan then
				Showcase.Set(entry.View, panModel(box.Pan, if small then 35 else 64), 0.4)
			end
			local titleHeight, lineHeight, buttonHeight = if small then 17 else 28, if small then 12 else 18, if small then 21 else 32
			local x, width = 0.5, UDim2.new(1, -28, 0, buttonHeight)
			-- Phones have wide, short boxes: the picture goes on the left
			if small then
				x, width = 0.69, UDim2.new(0.62, -16, 0, buttonHeight)
				entry.View.Position, entry.View.Size = UDim2.fromOffset(12, 14), UDim2.new(0.38, -12, 1, -22)
				entry.Title.Position, entry.Title.Size = UDim2.new(0.38, 0, 0, 10), UDim2.new(0.62, -8, 0, titleHeight)
				entry.Line.Position, entry.Line.Size = UDim2.new(0.38, 0, 0, 10 + titleHeight), UDim2.new(0.62, -8, 0, lineHeight)
			else
				local words = titleHeight + lineHeight + buttonHeight + 20
				entry.View.Position, entry.View.Size = UDim2.fromOffset(16, 12), UDim2.new(1, -32, 1, -words - 12)
				entry.Title.Position, entry.Title.Size = UDim2.new(0, 0, 1, -words), UDim2.new(1, 0, 0, titleHeight)
				entry.Line.Position, entry.Line.Size = UDim2.new(0, 0, 1, titleHeight - words), UDim2.new(1, 0, 0, lineHeight)
			end
			if entry.Glow then
				entry.Glow.Position = entry.View.Position + UDim2.new(entry.View.Size.X.Scale / 2, entry.View.Size.X.Offset / 2, entry.View.Size.Y.Scale / 2, entry.View.Size.Y.Offset / 2)
				entry.Glow.Size = entry.View.Size
			end
			entry.Button.Position, entry.Button.Size = UDim2.new(x, 0, 1, if small then -9 else -13), width
			entry.Price.Position, entry.Price.Size = entry.Button.Position, width
			entry.Lock.Position = UDim2.new(x, if small then -26 else -36, 1, (if small then -9 else -13) - buttonHeight / 2)
			entry.Number.Position, entry.Number.Size = UDim2.fromOffset(if small then 11 else 16, if small then 7 else 9), UDim2.fromOffset(24, 24)
			entry.Number.TextSize = if small then 14 else 24
			entry.Title.TextSize, entry.Line.TextSize = if small then 15 else 27, if small then 10 else 15
			entry.Button.TextSize, entry.Price.TextSize = if small then 15 else 22, if small then 14 else 20
			for _, rivet in entry.Rivets do
				rivet.Size = UDim2.fromOffset(if small then 3 else 6, if small then 3 else 6)
			end
		end
	end

	function page.Refresh()
		if not frame.Visible then
			return
		end
		local first = nextBox()
		for n, box in Vault.Boxes do
			local entry = boxes[n]
			local done, up = n < first, n == first
			entry.Cell.BackgroundColor3 = if done then Theme.Ink elseif n == #Vault.Boxes then BRASS else Theme.Steel
			entry.Rim.Enabled = up
			entry.Door.Visible = not done
			entry.View.ImageTransparency = if done and box.Boost then 0.65 else 0
			entry.Title.TextColor3 = if done and box.Boost then Theme.Muted else Theme.White
			entry.Button.Visible, entry.Price.Visible, entry.Lock.Visible = up or (done and box.Pan ~= nil), n > first or (done and box.Boost ~= nil), n > first and os.clock() >= entry.HintUntil
			if done and box.Pan then
				local using = VaultState.Pan(player) == box.Pan
				entry.Button.Text = if using then "IN HAND" else "USE"
				entry.Button.BackgroundColor3, entry.Button.TextColor3 = if using then Theme.Off else Theme.Gold, if using then Theme.White else Theme.Ink
			elseif done then
				entry.Price.Text = "OPENED"
			else
				entry.Button.BackgroundColor3, entry.Button.TextColor3 = Theme.Green, Theme.Ink
				if box.Price == 0 then
					entry.Button.Text = "FREE"
				else
					task.spawn(function()
						local price = PassPrice.Of(box, Enum.InfoType.Product)
						if n >= nextBox() then
							entry.Button.Text = price
							if os.clock() >= entry.HintUntil then
								entry.Price.Text = price
							end
						end
					end)
				end
			end
		end
	end

	function page.First()
		return boxes[math.min(nextBox(), #boxes)].Button
	end

	local before = player:GetAttribute("Vault")
	player:GetAttributeChangedSignal("Vault"):Connect(function()
		local now = player:GetAttribute("Vault")
		if before and now > before then
			Sounds.Cue("Upgrade")
		end
		before = now
		page.Refresh()
	end)
	player:GetAttributeChangedSignal("Pan"):Connect(page.Refresh)
	return page
end

return VaultPage
