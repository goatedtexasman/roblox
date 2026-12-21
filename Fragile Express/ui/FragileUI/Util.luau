--!nonstrict
-- Util: tiny helpers for building GUIs in code, tweening, number formatting,
-- viewport scaling and one-at-a-time modal windows.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local Theme = require(script.Parent.Theme)

local Util = {}

local function merge(base, extra)
	local t = table.clone(base)
	if extra then
		for k, v in extra do
			t[k] = v
		end
	end
	return t
end
Util.merge = merge

-- Util.create("Frame", { Size = ..., Parent = ... }, { child1, child2 })
function Util.create(className: string, props: { [string]: any }?, children: { Instance }?): any
	local inst = Instance.new(className)
	local parent = nil
	if props then
		for k, v in props do
			if k == "Parent" then
				parent = v
			else
				(inst :: any)[k] = v
			end
		end
	end
	if children then
		for _, child in children do
			child.Parent = inst
		end
	end
	if parent then
		inst.Parent = parent
	end
	return inst
end

function Util.corner(radius: UDim?)
	return Util.create("UICorner", { CornerRadius = radius or Theme.Corner })
end

function Util.stroke(thickness: number?, color: Color3?, borderMode: boolean?)
	return Util.create("UIStroke", {
		Thickness = thickness or 3,
		Color = color or Theme.Colors.Stroke,
		ApplyStrokeMode = if borderMode == false then Enum.ApplyStrokeMode.Contextual else Enum.ApplyStrokeMode.Border,
	})
end

function Util.padding(px: number)
	local u = UDim.new(0, px)
	return Util.create("UIPadding", { PaddingTop = u, PaddingBottom = u, PaddingLeft = u, PaddingRight = u })
end

function Util.list(direction: Enum.FillDirection?, gap: number?, hAlign: Enum.HorizontalAlignment?, vAlign: Enum.VerticalAlignment?)
	return Util.create("UIListLayout", {
		FillDirection = direction or Enum.FillDirection.Vertical,
		Padding = UDim.new(0, gap or 6),
		HorizontalAlignment = hAlign or Enum.HorizontalAlignment.Left,
		VerticalAlignment = vAlign or Enum.VerticalAlignment.Top,
		SortOrder = Enum.SortOrder.LayoutOrder,
	})
end

-- Outlined cartoony text label.
-- Extra (non-Instance) options: NoStroke = true, StrokeThickness = number.
function Util.label(props: { [string]: any }, children: { Instance }?)
	local noStroke = props.NoStroke == true
	local strokeThickness = props.StrokeThickness or 2
	props = table.clone(props)
	props.NoStroke = nil
	props.StrokeThickness = nil
	local lbl = Util.create("TextLabel", merge({
		BackgroundTransparency = 1,
		Font = Theme.Font,
		TextColor3 = Theme.Colors.Text,
		TextSize = 20,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Center,
		Size = UDim2.new(1, 0, 0, 24),
	}, props), children)
	if not noStroke then
		Util.create("UIStroke", {
			Thickness = strokeThickness,
			Color = Theme.Colors.Stroke,
			ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual,
			Parent = lbl,
		})
	end
	return lbl
end

-- Chunky button with a squish on press. Works for mouse, touch and gamepad via Activated.
function Util.button(props: { [string]: any }, onActivated: (() -> ())?)
	local color = props.BackgroundColor3 or Theme.Colors.Primary
	local btn = Util.create("TextButton", merge({
		AutoButtonColor = false,
		BackgroundColor3 = color,
		Font = Theme.Font,
		TextColor3 = Theme.Colors.Text,
		TextSize = 20,
		Size = UDim2.fromOffset(140, 48),
		Text = "Button",
	}, props))
	btn:SetAttribute("BaseColor", color)
	Util.corner(UDim.new(0, 12)).Parent = btn
	Util.stroke(3).Parent = btn
	Util.create("UIStroke", { Thickness = 2, Color = Theme.Colors.Stroke, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual, Parent = btn })
	local press = Util.create("UIScale", { Name = "PressScale", Parent = btn })

	btn.MouseButton1Down:Connect(function()
		if btn.Active then
			Util.tween(press, 0.08, { Scale = 0.92 })
		end
	end)
	local function release()
		Util.tween(press, 0.15, { Scale = 1 }, Enum.EasingStyle.Back)
	end
	btn.MouseButton1Up:Connect(release)
	btn.MouseLeave:Connect(release)
	if onActivated then
		btn.Activated:Connect(function()
			if btn.Active then
				onActivated()
			end
		end)
	end
	return btn
end

function Util.setButtonEnabled(btn: GuiButton, enabled: boolean, disabledColor: Color3?)
	btn.Active = enabled
	btn.AutoButtonColor = false
	local base = btn:GetAttribute("BaseColor") or btn.BackgroundColor3
	btn.BackgroundColor3 = if enabled then base else (disabledColor or Theme.Colors.Disabled)
end

function Util.setButtonColor(btn: GuiButton, color: Color3)
	btn:SetAttribute("BaseColor", color)
	if btn.Active then
		btn.BackgroundColor3 = color
	end
end

function Util.tween(inst: Instance, time: number, goals: { [string]: any }, style: Enum.EasingStyle?, dir: Enum.EasingDirection?)
	local t = TweenService:Create(inst, TweenInfo.new(time, style or Enum.EasingStyle.Quad, dir or Enum.EasingDirection.Out), goals)
	t:Play()
	return t
end

-- 1234567 -> "1,234,567"
function Util.commas(n: number): string
	local negative = n < 0
	local s = tostring(math.floor(math.abs(n)))
	local out = (s:reverse():gsub("(%d%d%d)", "%1,")):reverse()
	if out:sub(1, 1) == "," then
		out = out:sub(2)
	end
	return (if negative then "-" else "") .. out
end

-- Short cash text: $950, $12,400, $1.2M
function Util.formatCash(n: number): string
	local a = math.abs(n)
	local sign = if n < 0 then "-" else ""
	if a >= 1e9 then
		return string.format("%s$%.1fB", sign, a / 1e9)
	elseif a >= 1e6 then
		return string.format("%s$%.1fM", sign, a / 1e6)
	elseif a >= 1e5 then
		return string.format("%s$%dK", sign, math.floor(a / 1e3))
	end
	return sign .. "$" .. Util.commas(a)
end

function Util.formatTime(seconds: number): string
	seconds = math.max(0, math.ceil(seconds))
	return string.format("%d:%02d", seconds // 60, seconds % 60)
end

---------------------------------------------------------------------------
-- Viewport scaling: every top-level panel gets a UIScale that follows the screen size.
---------------------------------------------------------------------------
local scales: { UIScale } = {}

local function computeScale(): number
	local cam = workspace.CurrentCamera
	local vp = if cam then cam.ViewportSize else Theme.ReferenceSize
	local s = math.min(vp.X / Theme.ReferenceSize.X, vp.Y / Theme.ReferenceSize.Y)
	return math.clamp(s, Theme.MinScale, Theme.MaxScale)
end
Util.computeScale = computeScale

local function refreshScales()
	local s = computeScale()
	for i = #scales, 1, -1 do
		local sc = scales[i]
		if sc.Parent then
			sc.Scale = s
		else
			table.remove(scales, i)
		end
	end
end

local camConn: RBXScriptConnection? = nil
local function hookCamera()
	if camConn then
		camConn:Disconnect()
	end
	local cam = workspace.CurrentCamera
	if cam then
		camConn = cam:GetPropertyChangedSignal("ViewportSize"):Connect(refreshScales)
	end
	refreshScales()
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(hookCamera)
hookCamera()

function Util.autoScale(inst: GuiObject): UIScale
	local sc = Util.create("UIScale", { Name = "ViewportScale", Scale = computeScale(), Parent = inst })
	table.insert(scales, sc)
	return sc
end

function Util.screenGui(name: string, displayOrder: number): ScreenGui
	local player = Players.LocalPlayer
	local playerGui = player:WaitForChild("PlayerGui")
	local old = playerGui:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	return Util.create("ScreenGui", {
		Name = name,
		ResetOnSpawn = false,
		IgnoreGuiInset = false,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		DisplayOrder = displayOrder,
		Parent = playerGui,
	})
end

---------------------------------------------------------------------------
-- Modals: centered panel with header + close button. Only one exclusive modal is open at a time.
---------------------------------------------------------------------------
local currentModal = nil

export type Modal = {
	root: Frame,
	panel: Frame,
	content: Frame,
	header: Frame,
	titleLabel: TextLabel,
	open: () -> (),
	close: () -> (),
	toggle: () -> (),
	isOpen: () -> boolean,
}

function Util.modal(gui: ScreenGui, opts: {
	title: string,
	size: Vector2,
	accent: Color3?,
	closable: boolean?, -- default true
	exclusive: boolean?, -- default true
	onOpen: (() -> ())?,
	onClose: (() -> ())?,
}): Modal
	local accent = opts.accent or Theme.Colors.Primary
	local closable = opts.closable ~= false
	local exclusive = opts.exclusive ~= false

	local root = Util.create("Frame", {
		Name = opts.title:gsub("%s", "") .. "Modal",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		Visible = false,
		Parent = gui,
	})
	local backdrop = Util.create("TextButton", {
		Name = "Backdrop",
		Text = "",
		AutoButtonColor = false,
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 1,
		Parent = root,
	})
	local panel = Util.create("Frame", {
		Name = "Panel",
		Active = true, -- sink clicks so they don't hit the backdrop
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(opts.size.X, opts.size.Y),
		BackgroundColor3 = Theme.Colors.Panel,
		ZIndex = 2,
		Parent = root,
	}, { Util.corner(UDim.new(0, 18)), Util.stroke(4) })
	Util.autoScale(panel)

	local header = Util.create("Frame", {
		Name = "Header",
		BackgroundColor3 = accent,
		Size = UDim2.new(1, 0, 0, 52),
		Parent = panel,
	}, { Util.corner(UDim.new(0, 18)) })
	-- square off the header's bottom corners
	Util.create("Frame", {
		BackgroundColor3 = accent,
		BorderSizePixel = 0,
		Position = UDim2.new(0, 0, 1, -18),
		Size = UDim2.new(1, 0, 0, 18),
		Parent = header,
	})
	local titleLabel = Util.label({
		Name = "Title",
		Text = opts.title,
		TextSize = 30,
		TextXAlignment = Enum.TextXAlignment.Center,
		Size = UDim2.new(1, -120, 1, 0),
		Position = UDim2.fromOffset(60, 0),
		ZIndex = 2,
		StrokeThickness = 3,
		Parent = header,
	})

	local content = Util.create("Frame", {
		Name = "Content",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(0, 52),
		Size = UDim2.new(1, 0, 1, -52),
		Parent = panel,
	}, { Util.padding(12) })

	local modal = {} :: any
	modal.root = root
	modal.panel = panel
	modal.content = content
	modal.header = header
	modal.titleLabel = titleLabel
	local isOpen = false

	function modal.isOpen()
		return isOpen
	end

	function modal.open()
		if exclusive then
			if currentModal and currentModal ~= modal then
				currentModal.close()
			end
			currentModal = modal
		end
		if isOpen then
			return
		end
		isOpen = true
		root.Visible = true
		backdrop.BackgroundTransparency = 1
		Util.tween(backdrop, 0.2, { BackgroundTransparency = 0.45 })
		panel.Position = UDim2.fromScale(0.5, 0.58)
		Util.tween(panel, 0.3, { Position = UDim2.fromScale(0.5, 0.5) }, Enum.EasingStyle.Back)
		if opts.onOpen then
			task.spawn(opts.onOpen)
		end
	end

	function modal.close()
		if not isOpen then
			return
		end
		isOpen = false
		if currentModal == modal then
			currentModal = nil
		end
		root.Visible = false
		if opts.onClose then
			task.spawn(opts.onClose)
		end
	end

	function modal.toggle()
		if isOpen then
			modal.close()
		else
			modal.open()
		end
	end

	if closable then
		local closeBtn = Util.button({
			Name = "Close",
			Text = "X",
			TextSize = 26,
			BackgroundColor3 = Theme.Colors.Danger,
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, -8, 0.5, 0),
			Size = UDim2.fromOffset(44, 44),
			ZIndex = 3,
		}, modal.close)
		closeBtn.Parent = header
		backdrop.Activated:Connect(modal.close)
	end

	return modal :: Modal
end

---------------------------------------------------------------------------
-- leaderstats helpers
---------------------------------------------------------------------------
function Util.waitForStat(statName: string): ValueBase
	local player = Players.LocalPlayer
	local stats = player:WaitForChild("leaderstats")
	return stats:WaitForChild(statName) :: ValueBase
end

function Util.getStat(statName: string): number
	local stats = Players.LocalPlayer:FindFirstChild("leaderstats")
	local v = stats and stats:FindFirstChild(statName)
	return if v then (v :: any).Value else 0
end

return Util
