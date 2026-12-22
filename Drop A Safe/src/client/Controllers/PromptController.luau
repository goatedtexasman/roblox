-- Shows only the prompts that make sense for the local player: Sell on your own loot, Steal on
-- everyone else's. The server checks again when one is used. Also counts down base locks.
local Players = game:GetService("Players")

local PromptController = {}
local player = Players.LocalPlayer

local function apply(prompt)
	local model = prompt:FindFirstAncestorOfClass("Model")
	local mine = model and model:GetAttribute("OwnerId") == player.UserId
	if prompt.Name == "SellPrompt" then
		prompt.Enabled = mine and player:GetAttribute("Carrying") == nil
	elseif prompt.Name == "StealPrompt" then
		prompt.Enabled = not mine and player:GetAttribute("Carrying") == nil
	end
end

function PromptController.Start()
	local plots = workspace:WaitForChild("Map"):WaitForChild("Plots")
	local function refresh()
		for _, instance in plots:GetDescendants() do
			if instance:IsA("ProximityPrompt") then
				apply(instance)
			end
		end
	end
	plots.DescendantAdded:Connect(function(instance)
		if instance:IsA("ProximityPrompt") then
			task.defer(apply, instance)
		end
	end)
	player:GetAttributeChangedSignal("Carrying"):Connect(refresh)
	refresh()

	while true do
		local now = workspace:GetServerTimeNow()
		for _, plot in plots:GetChildren() do
			local pad = plot:FindFirstChild("LockPad")
			local label = pad and pad:FindFirstChild("Label")
			if label then
				local locked = (plot:GetAttribute("LockedUntil") or 0) - now
				local ready = (plot:GetAttribute("LockReadyAt") or 0) - now
				label.Line2.Text = if locked > 0 then string.format("Locked: %ds", locked) elseif ready > 0 then string.format("Ready in %ds", ready) else "Step here"
			end
		end
		task.wait(0.5)
	end
end

return PromptController
