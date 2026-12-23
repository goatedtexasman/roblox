--[[
	Aims a safe at the props around the tower and checks the cash it promises is the cash it pays.
	While a playtest runs:  node tools/studio.js run Client tests/wreck.client.lua
]]
local player = game.Players.LocalPlayer
local map = workspace.Map
local remotes = game.ReplicatedStorage.Remotes
local Format = require(game.ReplicatedStorage.Shared.Util.Format)
local screen = player.PlayerGui:WaitForChild("Drop")
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
	return ok
end
local function waitFor(seconds, condition)
	local stop = os.clock() + seconds
	repeat
		local value = condition()
		if value then
			return value
		end
		task.wait()
	until os.clock() > stop
	return nil
end
local function go(position, look)
	player.Character:PivotTo(CFrame.lookAt(position, position + look))
end
local function glowing()
	local n = 0
	for _, child in workspace:GetChildren() do
		if child.Name == "WreckGlow" and child.Enabled and child.Adornee then
			n += 1
		end
	end
	return n
end

waitFor(40, function() return player:GetAttribute("Plot") end)
go(map.Yard.Rusty.Position + Vector3.new(0, 4, 7), Vector3.new(0, 0, -1))
task.wait(0.5)
local prompt = map.Yard.Rusty.SafePrompt
prompt:InputHoldBegin()
task.wait(prompt.HoldDuration + 0.3)
prompt:InputHoldEnd()
if not check("grab a safe", waitFor(2, function() return player:GetAttribute("Carrying") == "Safe" end)) then
	return table.concat(results, "\n")
end
check("nothing glows on the ground", glowing() == 0)

-- Walk round the edge of floor 1 until something is in range
local aimed, spots = false, 0
for degrees = 0, 355, 5 do
	local look = CFrame.Angles(0, math.rad(degrees), 0).LookVector
	local out = look * (24 / math.max(math.abs(look.X), math.abs(look.Z)))
	go(Vector3.new(out.X, 48.5, out.Z), look)
	task.wait(0.15)
	if glowing() > 0 then
		spots += 1
		if spots == 2 then -- the first may be half out of range
			aimed = true
			break
		end
	end
end
if check("a prop glows gold", aimed, glowing()) then
	task.wait(0.4)
	local promise, count = screen.Info.Text, glowing()
	local before = player:GetAttribute("Cash")
	local smashed
	local connection = remotes.Smashed.OnClientEvent:Connect(function(info)
		if info.OwnerId == player.UserId then
			smashed = info
		end
	end)
	remotes.DropSafe:FireServer()
	waitFor(6, function() return smashed end)
	connection:Disconnect()
	if check("it smashes", smashed) then
		check("it wrecks what glowed", #smashed.Wrecked == count, #smashed.Wrecked .. " of " .. count)
		local pay = #smashed.Wrecked * (smashed.WreckCash or 0)
		check("it pays what it promised", pay > 0 and promise:find("+" .. Format.Cash(pay), 1, true) ~= nil, promise .. ", paid " .. pay)
		check("the cash arrives", waitFor(2, function() return player:GetAttribute("Cash") >= before + pay end))
		check("it floats up from the wreck", waitFor(1, function() return workspace:FindFirstChild("WreckCash") end))
		check("it goes away", waitFor(4, function() return not workspace:FindFirstChild("WreckCash") end))
	end
	check("the glow stops", waitFor(2, function() return glowing() == 0 end))
end
return table.concat(results, "\n")
