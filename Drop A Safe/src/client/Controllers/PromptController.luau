-- Shows only the prompts that make sense for the local player: Sell on your own loot, Steal on
-- everyone else's, Pick up on a safe you left somewhere. The server checks again when one is used.
-- Also counts down base locks.
local Players = game:GetService("Players")

local PromptController = {}
local player = Players.LocalPlayer
local prompts = {}

local function apply(prompt)
	local model = prompt:FindFirstAncestorOfClass("Model")
	local mine = model ~= nil and model:GetAttribute("OwnerId") == player.UserId
	local carrying = player:GetAttribute("Carrying")
	if prompt.Name == "SellPrompt" then
		-- Stays on while carrying loot, or a full base would leave you stuck with it
		prompt.Enabled = mine and carrying ~= "Safe"
	elseif prompt.Name == "StealPrompt" then
		prompt.Enabled = not mine and carrying == nil
	elseif prompt.Name == "PickupPrompt" and model then
		local owner = model:GetAttribute("DroppedBy")
		prompt.Enabled = owner == nil or owner == player.UserId
	end
end

function PromptController.Start()
	local map = workspace:WaitForChild("Map")
	local plots = map:WaitForChild("Plots")
	-- With the Express Lift the ground lift goes to your best floor, so its sign says so
	local ground = map:WaitForChild("Tower"):WaitForChild("Lift0"):WaitForChild("LiftPrompt")
	local function groundLift()
		ground.ObjectText = "Floor " .. (if player:GetAttribute("Express") == 1 then player:GetAttribute("Lift") or 1 else 1)
	end
	player:GetAttributeChangedSignal("Express"):Connect(groundLift)
	player:GetAttributeChangedSignal("Lift"):Connect(groundLift)
	groundLift()
	local function added(instance)
		if instance:IsA("ProximityPrompt") then
			prompts[instance] = true
			task.defer(apply, instance)
		end
	end
	for _, place in { plots, workspace:WaitForChild("ActiveSafes") } do
		place.DescendantAdded:Connect(added)
		place.DescendantRemoving:Connect(function(instance)
			prompts[instance] = nil
		end)
		for _, instance in place:GetDescendants() do
			added(instance)
		end
	end
	player:GetAttributeChangedSignal("Carrying"):Connect(function()
		for prompt in prompts do
			apply(prompt)
		end
	end)

	while true do
		local now = workspace:GetServerTimeNow()
		for _, plot in plots:GetChildren() do
			local pad = plot:FindFirstChild("LockPad")
			local label = pad and pad:FindFirstChild("Label")
			local line = label and label:FindFirstChild("Line1")
			if line then
				local locked = (plot:GetAttribute("LockedUntil") or 0) - now
				local ready = (plot:GetAttribute("LockReadyAt") or 0) - now
				line.Text = if locked > 0 then string.format("LOCKED %ds", math.ceil(locked)) elseif ready > 0 then string.format("WAIT %ds", math.ceil(ready)) else ""
			end
		end
		task.wait(0.5)
	end
end

return PromptController
