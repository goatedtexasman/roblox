--[[
	Buying, dropping and smashing safes.
	A dropped safe is a real physics part owned by the server. Every frame we sweep a ray
	along its path: players in the way get bonked, and hard ground after a long enough
	fall smashes it. Falling safes are in Workspace.ActiveSafes with attribute Falling.
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Reveal = require(Shared.Config.Reveal)
local Safes = require(Shared.Config.Safes)
local Upgrades = require(Shared.Config.Upgrades)
local Tower = require(Shared.Config.Tower)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Luck = require(Shared.Util.Luck)
local Wreck = require(Shared.Util.Wreck)
local Stats = require(Shared.Util.Stats)
local Plus = require(Shared.Util.Plus)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local CheckpointService = require(script.Parent.CheckpointService)
local CarryService = require(script.Parent.CarryService)
local CharacterService = require(script.Parent.CharacterService)
local StunService = require(script.Parent.StunService)
local LootService = require(script.Parent.LootService)
local PropService = require(script.Parent.PropService)
local SprintService = require(script.Parent.SprintService)
local map = require(script.Parent.Parent.World.Map)

local SafeService = {}
local falling = {} -- [model] = { Tier, Owner, StartY, Bonked = {}, Since, SlowSince }
local rng = Random.new()
local MAX_RESTING = 3 -- unbroken safes one player can leave lying around
local RED = Color3.fromRGB(255, 110, 110)

-- Puts a safe in their hands. Returns false if it can't.
function SafeService.Give(player, tier)
	local given = CarryService.Give(player, {
		Kind = "Safe", Id = tier.Id, Name = tier.Name, Model = Models.Safe(tier, Plus.Has(player)), Tier = tier,
		OnDrop = function(position, dropper)
			SafeService.Rest(tier, position, dropper)
		end,
	})
	if given then
		CheckpointService.Step(player, "Grabbed a safe")
	end
	return given
end

-- An unbroken safe sitting somewhere. Only owner, who left it there, can pick it up again.
-- Their oldest one goes away if they leave too many.
function SafeService.Rest(tier, position, owner)
	if owner then
		local resting = {}
		for _, safe in workspace.ActiveSafes:GetChildren() do
			if safe:GetAttribute("DroppedBy") == owner.UserId and not falling[safe] then
				table.insert(resting, safe)
			end
		end
		if #resting >= MAX_RESTING then
			resting[1]:Destroy()
		end
	end
	local model = Models.Safe(tier, Plus.Has(owner))
	model:SetAttribute("DroppedBy", owner and owner.UserId)
	model.PrimaryPart.Anchored = true
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { map.Ground, map.Tower }
	local hit = workspace:Raycast(position + Vector3.new(0, 3, 0), Vector3.new(0, -900, 0), params)
	model:PivotTo(CFrame.new((if hit then hit.Position else LootService.GroundPoint(position)) + Vector3.new(0, 2.8, 0)))
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "PickupPrompt"
	prompt.ActionText = "Pick up"
	prompt.ObjectText = tier.Name
	prompt.MaxActivationDistance = 10
	prompt.RequiresLineOfSight = false
	prompt.Parent = model.PrimaryPart
	prompt.Triggered:Connect(function(player)
		if (not owner or player == owner) and model.Parent and CharacterService.Near(player, model.PrimaryPart, prompt.MaxActivationDistance) and not CarryService.Get(player) and SafeService.Give(player, tier) then
			model:Destroy()
		end
	end)
	model.Parent = workspace.ActiveSafes
	task.delay(Game.GroundLootSeconds, function()
		model:Destroy()
	end)
end

-- owner = nil makes it an airdrop: the loot is free for all
function SafeService.Release(tier, cframe, velocity, owner, startY)
	local model = Models.Safe(tier, Plus.Has(owner))
	local root = model.PrimaryPart
	model:PivotTo(cframe)
	root.CanCollide = true
	root.Massless = false
	root.CollisionGroup = "Safes"
	model:SetAttribute("Falling", true)
	model:SetAttribute("DroppedBy", owner and owner.UserId)
	model.Parent = workspace.ActiveSafes
	root:SetNetworkOwner(nil)
	root.AssemblyLinearVelocity = velocity
	root.AssemblyAngularVelocity = Vector3.new(rng:NextNumber(-3, 3), rng:NextNumber(-2, 2), rng:NextNumber(-3, 3))
	falling[model] = { Tier = tier, Owner = owner, StartY = startY or cframe.Position.Y, Bonked = {}, Since = os.clock() }
	return model
end

-- Removes every safe a player dropped, so a rebirth can't be cheated with one left in the air
function SafeService.ClearOwned(player)
	for _, model in workspace.ActiveSafes:GetChildren() do
		if model:GetAttribute("DroppedBy") == player.UserId then
			falling[model] = nil
			model:Destroy()
		end
	end
end

-- Deferred, because a safe in their hands falls down first
function SafeService.PlayerRemoving(player)
	task.defer(SafeService.ClearOwned, player)
end

local function smash(model, state, position)
	falling[model] = nil
	model:Destroy()
	local owner = state.Owner
	if owner and not owner.Parent then
		return -- they left, and nobody else may have the loot
	end
	local fall = math.max(state.StartY - position.Y, 0)
	-- Boosts(nil) is Lucky Minute alone: the pass is already in SafeLuck
	local safeLuck = if owner then Stats.SafeLuck(owner, state.Tier.Luck) else state.Tier.Luck
	local luck = safeLuck * Luck.ForFall(fall) * Luck.Boosts(nil)
	local item = SafeService.NextLoot or Luck.Roll(luck, rng) -- NextLoot is only set by DebugService, in Studio
	SafeService.NextLoot = nil
	local wrecked = PropService.Smash(position)
	CheckpointService.Step(owner, "Safe smashed")
	-- An airdrop has no cutscene, so nothing to hide
	local revealAt = if owner then workspace:GetServerTimeNow() + Reveal.Times(item.Rarity).Mystery else nil
	local loot = LootService.Spawn(item, position, owner, revealAt)
	local twin
	if owner and owner:GetAttribute("Twin") == 1 and rng:NextNumber() < Upgrades.Twin.Chance then
		twin = Luck.Roll(luck, rng)
		LootService.Spawn(twin, position + Vector3.new(6, 0, 0), owner, revealAt)
		-- Not before the cutscene has shown the first one
		task.delay(revealAt - workspace:GetServerTimeNow(), function()
			Remotes.Toast:FireClient(owner, "Double drop: " .. twin.Name .. " too", Color3.fromRGB(255, 220, 90))
		end)
	end
	local each = if owner then Wreck.Cash(luck, owner) else 0
	if owner and #wrecked > 0 then
		local cash = #wrecked * each
		DataService.AddCash(owner, cash)
		Remotes.Toast:FireClient(owner, "Wreckage: +" .. Format.Cash(cash), Color3.fromRGB(120, 255, 130))
		Remotes.Sound:FireClient(owner, "Coins")
	end
	Remotes.Smashed:FireAllClients({
		Position = position, SafeId = state.Tier.Id, Fall = fall, Luck = luck,
		LootId = item.Id, TwinId = twin and twin.Id, OwnerId = owner and owner.UserId, Wrecked = wrecked, WreckCash = each,
		LootPosition = loot.PrimaryPart.Position, RevealAt = revealAt,
	})
end

local function bonkAlong(model, state, from, to)
	for _, player in Players:GetPlayers() do
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if root and player ~= state.Owner and not state.Bonked[player] then
			local path = to - from
			local along = if path.Magnitude > 0 then math.clamp((root.Position - from):Dot(path) / path:Dot(path), 0, 1) else 0
			if (from + path * along - root.Position).Magnitude < Game.BonkRadius then
				state.Bonked[player] = true
				local away = (root.Position - from) * Vector3.new(1, 0, 1)
				local push = if away.Magnitude > 0.1 then away.Unit * 45 else Vector3.zero
				if StunService.Bonk(player, push + Vector3.new(0, 35, 0), true) and state.Owner and state.Owner.Parent then
					Remotes.Toast:FireClient(state.Owner, "Flattened " .. player.DisplayName, Color3.fromRGB(255, 220, 90))
				end
			end
		end
	end
end

local function step(dt)
	for model, state in falling do
		local root = model.PrimaryPart
		if not root or not root.Parent or os.clock() - state.Since > 20 or root.Position.Y < -30 then
			-- Lost: hand it back near the yard
			falling[model] = nil
			model:Destroy()
			SafeService.Rest(state.Tier, Vector3.new(0, 5, 80), state.Owner)
			continue
		end
		local velocity = root.AssemblyLinearVelocity
		local speed = velocity.Magnitude
		local direction = if speed > 1 then velocity.Unit else Vector3.new(0, -1, 0)
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances = { map }
		local reach = 4 + speed * dt * 1.5
		local hit = workspace:Raycast(root.Position, direction * reach, params)
		if speed >= 3 then -- one that has stopped is harmless
			bonkAlong(model, state, root.Position, if hit then hit.Position else root.Position + direction * reach)
		end
		if hit and velocity.Y < 0 and state.StartY - hit.Position.Y >= Tower.MinSmashFall then
			smash(model, state, hit.Position)
		elseif speed < 3 then
			state.SlowSince = state.SlowSince or os.clock()
			if os.clock() - state.SlowSince > 0.5 then
				local position = root.Position
				falling[model] = nil
				model:Destroy()
				SafeService.Rest(state.Tier, position, state.Owner)
				if state.Owner and state.Owner.Parent then
					Remotes.Toast:FireClient(state.Owner, "It bounced. Use the edge", RED)
					Remotes.Sound:FireClient(state.Owner, "Bounce")
				end
			end
		else
			state.SlowSince = nil
		end
	end
end

function SafeService.Drop(player)
	local item = CarryService.Get(player)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (item and item.Kind == "Safe" and root) then
		return
	end
	CarryService.Take(player)
	item.Model:Destroy()
	CheckpointService.DroppedSafe(player)
	SprintService.SecondWind(player)
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	look = if look.Magnitude > 0.01 then look.Unit else Vector3.new(0, 0, -1)
	local feet = root.Position.Y - 3
	-- No credit for being higher than the best floor they have unlocked
	local allowed = Tower.Heights[player:GetAttribute("Lift") or 1] + 15
	SafeService.Release(
		item.Tier,
		CFrame.lookAt(root.Position + look * 4 + Vector3.new(0, 4, 0), root.Position + look * 10 + Vector3.new(0, 4, 0)),
		look * Tower.ThrowForward + Vector3.new(0, Tower.ThrowUp, 0),
		player,
		math.min(feet, allowed)
	)
end

function SafeService.Init()
	for _, tier in Safes do
		local stand = map.Yard[tier.Id]
		stand.SafePrompt.Triggered:Connect(function(player)
			if not CharacterService.Near(player, stand, stand.SafePrompt.MaxActivationDistance) then
				return
			end
			if not DataService.Get(player) then
				Remotes.Toast:FireClient(player, "Save still loading", RED)
				Remotes.Sound:FireClient(player, "Error")
				return
			end
			if CarryService.Get(player) then
				Remotes.Toast:FireClient(player, "Hands full", RED)
				Remotes.Sound:FireClient(player, "Error")
				return
			end
			local needed = tier.Rebirths or 0
			if DataService.Get(player).Rebirths < needed then
				Remotes.Toast:FireClient(player, "Needs " .. needed .. (if needed == 1 then " rebirth" else " rebirths"), RED)
				Remotes.Sound:FireClient(player, "Error")
				return
			end
			if not DataService.Spend(player, tier.Cost) then
				Remotes.Toast:FireClient(player, "Need " .. Format.Cash(tier.Cost), RED)
				Remotes.Sound:FireClient(player, "Error")
				return
			end
			if not SafeService.Give(player, tier) then
				DataService.AddCash(player, tier.Cost)
			end
		end)
	end
	Remotes.DropSafe.OnServerEvent:Connect(SafeService.Drop)
	RunService.Heartbeat:Connect(step)
end

return SafeService
