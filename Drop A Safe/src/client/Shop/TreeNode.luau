--[[
	One hexagon of the upgrade tree. Built the first time it shows, and its picture not before it is
	more than a "?", because a full tree is a lot of pictures.
	Sizes are at zoom 1. TreeView scales the whole tree with a UIScale.
]]
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Format = require(Shared.Util.Format)
local Theme = require(script.Parent.Parent.UI.Theme)
local Hexagon = require(script.Parent.Parent.UI.Hexagon)
local Showcase = require(script.Parent.Parent.UI.Showcase)
local TreeModels = require(script.Parent.TreeModels)

local TreeNode = {}
local SPACING = 68 -- side of a hexagon with its share of the gap
local SIDE = 64
local SPECIAL_SIDE = 70 -- the safe in the middle, and abilities
local LOOK = CFrame.Angles(0, math.pi + 0.45, 0) * CFrame.Angles(math.rad(-16), 0, 0)
local DULL = Theme.Off:Lerp(Theme.Muted, 0.35)

function TreeNode.Place(info)
	return Hexagon.Place(info.At, SPACING)
end

-- Showcase.Set would keep it turning. This frames it once, as close as it goes.
local function still(picture, model)
	model:PivotTo(CFrame.new())
	model.Parent = picture
	local camera = picture.CurrentCamera
	local box, size = model:GetBoundingBox()
	local slope = math.tan(math.rad(camera.FieldOfView / 2))
	local distance = 0
	for _, x in { -0.5, 0.5 } do
		for _, y in { -0.5, 0.5 } do
			for _, z in { -0.5, 0.5 } do
				local corner = LOOK:VectorToObjectSpace(box:VectorToWorldSpace(size * Vector3.new(x, y, z)))
				distance = math.max(distance, math.max(math.abs(corner.X), math.abs(corner.Y)) / slope + corner.Z)
			end
		end
	end
	camera.CFrame = CFrame.new(box.Position) * LOOK * CFrame.new(0, 0, distance)
end

-- info: Id, At, Name, Color, Model (a key of TreeModels), Levels, Special (bigger), Ability (double edge).
-- wire(button) is called once, when the button is made.
function TreeNode.New(world, info, wire)
	local hex = { State = "Hidden", Info = info }
	local base = if info.Special then SPECIAL_SIDE else SIDE
	local place = TreeNode.Place(info)
	local selected, can = false, false
	local frame, pop, border, ring, fill, question, picture, name, price
	local pips = {}

	local function middle(y, width, height)
		return { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, y), Size = UDim2.fromOffset(width, height) }
	end
	local function text(y, props)
		for key, value in middle(y, 124, 20) do
			props[key] = value
		end
		props.Parent, props.ZIndex, props.TextXAlignment = frame, 4, Enum.TextXAlignment.Center
		return Theme.Text(props)
	end

	local function build()
		frame = Theme.New("Frame", { Name = info.Id, Parent = world, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(place.X, place.Y), Size = Hexagon.Size(base) })
		pop = Theme.New("UIScale", { Parent = frame })
		border = Hexagon.New({ Name = "Border", Parent = frame }, base, Theme.Off)
		if info.Ability then
			ring = Hexagon.New({ Name = "Ring", Parent = frame, ZIndex = 2 }, base, Theme.Ink)
		end
		fill = Hexagon.New({ Name = "Fill", Parent = frame, ZIndex = 3 }, base, Theme.Inset)
		-- Three quarters of the width, so it never lies over the next column
		local button = Theme.New("TextButton", {
			Name = "Button", Parent = frame, Text = "", BackgroundTransparency = 1, ZIndex = 6,
			AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.75, 1),
			-- The gold edge already shows what a gamepad is on
			SelectionImageObject = Theme.New("Frame", { BackgroundTransparency = 1 }),
		})
		hex.Button = button
		wire(button)
	end

	local function fillIn()
		picture = Showcase.New({ Name = "Picture", Parent = frame, ZIndex = 4 })
		still(picture, TreeModels[info.Model]())
		name = text(18, { Name = "Title", Text = info.Name, TextSize = 15 })
	end

	local function paint()
		local state = hex.State
		local edge = if selected then Theme.Gold elseif state == "Mystery" then Theme.Off else info.Color
		local inside = if state == "Owned" then info.Color else Theme.Inset
		if state == "Open" and info.Ability then
			inside = info.Color:Lerp(Theme.Inset, 0.75)
		end
		local outer = if selected then base + 2 else base
		local inner = if selected then base - 6 elseif state == "Mystery" then base - 3 else base - 4
		-- An owned one is one colour to its edge
		Hexagon.Paint(border, outer, edge)
		if ring then
			Hexagon.Paint(ring, inner, Theme.Ink)
			inner -= 4
		end
		Hexagon.Paint(fill, inner, inside)
		frame.ZIndex = if selected then 3 elseif info.Special then 2 else 1
	end

	-- Returns true if it was hidden until now
	function hex.Show(state, level, cost)
		local before = hex.State
		hex.State = state
		if state == "Hidden" then
			if frame then
				frame.Visible = false
			end
			return false
		end
		if not frame then
			build()
		end
		frame.Visible = true
		local known = state ~= "Mystery"
		if known and not picture then
			fillIn()
		end
		if not known and not question then
			question = text(0, { Name = "Question", FontFace = Theme.Font, Text = "?", TextColor3 = DULL, TextSize = 52 })
		end
		if question then
			question.Visible = not known
		end
		if picture then
			picture.Visible, name.Visible = known, known
			local open = state == "Open"
			local size = if open then 54 else 60
			picture.AnchorPoint, picture.Position, picture.Size = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0.5, -20), UDim2.fromOffset(size, size)
			name.TextColor3 = if open then Theme.White else Theme.Ink
		end
		if state == "Open" then
			if not price then
				price = text(35, { Name = "Price", FontFace = Theme.Font, TextSize = 18, TextColor3 = Theme.Muted })
				local pipWidth = 14
				for i = 1, if info.Levels > 1 then info.Levels else 0 do
					local pip = middle(48, pipWidth, 4)
					pip.Position += UDim2.fromOffset((i - (info.Levels + 1) / 2) * (pipWidth + 3), 0)
					pip.Name, pip.Parent, pip.ZIndex, pip.BorderSizePixel = "Pip", frame, 4, 0
					pips[i] = Theme.New("Frame", pip)
				end
			end
			price.Text = Format.Cash(cost)
			for i, pip in pips do
				pip.BackgroundColor3 = if i <= level then Theme.Gold else Theme.Off
			end
		end
		if price then
			price.Visible = state == "Open"
			for _, pip in pips do
				pip.Visible = state == "Open"
			end
		end
		if state ~= before then
			paint()
		end
		return before == "Hidden"
	end

	function hex.Afford(now)
		if price and now ~= can then
			can = now
			price.TextColor3 = if can then Theme.Green else Theme.Muted
		end
	end

	function hex.Select(on)
		if selected ~= on then
			selected = on
			if frame then
				paint()
			end
		end
	end

	-- From above 1 for a purchase, from below for one that just appeared
	function hex.Pop(from)
		if frame then
			pop.Scale = from
			TweenService:Create(pop, TweenInfo.new(0.4, Enum.EasingStyle.Back), { Scale = 1 }):Play()
		end
	end

	return hex
end

return TreeNode
