--[[
	Arms, the heave, the pan swing and the leaderboard.
	While a playtest runs:  node tools/studio.js run Client tests/moves.client.lua
	Prints one PASS / FAIL line per step. It only sees the local player, so other players' moves
	need a test with two people.
]]
local RunService = game:GetService("RunService")
local player = game.Players.LocalPlayer
local map = workspace.Map
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
end
local function waitFor(seconds, condition)
	local stop = os.clock() + seconds
	repeat
		local value = condition()
		if value then return value end
		task.wait(0.05)
	until os.clock() > stop
	return nil
end
local function go(position, facing)
	player.Character:PivotTo(CFrame.lookAt(position, position + (facing or Vector3.new(0, 0, -1))))
	task.wait(0.35)
end
local function use(prompt)
	-- Until it goes off, like a person would. A fixed time let go too early when Studio hitched.
	local done = false
	local connection = prompt.Triggered:Connect(function() done = true end)
	prompt:InputHoldBegin()
	local stop = os.clock() + prompt.HoldDuration + 1.5
	repeat task.wait() until done or os.clock() > stop
	connection:Disconnect()
	prompt:InputHoldEnd()
end
waitFor(40, function() return player:GetAttribute("Plot") end)
local character = player.Character
local root = character.HumanoidRootPart
-- Where a hand is compared to the body: Y is up, -Z is in front
local function hand(side)
	return root.CFrame:PointToObjectSpace(character[side .. "Hand"].Position)
end
-- Lowest and highest value of something while an action plays
local function watch(seconds, read, action)
	local low, high = math.huge, -math.huge
	local connection = RunService.PostSimulation:Connect(function()
		local value = read()
		low, high = math.min(low, value), math.max(high, value)
	end)
	action()
	task.wait(seconds)
	connection:Disconnect()
	return low, high
end

check("R15 body", character:FindFirstChild("RightUpperArm") ~= nil)
check("arms start down", hand("Right").Y < 0.5, hand("Right"))

go(map.Yard.Rusty.Position + Vector3.new(0, 4, 7))
use(map.Yard.Rusty.SafePrompt)
task.wait(0.6)
local safe
for _, child in character:GetChildren() do
	if child:IsA("Model") and child.Name == player:GetAttribute("CarryName") then safe = child end
end
-- Space between the top of each hand and the bottom of the safe
local function gap(side)
	return root.CFrame:PointToObjectSpace(safe.PrimaryPart.Position).Y - 2.8 - hand(side).Y - character[side .. "Hand"].Size.Y / 2
end
check("both hands touch the safe", math.abs(gap("Right")) < 0.35 and math.abs(gap("Left")) < 0.35, string.format("gaps %.2f %.2f", gap("Right"), gap("Left")))

go(map.Tower.Floor1.Position + Vector3.new(24, 4, 0), Vector3.new(1, 0, 0))
local _, reach = watch(1.2, function() return -hand("Right").Z end, function()
	game.ReplicatedStorage.Remotes.DropSafe:FireServer()
end)
check("arms throw forward", reach > 1.5, string.format("reached %.2f", reach))
task.wait(0.5)
check("arms come back down", hand("Right").Y < 0.5, hand("Right"))

local pan = player.Backpack:FindFirstChild("Frying Pan")
character.Humanoid:EquipTool(pan)
task.wait(0.5)
local low, high = watch(0.6, function() return hand("Right").Y end, function() pan:Activate() end)
check("pan swings", high - low > 1.2, string.format("hand moved %.2f studs", high - low))
check("server counts the swing", waitFor(2, function() return (pan:GetAttribute("Swings") or 0) > 0 end), pan:GetAttribute("Swings"))
character.Humanoid:UnequipTools()

local gui = map.Leaderboard.Board.SurfaceGui
check("rich list shows me", waitFor(8, function()
	for _, row in gui.Cash:GetChildren() do
		if row:IsA("Frame") and row.Player.Text == player.DisplayName and row.Value.Text ~= "" then return true end
	end
	return nil
end), gui.Cash.Row1.Player.Text .. " " .. gui.Cash.Row1.Value.Text)
local reborn = (player:GetAttribute("Rebirths") or 0) > 0
check("rebirth list matches", (gui.Rebirths.Row1.Player.Text ~= "") == reborn, gui.Rebirths.Row1.Player.Text)
return table.concat(results, "\n")
