-- Which kind of screen we are on, so every UI can place itself.
--   Layout.Touch    fingers: keep the thumbstick (bottom left) and jump button (bottom right) clear
--   Layout.Gamepad  show gamepad buttons in hints
--   Layout.Small    phone-sized window, with any input
-- Layout.Bind(callback) runs the callback now and again whenever any of them changes.
local UserInputService = game:GetService("UserInputService")

local Layout = { Touch = false, Gamepad = false, Small = false }
local SMALL_SIDE = 500
local callbacks = {}
local ready = false
local sizeConnection

local function preferredInput()
	-- PreferredInput is fairly new, so fall back to the last thing the player used
	local ok, preferred = pcall(function()
		return UserInputService.PreferredInput.Name
	end)
	if ok then
		return preferred
	end
	local last = UserInputService:GetLastInputType()
	if last.Name:find("Gamepad") then
		return "Gamepad"
	elseif last == Enum.UserInputType.Touch or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) then
		return "Touch"
	end
	return "KeyboardAndMouse"
end

local function update()
	local preferred = preferredInput()
	local touch, gamepad = preferred == "Touch", preferred == "Gamepad"
	local small = Layout.Small
	local camera = workspace.CurrentCamera
	-- The size is 1x1 until the window exists
	if camera and camera.ViewportSize.X > 10 then
		small = math.min(camera.ViewportSize.X, camera.ViewportSize.Y) < SMALL_SIDE
	end
	if ready and touch == Layout.Touch and gamepad == Layout.Gamepad and small == Layout.Small then
		return
	end
	ready = true
	Layout.Touch, Layout.Gamepad, Layout.Small = touch, gamepad, small
	for _, callback in callbacks do
		callback()
	end
end

local function watchCamera()
	if sizeConnection then
		sizeConnection:Disconnect()
		sizeConnection = nil
	end
	local camera = workspace.CurrentCamera
	if camera then
		sizeConnection = camera:GetPropertyChangedSignal("ViewportSize"):Connect(update)
	end
	update()
end

function Layout.Bind(callback)
	table.insert(callbacks, callback)
	callback()
end

-- What to print on a key cap: "F" on a keyboard, "B" on a gamepad, nil on touch
function Layout.Key(key, gamepadButton)
	if Layout.Touch then
		return nil
	end
	return if Layout.Gamepad then gamepadButton else key
end

pcall(function()
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(update)
end)
UserInputService.LastInputTypeChanged:Connect(update)
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watchCamera)
watchCamera()

return Layout
