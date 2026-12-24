--[[
	Checkpoints for a player's first visit, to see where new players stop. Read them in Creator Hub
	under Analytics, from the published game only (Studio sends nothing):
	  Funnel events, Onboarding   how many get to each step of STEPS
	  Custom events, FirstVisitLeft   value = seconds played; field 1 = last step reached,
	                                  field 2 = what they were doing, field 3 = time played
	Add new steps at the end: the numbers are what Roblox remembers.
]]
local AnalyticsService = game:GetService("AnalyticsService")
local RunService = game:GetService("RunService")
local DataService = require(script.Parent.DataService)

local CheckpointService = {}

local STEPS = { "Joined", "Grabbed a safe", "Dropped it", "Safe smashed", "Picked up loot", "Put loot on base", "Dropped a second safe", "Bought an upgrade" }

local visits = {} -- [player] = { At = joined, Done = { [step name] = true }, Reached = step number }

-- A step counts once every step before it has happened, so Roblox never fills in a skipped one
function CheckpointService.Step(player, name)
	local visit = player and visits[player]
	if not visit then
		return
	end
	visit.Done[name] = true
	while visit.Done[STEPS[visit.Reached + 1]] do
		visit.Reached += 1
		local number = visit.Reached
		player:SetAttribute("Checkpoint", number) -- for tests
		task.spawn(pcall, function()
			AnalyticsService:LogOnboardingFunnelStepEvent(player, number, STEPS[number])
		end)
	end
end

function CheckpointService.DroppedSafe(player)
	local visit = visits[player]
	if visit then
		CheckpointService.Step(player, if visit.Done["Dropped it"] then "Dropped a second safe" else "Dropped it")
	end
end

function CheckpointService.PlayerAdded(player)
	local data = DataService.Get(player)
	-- Never saved before. Not when the load failed, which looks the same
	if data and data.LastSeen == 0 and (DataService.CanSave(player) or RunService:IsStudio()) then
		visits[player] = { At = os.clock(), Done = {}, Reached = 0 }
		CheckpointService.Step(player, "Joined")
	end
end

local function doing(player)
	local carrying = player:GetAttribute("Carrying")
	if player:GetAttribute("Cutscene") then -- the client's own, so only Studio's solo test sees it
		return "Watching the drop"
	elseif workspace.ActiveSafes:FindFirstChildWhichIsA("Model") then
		for _, safe in workspace.ActiveSafes:GetChildren() do
			if safe:GetAttribute("DroppedBy") == player.UserId then
				return "Safe falling or resting"
			end
		end
	end
	if carrying == "Safe" then
		return "Carrying a safe"
	elseif carrying then
		return "Carrying loot"
	end
	return "Empty handed"
end

function CheckpointService.PlayerRemoving(player)
	local visit = visits[player]
	visits[player] = nil
	if not visit then
		return
	end
	local seconds = math.floor(os.clock() - visit.At)
	local bucket = if seconds < 60 then "Under 1 min" elseif seconds < 120 then "1 to 2 min" elseif seconds < 300 then "2 to 5 min" else "Over 5 min"
	local fields = {
		[Enum.AnalyticsCustomFieldKeys.CustomField01.Name] = STEPS[visit.Reached],
		[Enum.AnalyticsCustomFieldKeys.CustomField02.Name] = doing(player),
		[Enum.AnalyticsCustomFieldKeys.CustomField03.Name] = bucket,
	}
	pcall(function()
		AnalyticsService:LogCustomEvent(player, "FirstVisitLeft", seconds, fields)
	end)
end

return CheckpointService
