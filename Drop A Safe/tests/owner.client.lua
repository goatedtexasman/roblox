--[[
	Loose loot of another player can't be taken, not even by a cheater. Airdrop loot can.
	While a playtest runs, with empty hands:
	  node tools/studio.js run Server tests/owner.server.lua
	  node tools/studio.js run Client tests/owner.client.lua
]]
local player = game.Players.LocalPlayer
local results = {}
local function check(name, ok)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name)
	return ok
end
local function find(owned)
	for _, model in workspace.GroundLoot:GetChildren() do
		local owner = model:GetAttribute("OwnerId")
		if (owned and owner == 1) or (not owned and owner == nil) then
			return model
		end
	end
	return nil
end
local function try(model)
	player.Character:PivotTo(CFrame.new(model.PrimaryPart.Position + Vector3.new(0, 1, 4)))
	task.wait(0.5)
	local prompt = model.PrimaryPart.GrabPrompt
	local offered = prompt.Enabled
	prompt.Enabled = true -- what a cheater would do
	prompt:InputHoldBegin()
	task.wait(prompt.HoldDuration + 0.3)
	prompt:InputHoldEnd()
	task.wait(0.5)
	return offered, player:GetAttribute("Carrying") == "Loot"
end

local theirs, free = find(true), find(false)
if check("both are lying there", theirs and free) then
	local offered, taken = try(theirs)
	check("another player's loot is not offered", not offered)
	check("and can't be taken by force", not taken and theirs.Parent ~= nil)
	check("no light beam over it", theirs.Beam.LocalTransparencyModifier == 1)
	offered, taken = try(free)
	check("airdrop loot is offered", offered)
	check("and can be taken", taken)
end
return table.concat(results, "\n")
