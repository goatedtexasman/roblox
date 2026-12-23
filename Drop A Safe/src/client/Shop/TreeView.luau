--[[
	The window you look at the upgrade tree through: drag to move, wheel or pinch to zoom.
	Put things in view.World, where { 0, 0 } is the middle of the tree.
	It is a CanvasGroup because ClipsDescendants does not cut off rotated frames, and hexagons are
	made of those. A CanvasGroup draws into a picture of its own size, so nothing gets past its edge.
]]
local ContextActionService = game:GetService("ContextActionService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Theme = require(script.Parent.Parent.UI.Theme)

local TreeView = {}
local ZOOM_MIN, ZOOM_MAX = 0.3, 1.6
local READABLE = 0.62 -- going to a hexagon zooms in to at least this
local DRAG_START = 8 -- pixels; less is a click
local GLIDE = TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local MOUSE = Enum.UserInputType.MouseButton1
local TOUCH = Enum.UserInputType.Touch

local function flat(position)
	return Vector2.new(position.X, position.Y)
end

-- shown() tells if the page is on screen. All input is ignored while it is not.
function TreeView.New(props, shown)
	local canvas = Theme.New("CanvasGroup", props, { Theme.Corner() })
	canvas.Active = true
	local world = Theme.New("Frame", { Name = "World", Parent = canvas, BackgroundTransparency = 1, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new() })
	local scale = Theme.New("UIScale", { Parent = world })
	-- Moved: the player has their own view now, so don't fit the tree again
	local view = { Canvas = canvas, World = world, Moved = false }

	local at, zoom = Vector2.zero, 1 -- the spot in the tree that is in the middle of the window
	local low, high = Vector2.zero, Vector2.zero -- at stays between these
	local glides = {}
	local held = {} -- where each finger, or "Mouse", was last seen
	local dragged = false

	local function apply(glide)
		zoom = math.clamp(zoom, ZOOM_MIN, ZOOM_MAX)
		at = Vector2.new(math.clamp(at.X, low.X, high.X), math.clamp(at.Y, low.Y, high.Y))
		local position = UDim2.new(0.5, -at.X * zoom, 0.5, -at.Y * zoom)
		if glide then
			glides = { TweenService:Create(world, GLIDE, { Position = position }), TweenService:Create(scale, GLIDE, { Scale = zoom }) }
			for _, tween in glides do
				tween:Play()
			end
		else
			world.Position, scale.Scale = position, zoom
		end
	end

	-- Ends a glide where it is now
	local function stop()
		local gliding = false
		for _, tween in glides do
			gliding = gliding or tween.PlaybackState == Enum.PlaybackState.Playing
			tween:Cancel()
		end
		glides = {}
		if gliding then
			zoom = scale.Scale
			at = -Vector2.new(world.Position.X.Offset, world.Position.Y.Offset) / zoom
		end
	end

	-- Zooms and keeps what is under this point of the screen where it is
	local function zoomAt(point, factor)
		local offset = point - (canvas.AbsolutePosition + canvas.AbsoluteSize / 2)
		local after = math.clamp(zoom * factor, ZOOM_MIN, ZOOM_MAX)
		at += offset / zoom - offset / after
		zoom = after
		apply()
	end

	local function move(key, now)
		local before = held[key]
		local other
		for finger, position in held do
			if finger ~= key then
				other = position
			end
		end
		if not dragged then
			if not other and (now - before).Magnitude < DRAG_START then
				return
			end
			dragged, view.Moved = true, true
			stop()
		end
		held[key] = now
		if other then
			at -= (now - before) / 2 / zoom
			zoomAt((now + other) / 2, (now - other).Magnitude / math.max((before - other).Magnitude, 1))
		else
			at -= (now - before) / zoom
			apply()
		end
	end

	-- Buttons swallow input, so the ones in the tree pass theirs on to this
	function view.Begin(input)
		local kind = input.UserInputType
		if (kind ~= MOUSE and kind ~= TOUCH) or input.UserInputState ~= Enum.UserInputState.Begin or not shown() then
			return
		end
		for finger in held do
			if finger ~= "Mouse" and finger.UserInputState == Enum.UserInputState.End then
				held[finger] = nil -- its end was missed
			end
		end
		if kind == MOUSE or next(held) == nil then
			dragged = false
		end
		held[if kind == MOUSE then "Mouse" else input] = flat(input.Position)
	end
	canvas.InputBegan:Connect(view.Begin)

	-- For a button's Activated: false if it was the end of a drag
	function view.IsClick(input)
		return not (dragged and input and (input.UserInputType == MOUSE or input.UserInputType == TOUCH))
	end

	local function over(position)
		local corner = flat(position) - canvas.AbsolutePosition
		return corner.X >= 0 and corner.Y >= 0 and corner.X <= canvas.AbsoluteSize.X and corner.Y <= canvas.AbsoluteSize.Y
	end

	UserInputService.InputChanged:Connect(function(input)
		if not shown() then
			table.clear(held)
			return
		end
		local kind = input.UserInputType
		if kind == Enum.UserInputType.MouseWheel then
			if over(input.Position) then
				stop()
				view.Moved = true
				zoomAt(flat(input.Position), 1.15 ^ input.Position.Z)
			end
		elseif kind == Enum.UserInputType.MouseMovement and held.Mouse then
			if UserInputService:IsMouseButtonPressed(MOUSE) then
				move("Mouse", flat(input.Position))
			else
				held.Mouse = nil -- let go outside the game window
			end
		elseif kind == TOUCH and held[input] then
			move(input, flat(input.Position))
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		held[if input.UserInputType == MOUSE then "Mouse" else input] = nil
	end)
	-- Keeps the wheel from zooming the game's camera as well
	ContextActionService:BindActionAtPriority("UpgradeTreeWheel", function(_, _, input)
		return if shown() and over(input.Position) then Enum.ContextActionResult.Sink else Enum.ContextActionResult.Pass
	end, false, Enum.ContextActionPriority.High.Value + 1, Enum.UserInputType.MouseWheel)

	-- How far the middle of the window may go
	function view.SetBounds(from, to)
		low, high = from, to
	end

	function view.Look(point, newZoom)
		stop()
		at, zoom = point, newZoom
		apply()
	end

	-- Shows this whole box, no closer than zoom 1. Returns false, and does nothing, if that would
	-- make it unreadable.
	function view.Fit(from, to)
		local room, size = canvas.AbsoluteSize, to - from
		local fits = math.min(room.X / size.X, room.Y / size.Y)
		if fits < READABLE then
			return false
		end
		view.Look((from + to) / 2, math.min(fits, 1))
		return true
	end

	function view.GoTo(point)
		stop()
		view.Moved = true
		at, zoom = point, math.max(zoom, READABLE)
		apply(true)
	end

	-- GoTo, unless a hexagon there is in full view already
	function view.Reveal(point)
		local offset = (point - at) * zoom
		local room = canvas.AbsoluteSize / 2 - Vector2.new(75, 65) * zoom
		if zoom < READABLE or math.abs(offset.X) > room.X or math.abs(offset.Y) > room.Y then
			view.GoTo(point)
		end
	end

	view.Readable = READABLE
	return view
end

return TreeView
