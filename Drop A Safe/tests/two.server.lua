--[[
	Two real clients against one server: stealing, the pan, flattening, locks, the Guard Bulldog and whose loot it is.
	    node tools/studio.js two
	Opens two extra Studio windows for about a minute and prints one PASS / FAIL line per step.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local StudioTestService = game:GetService("StudioTestService")
local Players = game:GetService("Players")
local Game = require(ReplicatedStorage.Shared.Config.Game)
local Pets = require(ReplicatedStorage.Shared.Config.Pets)
local remote = Instance.new("RemoteFunction")
remote.Name = "TwoPlayerTest"
local readyEvent = Instance.new("RemoteEvent")
readyEvent.Name = "AgentReady"
readyEvent.Parent = remote
local ready = {}
readyEvent.OnServerEvent:Connect(function(player) ready[player] = true end)
remote.Parent = ReplicatedStorage

local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
	return ok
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
local function both(f, g)
	local done = 0
	for _, h in { f, g } do
		task.spawn(function() h() done += 1 end)
	end
	waitFor(12, function() return done == 2 end)
end
local V = Vector3.new

local function run()
	waitFor(60, function()
		local n = 0
		for player in ready do
			if player:GetAttribute("Plot") and player.Character then n += 1 end
		end
		return n >= 2
	end)
	local list = Players:GetPlayers()
	table.sort(list, function(a, b) return a.Name < b.Name end)
	local a, b = list[1], list[2]
	if not check("two players join", a and b and ready[a] and ready[b], #list) then return end
	task.wait(2)
	local map = workspace.Map
	local home = { [a] = map.Plots[a:GetAttribute("Plot")], [b] = map.Plots[b:GetAttribute("Plot")] }
	check("each has their own base", home[a] ~= home[b], home[a].Name .. " " .. home[b].Name)

	local function ask(player, ...) return remote:InvokeClient(player, ...) end
	local function go(player, position, look)
		ask(player, "go", position, look or position + V(0, 0, -1))
		task.wait(0.7)
	end
	local function goHome(player) go(player, home[player].PrimaryPart.Position + V(0, 4, 0)) end
	local function holding(player) return player:GetAttribute("Carrying") end
	local function shown(player) -- the loot on a base
		local found = {}
		for _, child in home[player]:GetChildren() do
			if child:IsA("Model") and child:GetAttribute("OwnerId") and child.PrimaryPart then table.insert(found, child) end
		end
		return found
	end
	local function heard(player, words)
		-- The message can arrive a moment after what caused it
		local all = {}
		return waitFor(2, function()
			for _, text in (ask(player, "heard")) do
				table.insert(all, text)
				if text:find(words, 1, true) then return true end
			end
			return false
		end) == true, table.concat(all, " / ")
	end
	local function loot(id) ServerStorage.Debug:Invoke("Loot", id) end

	-- One item each, handed out away from their bases or it is delivered at once
	go(a, V(-15, 4, 100))
	go(b, V(15, 4, 100))
	loot("Dino")
	task.wait(0.3)
	local _, high = ask(a, "watch", b, 0.8)
	check("A sees B's arms go up", high > 1.5, string.format("%.2f", high))
	goHome(a)
	goHome(b)
	check("both bring loot home", waitFor(3, function() return #shown(a) == 1 and #shown(b) == 1 end), #shown(a) .. " " .. #shown(b))

	-- B steals, A hits B with the pan
	local income = a:GetAttribute("Income")
	local function steal()
		local target = shown(a)[1].PrimaryPart
		go(b, target.Position + V(0, 1, 5), target.Position)
		ask(b, "use", target.StealPrompt)
		return waitFor(2, function() return holding(b) == "Loot" end)
	end
	ask(a, "heard")
	check("B steals from A", steal() and b:GetAttribute("CarryStolen") == true and a:GetAttribute("Income") == 0, "A earns " .. a:GetAttribute("Income"))
	check("A is warned", heard(a, "is stealing your"))
	local spot = b.Character:GetPivot().Position
	go(a, spot + V(5, 0, 0), spot)
	local moved
	both(function() ask(a, "swing") end, function() moved = ask(b, "watch", a, 1) end)
	check("B sees A swing", moved and moved > 1, moved)
	check("the pan makes B drop it", waitFor(2, function() return holding(b) == nil end))
	check("it goes back to A", waitFor(2, function() return #shown(a) == 1 and a:GetAttribute("Income") == income end), a:GetAttribute("Income"))
	check("B can't grab anything right away", not (function()
		loot("Dino")
		return holding(b)
	end)())
	-- That also gave A one: deliver it, so A has two
	goHome(a)
	waitFor(3, function() return #shown(a) == 2 end)
	task.wait(3)

	-- B gets away with it
	local before = #shown(b)
	check("B steals again", steal())
	goHome(b)
	check("B keeps it", waitFor(3, function() return holding(b) == nil and #shown(b) == before + 1 and #shown(a) == 1 end), #shown(a) .. " " .. #shown(b))
	check("A is told", heard(a, "got away with your"))

	-- A's Guard Bulldog: B has to hold twice as long
	local plain = Game.StealHoldSeconds
	local slow = plain * (1 + Pets.Bulldog.Boost.StealTime)
	local guarded = shown(a)[1].PrimaryPart.StealPrompt
	ask(a, "pet", "Bulldog")
	check("A gets the bulldog", waitFor(3, function() return a:GetAttribute("Pet") == "Bulldog" end), a:GetAttribute("Pet"))
	check("B sees the longer hold", waitFor(3, function() return math.abs(ask(b, "seconds", guarded) - slow) < 0.01 end), ask(b, "seconds", guarded))
	local place = guarded.Parent.Position
	go(b, place + V(0, 1, 5), place)
	ask(b, "hold", guarded, plain + 1)
	task.wait(0.5)
	check("the usual hold is not enough", holding(b) == nil and #shown(a) == 1, holding(b))
	local began = os.clock()
	ask(b, "use", guarded)
	local took = waitFor(2, function() return holding(b) == "Loot" end) and os.clock() - began
	check("the full hold still steals", took and took > slow - 0.5, took and string.format("%.1f s, usually %.1f", took, plain))
	if took then
		local thief = b.Character:GetPivot().Position
		go(a, thief + V(5, 0, 0), thief)
		ask(a, "swing")
		check("A hits B and gets it back", waitFor(3, function() return holding(b) == nil and #shown(a) == 1 end), #shown(a))
		task.wait(3)
	end
	ask(a, "pet", "") -- or the lock below lasts twice as long too
	check("without the bulldog it is quick again", waitFor(3, function()
		local loot = shown(a)[1]
		return loot and math.abs(ask(b, "seconds", loot.PrimaryPart.StealPrompt) - plain) < 0.01
	end))

	-- Locked base
	go(a, home[a].LockPad.Position + V(0, 3, 0))
	waitFor(3, function() return (home[a]:GetAttribute("LockedUntil") or 0) > workspace:GetServerTimeNow() end)
	ask(b, "heard")
	check("a locked base can't be robbed", not steal() and #shown(a) == 1)
	check("B is told it is locked", heard(b, "Locked"))

	-- A drops a safe to see where it lands, then drops one on B's head
	local landed
	local connection = workspace.GroundLoot.ChildAdded:Connect(function(model) landed = model end)
	local function drop(standing)
		go(a, map.Yard.Rusty.Position + V(0, 4, 7))
		ask(a, "use", map.Yard.Rusty.SafePrompt)
		waitFor(2, function() return holding(a) == "Safe" end)
		go(a, V(24, 48.5, 0), V(100, 48.5, 0))
		if standing then standing() end
		landed = nil
		ask(a, "drop")
		return waitFor(6, function() return landed end)
	end
	local first = drop()
	if check("A's safe smashes", first) then
		-- It is A's for good
		local prompt = first.PrimaryPart.GrabPrompt
		local ground = first.PrimaryPart.Position
		go(b, ground + V(0, 1, 5), ground)
		ask(b, "force", prompt)
		check("B can't take it during the opening", holding(b) == nil and first.Parent ~= nil)
		waitFor(20, function() return workspace:GetServerTimeNow() > first:GetAttribute("RevealAt") + 8 end)
		check("B is never offered it", ask(b, "enabled", prompt) == false)
		ask(b, "force", prompt)
		check("B can't take it later either", holding(b) == nil and first.Parent ~= nil)
		go(a, ground + V(0, 1, -5), ground)
		ask(a, "use", prompt)
		check("A can", waitFor(2, function() return holding(a) == "Loot" end))

		-- A pan hit knocks it loose, but it stays A's
		task.wait(1)
		local place = a.Character:GetPivot().Position
		go(b, place + V(5, 0, 0), place)
		ask(b, "swing")
		check("the pan makes A drop fresh loot", waitFor(2, function() return holding(a) == nil end))
		local function lying(player)
			return waitFor(2, function()
				for _, model in workspace.GroundLoot:GetChildren() do
					if model:GetAttribute("OwnerId") == player.UserId and not model:GetAttribute("RevealAt") then return model end
				end
				return nil
			end)
		end
		local loose = lying(a)
		if check("it is still A's", loose) then
			local spot = loose.PrimaryPart.Position
			go(b, spot + V(0, 1, 5), spot)
			ask(b, "force", loose.PrimaryPart.GrabPrompt)
			check("B can't take what the pan knocked loose", holding(b) == nil and loose.Parent ~= nil)
			task.wait(2) -- A's hands stay empty for a moment after a hit
			go(a, spot + V(0, 1, -5), spot)
			ask(a, "use", loose.PrimaryPart.GrabPrompt)
			check("A picks it up again", waitFor(2, function() return holding(a) == "Loot" end))
		end
		goHome(a)
		task.wait(1)

		local height = b.Character.Humanoid:FindFirstChild("BodyHeightScale")
		local tall = height and height.Value
		local squashed = false
		local second = drop(function()
			go(b, V(ground.X, 4, ground.Z), V(0, 4, 0))
			loot("Dino") -- A's hands are full of safe, so only B gets it
			task.wait(0.3)
			check("B waits under it with loot", holding(b) == "Loot", tostring(b.Character:GetPivot().Position - ground))
			ask(a, "heard")
			task.spawn(function()
				squashed = waitFor(6, function() return height and height.Value < tall * 0.5 end)
			end)
		end)
		check("the second safe lands too", second)
		task.wait(0.3)
		check("B is flattened", squashed, second and tostring(second.PrimaryPart.Position - b.Character:GetPivot().Position))
		check("B drops the loot", waitFor(1, function() return holding(b) == nil end), holding(b))
		check("A is told", heard(a, "Flattened"))
		task.wait(3)
		check("B pops back up", height and math.abs(height.Value - tall) < 0.01 and b.Character.Humanoid.Health > 0)
	end
	connection:Disconnect()

	-- A thief who leaves gives it back
	waitFor(50, function() return (home[a]:GetAttribute("LockedUntil") or 0) < workspace:GetServerTimeNow() end)
	local had = #shown(a)
	ask(b, "heard")
	local stole = steal()
	local target = shown(a)[1]
	if check("B steals once more", stole, not stole and string.format("B heard %s, is %s from it, prompt %s, lock %.1f, stun %s", table.concat((ask(b, "heard")), " / "), target and tostring(b.Character:GetPivot().Position - target.PrimaryPart.Position), target and tostring(ask(b, "enabled", target.PrimaryPart.StealPrompt)), (home[a]:GetAttribute("LockedUntil") or 0) - workspace:GetServerTimeNow(), tostring(b.Character.Humanoid:GetState())) or nil) then
		ask(b, "leave")
		check("B leaves", waitFor(10, function() return b.Parent == nil end))
		check("the loot comes back", waitFor(3, function() return #shown(a) == had end), had .. " " .. #shown(a))
		check("B's base is empty", home[b]:GetAttribute("OwnerId") == nil and #shown(b) == 0)
	end
end

task.spawn(function()
	local ok, err = xpcall(run, debug.traceback)
	if not ok then table.insert(results, "FAIL  the test itself broke: " .. err) end
	StudioTestService:EndTest(table.concat(results, "\n"))
end)
