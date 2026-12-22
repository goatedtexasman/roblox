-- Someone is robbing your base: the screen edge pulses red and the thief glows through walls
-- until they drop the loot, get it home or leave.
-- There is no remote for this, so it reads the server's toast: "<name> is stealing your <item>!"
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Remotes = require(game:GetService("ReplicatedStorage").Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Edge = require(script.Parent.Parent.UI.Edge)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local AlertController = {}
local MAX_SECONDS = 90
local thieves = {} -- [player] = { Item, Until, Highlight }

local function findThief(displayName, item)
	for _, other in Players:GetPlayers() do
		if other ~= Players.LocalPlayer and other.DisplayName == displayName and other:GetAttribute("CarryName") == item then
			return other
		end
	end
	return nil
end

-- The root part of someone running off with your loot, for the guide line
function AlertController.ThiefRoot()
	for thief in thieves do
		local root = thief.Character and thief.Character:FindFirstChild("HumanoidRootPart")
		if root then
			return root, thief
		end
	end
	return nil
end

function AlertController.Start()
	local edge = Edge.New("AlertEdge", Color3.fromRGB(255, 30, 30))
	local pulseUntil = 0 -- for when the thief can't be found by name

	local function forget(thief)
		thieves[thief].Highlight:Destroy()
		thieves[thief] = nil
	end

	Remotes.Toast.OnClientEvent:Connect(function(text)
		if type(text) ~= "string" then
			return
		end
		local name, item = text:match("^(.+) is stealing your (.-)!")
		if not name then
			return
		end
		pulseUntil = os.clock() + 4
		task.spawn(function()
			for _ = 1, 3 do
				Sounds.Play(Sounds.Tick, 2, 1.7)
				task.wait(0.14)
				Sounds.Play(Sounds.Tick, 2, 1.2)
				task.wait(0.14)
			end
		end)
		-- The thief's attributes can arrive just after the toast
		for _ = 1, 10 do
			local thief = findThief(name, item)
			if thief then
				if thieves[thief] then
					forget(thief)
				end
				local highlight = Instance.new("Highlight")
				highlight.FillColor, highlight.OutlineColor = Theme.Red, Theme.White
				highlight.FillTransparency = 0.5
				highlight.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
				highlight.Adornee = thief.Character
				highlight.Parent = workspace
				thieves[thief] = { Item = item, Until = os.clock() + MAX_SECONDS, Highlight = highlight }
				return
			end
			task.wait(0.1)
		end
	end)

	local showing = false
	RunService.RenderStepped:Connect(function()
		local now = os.clock()
		for thief, state in thieves do
			if not thief.Parent or thief:GetAttribute("CarryName") ~= state.Item or now > state.Until then
				forget(thief)
			elseif state.Highlight.Adornee ~= thief.Character then
				state.Highlight.Adornee = thief.Character
			end
		end
		if next(thieves) or now < pulseUntil then
			showing = true
			edge:SetStrength(0.5 + 0.3 * math.sin(now * 7))
		elseif showing then
			showing = false
			edge:Flash(0.4, 0.4)
		end
	end)
end

return AlertController
