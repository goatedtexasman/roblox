--!nonstrict
-- CrewPanel: join a friend's crew company or go back to running your own.
-- ScreenGui "CrewPanel". Fires JoinCrew(hostUserId) to join, JoinCrew(nil) to go solo.
-- Reads each player's replicated attributes CrewHostUserId and CrewSize (CrewService).

local Players = game:GetService("Players")

local Theme = require(script.Parent.Theme)
local Util = require(script.Parent.Util)
local Remotes = require(script.Parent.Remotes)
local Company = require(script.Parent.Company)

local CrewPanel = {}
CrewPanel.__index = CrewPanel

local MAX_CREW = 4

local function hostOf(p: Player): number
	local h = p:GetAttribute("CrewHostUserId")
	return if typeof(h) == "number" and h ~= 0 then h else p.UserId
end

function CrewPanel.new()
	local self = setmetatable({}, CrewPanel)
	local gui = Util.screenGui("CrewPanel", 5)
	self.gui = gui

	self.modal = Util.modal(gui, {
		title = "CREW",
		size = Vector2.new(460, 340),
		accent = Theme.Colors.Purple,
		onOpen = function()
			self:render()
		end,
	})
	local c = self.modal.content
	self.statusLabel = Util.label({ Text = "", TextSize = 16, TextWrapped = true, Size = UDim2.new(1, -130, 0, 40), Parent = c })
	self.soloButton = Util.button({
		Text = "Go solo",
		TextSize = 16,
		BackgroundColor3 = Theme.Colors.Danger,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(120, 40),
		Parent = c,
	}, function()
		Remotes.fire(Remotes.Names.JoinCrew, nil)
	end)
	self.list = Util.create("ScrollingFrame", {
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Position = UDim2.fromOffset(0, 48),
		Size = UDim2.new(1, 0, 1, -48),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		Parent = c,
	}, { Util.list(Enum.FillDirection.Vertical, 6) })

	local function maybeRender()
		if self.modal.isOpen() then
			self:render()
		end
	end
	Players.PlayerAdded:Connect(function(p)
		p.AttributeChanged:Connect(maybeRender)
		maybeRender()
	end)
	Players.PlayerRemoving:Connect(function()
		task.defer(maybeRender)
	end)
	for _, p in Players:GetPlayers() do
		p.AttributeChanged:Connect(maybeRender)
	end
	return self
end

function CrewPanel:render()
	for _, ch in self.list:GetChildren() do
		if ch:IsA("GuiObject") then
			ch:Destroy()
		end
	end
	local myHost = Company.hostUserId()
	local isHost = Company.isHost()
	self.statusLabel.Text = if isHost
		then ("You run %s (crew of %d). Up to %d players."):format(Company.getName(), Company.crewSize(), MAX_CREW)
		else ("You're working for %s."):format(Company.getName())
	self.soloButton.Visible = not isHost

	-- one row per crew host other than mine
	local hosts = {}
	for _, p in Players:GetPlayers() do
		local h = hostOf(p)
		if h == p.UserId and h ~= myHost then
			table.insert(hosts, p)
		end
	end
	table.sort(hosts, function(a, b)
		return a.DisplayName < b.DisplayName
	end)
	for i, host in hosts do
		local size = host:GetAttribute("CrewSize") or 1
		local row = Util.create("Frame", {
			BackgroundColor3 = Theme.Colors.PanelLight,
			Size = UDim2.new(1, -10, 0, 54),
			LayoutOrder = i,
			Parent = self.list,
		}, { Util.corner(), Util.stroke(3) })
		Util.label({ Text = host.DisplayName .. "'s Express", TextSize = 18, Position = UDim2.fromOffset(12, 4), Size = UDim2.new(1, -150, 0, 24), Parent = row })
		Util.label({ Text = ("Crew of %d"):format(size), TextSize = 13, Font = Theme.FontBody, TextColor3 = Theme.Colors.TextDim, Position = UDim2.fromOffset(12, 28), Size = UDim2.new(1, -150, 0, 18), Parent = row })
		local full = size >= MAX_CREW
		local btn = Util.button({
			Text = if full then "FULL" else "JOIN",
			TextSize = 18,
			BackgroundColor3 = Theme.Colors.Secondary,
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, -8, 0.5, 0),
			Size = UDim2.fromOffset(110, 42),
			Parent = row,
		}, function()
			Remotes.fire(Remotes.Names.JoinCrew, host.UserId)
		end)
		if full then
			Util.setButtonEnabled(btn, false)
		end
	end
	if #hosts == 0 then
		Util.label({ Text = "Nobody else is running a company right now. Invite a friend!", TextSize = 15, TextWrapped = true, TextColor3 = Theme.Colors.TextDim, Size = UDim2.new(1, -10, 0, 40), Parent = self.list })
	end
end

return CrewPanel
