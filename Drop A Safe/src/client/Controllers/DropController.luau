-- The DROP button and the landing marker shown while hauling a safe.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Tower = require(Shared.Config.Tower)
local Safes = require(Shared.Config.Safes)
local Luck = require(Shared.Util.Luck)
local Wreck = require(Shared.Util.Wreck)
local Format = require(Shared.Util.Format)
local Stats = require(Shared.Util.Stats)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Layout = require(script.Parent.Parent.UI.Layout)
local Sign = require(script.Parent.Parent.UI.Sign)
local Burst = require(script.Parent.Parent.Effects.Burst)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local ShopController = require(script.Parent.ShopController)
local CutsceneController = require(script.Parent.CutsceneController)

local DropController = {}
local player = Players.LocalPlayer
local PREDICT_EVERY = 1 / 30
local FLAT = CFrame.Angles(0, 0, math.rad(90))

local luckOf = {}
for _, tier in Safes do
	luckOf[tier.Id] = tier.Luck
end

-- Steps the same arc the server will throw the safe on. Returns where it lands and the fall
-- the server will count.
local function predict(root, params)
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude < 0.01 then
		return nil
	end
	look = look.Unit
	local position = root.Position + look * 4 + Vector3.new(0, 4, 0)
	local velocity = look * Tower.ThrowForward + Vector3.new(0, Tower.ThrowUp, 0)
	local dt = 0.06
	for _ = 1, 80 do
		local move = velocity * dt
		local hit = workspace:Raycast(position, move, params)
		if hit then
			return hit.Position, root.Position.Y - 3 - hit.Position.Y
		end
		position += move
		velocity -= Vector3.new(0, workspace.Gravity * dt, 0)
	end
	return nil
end

function DropController.Start()
	local screen = Theme.Screen("Drop", 2)
	-- A demolition button: hazard tape around a big red plunger. Nothing else looks like it.
	local holder = Theme.New("Frame", { Name = "Holder", Parent = screen, Visible = false, BackgroundColor3 = Theme.Ink, BorderSizePixel = 0, AnchorPoint = Vector2.new(0.5, 1) }, { Theme.Stroke(3, Theme.Ink, true) })
	Sign.Hazard({ Name = "Tape", Parent = holder, Size = UDim2.fromScale(1, 1) }, 6, 2)
	local base = Theme.New("Frame", { Name = "Base", Parent = holder, BorderSizePixel = 0, ZIndex = 2 }, { Theme.Corner(), Theme.Stroke(3, Theme.Ink, true) })
	local button = Theme.New("TextButton", {
		Name = "DropButton", Parent = base, Text = "DROP", FontFace = Theme.Font, TextColor3 = Theme.White, AutoButtonColor = false, BorderSizePixel = 0, Size = UDim2.fromScale(1, 1),
	}, { Theme.Corner() })
	local key = Theme.KeyCap({ Parent = button, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -12, 0.5, 0) })
	local info = Theme.Label({ Name = "Info", Parent = screen, Visible = false, AnchorPoint = Vector2.new(0.5, 1) })
	local lift = 0 -- how far the plunger stands up from its base
	Layout.Bind(function()
		local small = Layout.Small
		local cap = Layout.Key("F", "B")
		key.Visible, key.Text = cap ~= nil, cap or ""
		local inset = if small then 7 else 10
		lift = if small then 5 else 8
		base.Position, base.Size = UDim2.fromOffset(inset, inset + lift), UDim2.new(1, -inset * 2, 1, -inset * 2 - lift)
		button.Position, button.TextSize = UDim2.fromOffset(0, -lift), if small then 36 else 60
		key.Size, key.TextSize = if small then UDim2.fromOffset(22, 22) else UDim2.fromOffset(32, 32), if small then 15 else 22
		if small then
			-- Between the thumbs, just above the hotbar
			holder.Position, holder.Size = UDim2.new(0.5, 0, 1, -70), UDim2.fromOffset(180, 60)
			info.Position, info.Size = UDim2.new(0.5, 0, 1, -134), UDim2.fromOffset(290, 28)
		else
			holder.Position, holder.Size = UDim2.new(0.5, 0, 1, -86), UDim2.fromOffset(288, 96)
			info.Position, info.Size = UDim2.new(0.5, 0, 1, -190), UDim2.fromOffset(420, 50)
		end
	end)
	local function press(down)
		button.Position = UDim2.fromOffset(0, if down then -1 else -lift)
	end
	button.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			press(true)
		end
	end)
	button.InputEnded:Connect(function()
		press(false)
	end)

	local marker = Burst.Part({ Name = "LandingMarker", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.4, 10, 10), Material = Enum.Material.Neon, Transparency = 0.35 })
	marker.Parent = nil
	-- Whatever the safe would wreck lights up gold
	local props = workspace:WaitForChild("Map"):WaitForChild("Props")
	local glows = {}
	for i = 1, 4 do
		glows[i] = Theme.New("Highlight", { Name = "WreckGlow", Parent = workspace, FillColor = Theme.Gold, FillTransparency = 0.45, OutlineColor = Theme.White, Enabled = false })
	end
	local function glow(near)
		for i, light in glows do
			light.Adornee = near[i] and near[i].Prop
			light.Enabled = near[i] ~= nil
		end
	end

	-- A sign over everything that pays, up the whole time a safe is in your hands
	local tags = {} -- [prop] = { Gui, Plate, Text }
	local TAGS = 10 -- the nearest ones only, so the plaza doesn't turn into a wall of signs
	local function tagFor(prop)
		local tag = tags[prop]
		if tag then
			return tag
		end
		local part = prop:FindFirstChildWhichIsA("BasePart", true)
		if not part then
			return nil
		end
		local box, size = prop:GetBoundingBox()
		local gui = Theme.New("BillboardGui", {
			Name = "SmashTag", Adornee = part, AlwaysOnTop = true, ResetOnSpawn = false, LightInfluence = 0, Enabled = false,
			StudsOffsetWorldSpace = box.Position - part.Position + Vector3.new(0, size.Y / 2 + 4, 0), Parent = player.PlayerGui,
		})
		local plate = Theme.New("Frame", { Parent = gui, Size = UDim2.fromScale(1, 1), BorderSizePixel = 0 }, { Theme.Corner(), Theme.Stroke(2, Theme.Gold, true) })
		local text = Theme.Text({ Parent = plate, Size = UDim2.fromScale(1, 1), FontFace = Theme.Font, TextXAlignment = Enum.TextXAlignment.Center })
		tag = { Gui = gui, Plate = plate, Text = text }
		tags[prop] = tag
		return tag
	end
	local function hideTags()
		for _, tag in tags do
			tag.Gui.Enabled = false
		end
	end
	-- near is what the safe would wreck from here, and pays is what each of those is worth
	local function showTags(from, near, pays)
		local aimed = {}
		for _, found in near do
			aimed[found.Prop] = true
		end
		local list = {}
		for _, prop in props:GetChildren() do
			local away = (prop:GetBoundingBox().Position - from) * Vector3.new(1, 0, 1)
			table.insert(list, { Prop = prop, Away = if aimed[prop] then -1 else away.Magnitude })
		end
		table.sort(list, function(a, b)
			return a.Away < b.Away
		end)
		hideTags()
		local small = Layout.Small
		for i = 1, math.min(TAGS, #list) do
			local tag = tagFor(list[i].Prop)
			if tag then
				local hit = aimed[list[i].Prop] == true
				local width, height = if small then 60 else 92, if small then 22 else 32
				local grow = if hit then 1.35 else 1
				tag.Gui.Size = UDim2.fromOffset(width * grow, height * grow)
				tag.Plate.BackgroundColor3 = if hit then Theme.Gold else Theme.Board
				tag.Text.TextColor3 = if hit then Theme.Ink else Theme.Gold
				tag.Text.TextSize = (if small then 15 else 22) * grow
				tag.Text.Text = if hit then "+" .. Format.Cash(pays) else "SMASH $"
				tag.Gui.Enabled = true
			end
		end
	end

	local position, fall -- where the safe would land right now
	local lastDrop = 0
	local function drop()
		if player:GetAttribute("Carrying") == "Safe" and os.clock() - lastDrop > 0.4 then
			lastDrop = os.clock()
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			if root and position and fall >= Tower.MinSmashFall then
				CutsceneController.Expect((root.CFrame.LookVector * Vector3.new(1, 0, 1)).Unit)
			end
			Remotes.DropSafe:FireServer()
			Sounds.Cue("Throw")
			CameraFx.Fov(5)
		end
	end
	button.Activated:Connect(drop)
	UserInputService.InputBegan:Connect(function(input, handled)
		if handled then
			return
		end
		if input.KeyCode == Enum.KeyCode.F or (input.KeyCode == Enum.KeyCode.ButtonB and not ShopController.IsOpen()) then
			drop()
		end
	end)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace:WaitForChild("Map") }

	local model, parts, partsAt = nil, {}, 0
	local function carriedParts(character)
		local now = os.clock()
		if not model or model.Parent ~= character or model.Name ~= player:GetAttribute("CarryName") or now > partsAt then
			model, parts, partsAt = nil, {}, now + 0.5
			for _, child in character:GetChildren() do
				if child:IsA("Model") and child.Name == player:GetAttribute("CarryName") then
					model = child
					for _, part in child:GetDescendants() do
						if part:IsA("BasePart") then
							table.insert(parts, part)
						end
					end
				end
			end
		end
		return parts
	end

	local predictAt = 0
	RunService.RenderStepped:Connect(function()
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local hauling = root ~= nil and player:GetAttribute("Carrying") == "Safe"
		holder.Visible = hauling
		info.Visible = hauling
		if not hauling then
			if marker.Parent then
				marker.Parent = nil
				glow({})
			end
			hideTags() -- also when there was no spot to mark
			model, predictAt, position = nil, 0, nil
			return
		end
		-- See through your own safe, or it blocks the camera. Other players still see it solid.
		-- Roblox's camera resets this, so it has to be set every frame.
		for _, part in carriedParts(character) do
			part.LocalTransparencyModifier = 0.65
		end

		local now = os.clock()
		if now >= predictAt then
			predictAt = now + PREDICT_EVERY
			position, fall = predict(root, params)
			local good = position ~= nil and fall >= Tower.MinSmashFall
			button.BackgroundColor3 = if good then Color3.fromRGB(232, 40, 45) else Color3.fromRGB(112, 72, 78)
			base.BackgroundColor3 = if good then Color3.fromRGB(135, 16, 28) else Color3.fromRGB(66, 44, 50)
			button.TextTransparency = if good then 0 else 0.45
			marker.Parent = if position then workspace else nil
			local near = if good then Wreck.Near(props, position) else {}
			glow(near)
			if position then
				marker.CFrame = CFrame.new(position + Vector3.new(0, 0.2, 0)) * FLAT
				marker.Color = if #near > 0 then Theme.Gold elseif good then Theme.Green else Theme.Red
			end
			if good then
				-- The server gives no credit for being above your best unlocked floor
				local best = Tower.Heights[player:GetAttribute("Lift") or 1]
				local counted = if best then math.min(fall, best + 15 - position.Y) else fall
				local luck = Stats.SafeLuck(player, luckOf[player:GetAttribute("CarryId")] or 1) * Luck.ForFall(counted) * Luck.Boosts(nil)
				info.Text = string.format("%.1fx LUCK", luck)
				if #near > 0 then
					info.Text ..= "  +" .. Format.Cash(#near * Wreck.Cash(luck, player))
				end
				info.TextColor3 = Theme.Gold
				if #near == 0 then
					info.Text ..= "  AIM AT CARS"
				end
				showTags(position, near, Wreck.Cash(luck, player))
			else
				info.Text = if root.Position.Y > Tower.MinSmashFall then "FACE THE EDGE" else "TOO LOW"
				info.TextColor3 = Theme.White
				showTags(position or root.Position, near, 0)
			end
		end
		local ready = position ~= nil and fall >= Tower.MinSmashFall
		local size = 10 + (if ready then math.sin(now * 6) else 0)
		marker.Size = Vector3.new(0.4, size, size)
	end)
end

return DropController
