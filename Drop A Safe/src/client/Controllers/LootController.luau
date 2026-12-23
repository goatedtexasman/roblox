-- Loot on the ground and on pedestals turns and bobs, new drops pop out of the wreck, and rare
-- loot sparkles. Freshly smashed loot stays invisible until its RevealAt, while Effects/LootRoll plays
-- in its place. Only on this screen: the server's copy never moves.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Reveal = require(Shared.Config.Reveal)
local Layout = require(script.Parent.Parent.UI.Layout)
local Burst = require(script.Parent.Parent.Effects.Burst)
local LootRoll = require(script.Parent.Parent.Effects.LootRoll)

local LootController = {}
local player = Players.LocalPlayer
local VIEW_DISTANCE = 170
local POP_SECONDS = 0.5
local POP_HEIGHT = 5
local tracked = {} -- [model] = { Root, Base, Phase, Born?, Hidden?, Bare?, Rainbow? }
local unveiled = {} -- [RevealAt] = true for loot shown early on this screen

local function track(model, isNew)
	local root = model:IsA("Model") and model.PrimaryPart
	if tracked[model] or not root or not root.Anchored then
		return
	end
	tracked[model] = { Root = root, Base = root.CFrame, Phase = math.random() * 6, Born = if isNew then os.clock() else nil }
end

local function sparkle(model)
	local item = LootConfig.ById[model:GetAttribute("LootId") or ""]
	local rarity = item and LootConfig.RarityById[item.Rarity]
	local rank = rarity and table.find(LootConfig.Rarities, rarity) or 1
	if rank < 3 or not model.PrimaryPart then
		return
	end
	local emitter = Burst.Emitter({
		Texture = Burst.Sparkle, Color = ColorSequence.new(rarity.Color), LightEmission = 1, LightInfluence = 0,
		Size = NumberSequence.new(0.8 + rank * 0.1, 0), Lifetime = NumberRange.new(0.7, 1.3), Speed = NumberRange.new(3, 6),
		SpreadAngle = Vector2.new(180, 180), Rate = rank * (if Layout.Touch then 2 else 4),
	})
	emitter.Enabled = true
	emitter.Parent = model.PrimaryPart
	if rank >= Reveal.RainbowRank then
		local glow = Instance.new("Highlight")
		glow.FillTransparency = 0.75
		glow.DepthMode = Enum.HighlightDepthMode.Occluded
		glow.Parent = model
		tracked[model].Rainbow = glow
	end
end

local function secret(model)
	local revealAt = model:GetAttribute("RevealAt")
	return revealAt ~= nil and not unveiled[revealAt] and workspace:GetServerTimeNow() < revealAt
end

-- hidden: still a mystery, nothing shows. bare: only the loot, because in the cutscene the sign on
-- screen says the rest. Loot of another player gets no light beam and no prompt: only they can take it.
local function dress(model, hidden, bare)
	local owner = model:GetAttribute("OwnerId")
	local mine = owner == nil or owner == player.UserId
	for _, thing in model:GetDescendants() do
		if thing:IsA("BasePart") then
			local gone = hidden or (thing.Name == "Beam" and (bare or not mine))
			thing.LocalTransparencyModifier = if gone then 1 else 0
		elseif thing:IsA("BillboardGui") then
			thing.Enabled = not hidden and not bare
		elseif thing:IsA("ProximityPrompt") then
			thing.Enabled = mine and not hidden
		end
	end
end

-- Shows loot before its time, for a player who skipped the cutscene
function LootController.Unveil(revealAt)
	unveiled[revealAt] = true
	task.delay(30, function()
		unveiled[revealAt] = nil
	end)
end

function LootController.Start()
	local ground = workspace:WaitForChild("GroundLoot")
	local plots = workspace:WaitForChild("Map"):WaitForChild("Plots")

	local function added(model, isNew)
		if model.Parent == ground and not tracked[model] then
			track(model, isNew)
			local state = tracked[model]
			if state and secret(model) then
				state.Hidden = true
				dress(model, true)
				model.DescendantAdded:Connect(function() -- a part that arrives late would give it away
					if state.Hidden then
						dress(model, true)
					end
				end)
			elseif state then
				dress(model, false)
				sparkle(model)
			end
		end
	end
	ground.ChildAdded:Connect(function(model)
		task.defer(added, model, true)
		if model:IsA("Model") then
			model:GetPropertyChangedSignal("PrimaryPart"):Connect(function()
				added(model, true)
			end)
		end
	end)

	RunService.RenderStepped:Connect(function()
		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local now, eye = os.clock(), camera.CFrame.Position
		for model, state in tracked do
			if state.Bare and not player:GetAttribute("Cutscene") then
				state.Bare = nil
				dress(model, false)
			end
			if not model.Parent or not state.Root.Parent then
				tracked[model] = nil
			elseif state.Hidden then
				if not secret(model) then
					state.Hidden, state.Born = nil, now
					state.Bare = player:GetAttribute("Cutscene")
					dress(model, false, state.Bare)
					sparkle(model)
				end
			elseif (state.Base.Position - eye).Magnitude < VIEW_DISTANCE then
				if state.Rainbow then
					state.Rainbow.FillColor, state.Rainbow.OutlineColor = LootRoll.Rainbow(state.Phase), LootRoll.Rainbow(state.Phase + 0.3)
				end
				local lift = math.sin(now * 2 + state.Phase) * 0.35
				local turn = now * 0.9 + state.Phase
				local age = state.Born and now - state.Born
				if age and age < POP_SECONDS then
					lift += math.sin(age / POP_SECONDS * math.pi) * POP_HEIGHT
					turn += (1 - age / POP_SECONDS) * 12
				end
				-- Moving the root by CFrame carries everything welded to it
				state.Root.CFrame = state.Base * CFrame.new(0, lift, 0) * CFrame.Angles(0, turn, 0)
			end
		end
	end)

	-- Loot on pedestals carries OwnerId and hides its root part inside the model
	while true do
		for _, model in ground:GetChildren() do
			added(model, false)
		end
		for _, plot in plots:GetChildren() do
			for _, model in plot:GetChildren() do
				if not tracked[model] and model:IsA("Model") and model:GetAttribute("OwnerId") then
					track(model, false)
				end
			end
		end
		task.wait(0.5)
	end
end

return LootController
