-- The hands of each pretend player in "node tools/studio.js two". tests/two.server.lua gives the orders.
local remote = game:GetService("ReplicatedStorage"):WaitForChild("TwoPlayerTest")
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local toasts, sounds = {}, {}
local remotes = game:GetService("ReplicatedStorage"):WaitForChild("Remotes")
remotes:WaitForChild("Toast").OnClientEvent:Connect(function(text) table.insert(toasts, text) end)
remotes:WaitForChild("Sound").OnClientEvent:Connect(function(name) table.insert(sounds, name) end)

-- How high another player's right hand gets, as this client sees it
local function handOf(other)
	local character = other.Character
	return character.HumanoidRootPart.CFrame:PointToObjectSpace(character.RightHand.Position)
end

local ORDERS = {
	go = function(position, look)
		player.Character:PivotTo(CFrame.lookAt(position, Vector3.new(look.X, position.Y, look.Z)))
	end,
	use = function(prompt)
		-- Until it goes off, like a person would. A fixed time let go too early when Studio hitched.
		local done = false
		local connection = prompt.Triggered:Connect(function() done = true end)
		prompt:InputHoldBegin()
		local stop = os.clock() + prompt.HoldDuration + 1.5
		repeat task.wait() until done or os.clock() > stop
		connection:Disconnect()
		prompt:InputHoldEnd()
	end,
	hold = function(prompt, seconds) -- let go after this long
		prompt:InputHoldBegin()
		task.wait(seconds)
		prompt:InputHoldEnd()
	end,
	seconds = function(prompt) return prompt.HoldDuration end,
	pet = function(id) -- buys it if needed; "" sends it home
		if id ~= "" and player:GetAttribute("Pet_" .. id) ~= true then
			remotes.BuyPet:FireServer(id)
		else
			remotes.ChoosePet:FireServer(id)
		end
	end,
	force = function(prompt) -- like a cheater, who can switch on a prompt that isn't for them
		prompt.Enabled = true
		prompt:InputHoldBegin()
		task.wait(prompt.HoldDuration + 0.3)
		prompt:InputHoldEnd()
		prompt.Enabled = false
	end,
	drop = function() remotes.DropSafe:FireServer() end,
	enabled = function(prompt) return prompt.Enabled end,
	swing = function()
		local pan = player.Backpack:FindFirstChild("Frying Pan") or player.Character:FindFirstChild("Frying Pan")
		player.Character.Humanoid:EquipTool(pan)
		task.wait(0.3)
		pan:Activate()
	end,
	watch = function(other, seconds) -- furthest the hand moved, and how high it was at the end
		local from, far = handOf(other), 0
		local stop = os.clock() + seconds
		repeat
			far = math.max(far, (handOf(other) - from).Magnitude)
			task.wait()
		until os.clock() > stop
		return far, handOf(other).Y
	end,
	heard = function()
		local t, s = toasts, sounds
		toasts, sounds = {}, {}
		return t, s
	end,
	leave = function() task.defer(function() game:GetService("StudioTestService"):LeaveTest() end) end,
}
remote.OnClientInvoke = function(order, ...)
	return ORDERS[order](...)
end
player:SetAttribute("AgentReady", true)
remote.AgentReady:FireServer()
