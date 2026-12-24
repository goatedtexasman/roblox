--[[
	The UPGRADES tab: the upgrade tree, a bar that sells the selected hexagon, FIND and REBIRTH.
	This file knows what is owned, for sale and selected. The rest is in files of its own:
	  TreeView     the window: dragging and zooming
	  TreeNode     one hexagon           TreeModels   its picture
	  TreeBar      the bar at the bottom
	  RebirthSign  the rebirth button
	What is for sale comes from Util/Tree, the same rules the server uses.
	While the page is hidden only the green dot is kept up to date.
]]
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Upgrades = require(Shared.Config.Upgrades)
local Tree = require(Shared.Util.Tree)
local Remotes = require(Shared.Remotes)
local Layout = require(script.Parent.Parent.UI.Layout)
local Theme = require(script.Parent.Parent.UI.Theme)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local RebirthSign = require(script.Parent.RebirthSign)
local TreeBar = require(script.Parent.TreeBar)
local TreeNode = require(script.Parent.TreeNode)
local TreeView = require(script.Parent.TreeView)

local UpgradesPage = {}
local player = Players.LocalPlayer
local PHONE_ZOOM = 0.8 -- names are 12 pixels high at this
local DOUBLE_CLICK = 0.5 -- seconds: two clicks on a hexagon this close together buy it
local HALF = Vector2.new(74, 66) -- room for half a hexagon when fitting the tree
local HUB = { Id = "Hub", At = { 0, 0 }, Name = "Your safe", Color = Theme.SteelLight, Model = "Hub", Levels = 0, Special = true }

function UpgradesPage.New(parent, board)
	local frame = Theme.New("Frame", { Name = "Upgrades", Parent = parent, BackgroundTransparency = 1 })
	local get = Tree.Reader(player)
	local function shown()
		return frame.Visible and parent.Visible
	end
	local view = TreeView.New({ Name = "Tree", Parent = frame, BackgroundColor3 = Theme.Board:Lerp(Theme.Inset, 0.5), BorderSizePixel = 0 }, shown)
	local bar = TreeBar.New(frame)
	local rebirth = RebirthSign.New(frame, board)
	local find = Theme.Button({ Name = "Find", Parent = frame, Visible = false, ZIndex = 3 })

	local page = { Frame = frame, Wide = true }
	local hexes = {} -- [node id or "Hub"], from TreeNode
	local states = { Hub = "Owned" }
	local open = {} -- every open node, in the order of the config: { Node, Cost, Can }
	local selected = "Hub"
	local small = false
	local fitted = false -- since the board was opened

	local function entryOf(id)
		for i, entry in open do
			if entry.Node.Id == id then
				return entry, i
			end
		end
		return nil, 0
	end

	-- The one to point a player at: the first they can pay for, or else the first there is
	local function best()
		for _, entry in open do
			if entry.Can then
				return entry.Node.Id
			end
		end
		return if open[1] then open[1].Node.Id else "Hub"
	end

	local function drawBar()
		local node = Tree.ById[selected]
		local entry = entryOf(selected)
		bar.Show(node, states[selected], if node then Tree.Level(node.Stat, get) else 0, if entry then entry.Cost else 0, entry ~= nil and entry.Can)
	end

	local function select(id)
		if id ~= selected then
			hexes[selected].Select(false)
			selected = id
		end
		hexes[id].Select(true)
		drawBar()
	end

	-- Selects one the player did not click on, and takes a gamepad's selection along
	local function moveTo(id)
		select(id)
		if Layout.Gamepad then
			GuiService.SelectedObject = hexes[id].Button
		end
	end

	local function buy(id)
		if states[id] == "Open" then
			Remotes.BuyUpgrade:FireServer(Tree.ById[id].Stat)
		end
	end

	local clicked, clickedAt = nil, 0 -- the last hexagon clicked, and when
	local function wire(id)
		return function(button)
			button.InputBegan:Connect(view.Begin)
			button.Activated:Connect(function(input)
				if not view.IsClick(input) then
					return
				end
				local twice = clicked == id and os.clock() - clickedAt <= DOUBLE_CLICK
				clicked, clickedAt = id, os.clock()
				-- The BUY button is a long way off, so a double click buys, and so does pressing
				-- the selected hexagon on a gamepad
				if twice or (selected == id and Layout.Gamepad) then
					clicked = nil -- the next purchase takes two clicks of its own
					select(id)
					buy(id)
				else
					select(id)
				end
			end)
			button.SelectionGained:Connect(function()
				select(id)
				view.Reveal(TreeNode.Place(hexes[id].Info))
			end)
		end
	end
	hexes.Hub = TreeNode.New(view.World, HUB, wire("Hub"))
	for _, node in Tree.Nodes do
		local stat = Upgrades[node.Stat]
		hexes[node.Id] = TreeNode.New(view.World, {
			Id = node.Id, At = node.At, Name = node.Name, Color = stat.Color, Model = node.Stat, Levels = node.To - node.From, Special = stat.Ability, Ability = stat.Ability,
		}, wire(node.Id))
	end

	-- Works out what is open. Cheap, so it also runs while hidden.
	local function survey()
		table.clear(open)
		for _, node in Tree.Nodes do
			local state = Tree.State(node, get)
			states[node.Id] = state
			if state == "Open" then
				table.insert(open, { Node = node, Cost = Tree.Cost(node, get), Can = false })
			end
		end
	end

	-- What the player's cash changes. Runs every second.
	local function tally()
		local cash = player:GetAttribute("Cash") or 0
		local ready = 0
		for _, entry in open do
			entry.Can = cash >= entry.Cost
			if entry.Can then
				ready += 1
			end
		end
		board.SetBadge(ready > 0)
		if not shown() then
			return
		end
		for _, entry in open do
			hexes[entry.Node.Id].Afford(entry.Can)
		end
		find.Visible = ready > 0
		find.Text = "FIND  " .. ready .. " READY"
		local entry = entryOf(selected)
		bar.Afford(entry ~= nil and entry.Can)
		rebirth.Refresh()
	end

	-- The box around the middles of the hexagons whose state counts
	local function around(counts)
		local low, high = Vector2.zero, Vector2.zero
		for id, state in states do
			if counts[state] then
				local place = TreeNode.Place(hexes[id].Info)
				low, high = low:Min(place), high:Max(place)
			end
		end
		return low, high
	end

	local function draw()
		hexes.Hub.Show("Owned", 0, 0)
		for _, node in Tree.Nodes do
			local hex = hexes[node.Id]
			local state = states[node.Id]
			local level = Tree.Level(node.Stat, get) - node.From
			local new = hex.Show(state, level, if state == "Open" then Tree.Cost(node, get) else 0)
			if new and fitted then
				hex.Pop(0.3)
			end
		end
		view.SetBounds(around({ Owned = true, Open = true, Mystery = true }))
	end

	local function fit()
		if small then
			view.Look(Vector2.zero, PHONE_ZOOM)
			return
		end
		local low, high = around({ Owned = true, Open = true })
		if not view.Fit(low - HALF, high + HALF) then
			-- Too much to read at once, so start where there is something to buy
			view.Look(TreeNode.Place(hexes[selected].Info), view.Readable)
		end
	end

	function page.Refresh()
		survey()
		if not shown() then
			tally()
			return
		end
		draw()
		tally()
		if not fitted then
			fitted = true
			view.Moved = false
			select(if states[selected] == "Open" then selected else best())
			fit()
		end
		drawBar()
	end

	function page.First()
		return hexes[best()].Button
	end

	function page.Layout(isSmall)
		if small ~= isSmall then
			small = isSmall
			view.Moved = false
		end
		local barHeight = bar.Layout(small)
		view.Canvas.Size = UDim2.new(1, 0, 1, -barHeight - (if small then 4 else 8))
		rebirth.Layout(small)
		local edge = if small then 4 else 8
		find.Position, find.Size, find.TextSize = UDim2.fromOffset(edge, edge), if small then UDim2.fromOffset(112, 30) else UDim2.fromOffset(178, 44), if small then 18 else 28
		if shown() and fitted then
			drawBar() -- it names keys
		end
	end

	view.Canvas:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		if shown() and fitted and not view.Moved then
			fit()
		end
	end)
	parent:GetPropertyChangedSignal("Visible"):Connect(function()
		if not parent.Visible then
			fitted = false
		end
	end)

	bar.Buy.Activated:Connect(function()
		buy(selected)
	end)
	find.Activated:Connect(function()
		local _, from = entryOf(selected)
		for step = 0, #open - 1 do
			local entry = open[(from + step) % #open + 1]
			if entry.Can then
				moveTo(entry.Node.Id)
				view.GoTo(TreeNode.Place(entry.Node))
				return
			end
		end
	end)

	-- What a finished hexagon opened, its own stat first
	local function after(node)
		local other
		for _, entry in open do
			if entry.Node.After == node.Id then
				if entry.Node.Stat == node.Stat then
					return entry.Node
				end
				other = other or entry.Node
			end
		end
		return other
	end

	-- A rebirth changes every stat at once, so changes are gathered and drawn together
	local bought -- node that just got a level
	local waiting = false
	local function update()
		waiting = false
		local node = bought
		bought = nil
		page.Refresh()
		if not shown() then
			return
		end
		if node then
			hexes[node.Id].Pop(1.2)
			local nextNode = if node.Id == selected and states[node.Id] == "Owned" then after(node) else nil
			if nextNode then
				moveTo(nextNode.Id)
				view.Reveal(TreeNode.Place(nextNode))
			end
		elseif states[selected] == "Hidden" then
			select("Hub")
		end
	end
	for _, stat in Upgrades.Order do
		local level = player:GetAttribute(stat)
		player:GetAttributeChangedSignal(stat):Connect(function()
			local before = level
			level = player:GetAttribute(stat)
			if before and level and level > before then
				for _, node in Tree.Nodes do
					if node.Stat == stat and level > node.From and level <= node.To then
						bought = node
					end
				end
				Sounds.Cue("Upgrade")
			end
			if not waiting then
				waiting = true
				task.defer(update)
			end
		end)
	end
	player:GetAttributeChangedSignal("Cash"):Connect(tally)
	page.Refresh()
	return page
end

return UpgradesPage
