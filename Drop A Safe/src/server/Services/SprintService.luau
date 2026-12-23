--[[
	Sprinting. The client asks with Remotes.Sprint(on); speed and stamina are decided here.
	Player attributes: Sprinting, and StaminaLeft and StaminaAt, which Util/Stats turns into the
	meter on both sides.
]]
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Stats = require(Shared.Util.Stats)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)

local SprintService = {}
local turns = setmetatable({}, { __mode = "k" }) -- [player] = number of changes, so old timers know they are old

local function set(player, on, left)
	local turn = (turns[player] or 0) + 1
	turns[player] = turn
	player:SetAttribute("StaminaLeft", left)
	player:SetAttribute("StaminaAt", workspace:GetServerTimeNow())
	player:SetAttribute("Sprinting", on)
	CarryService.UpdateSpeed(player)
	if on then
		task.delay(left, function()
			if turns[player] == turn and player.Parent then
				set(player, false, 0)
			end
		end)
	end
end

local function now(player)
	return Stats.StaminaNow(player, workspace:GetServerTimeNow())
end

-- Dropping a safe fills the meter for players with the Second Wind ability
function SprintService.SecondWind(player)
	if player:GetAttribute("SecondWind") == 1 then
		set(player, player:GetAttribute("Sprinting") == true, Stats.StaminaSeconds(player))
	end
end

function SprintService.PlayerAdded(player)
	set(player, false, Stats.StaminaSeconds(player))
	player.CharacterAdded:Connect(function()
		set(player, false, Stats.StaminaSeconds(player))
	end)
end

function SprintService.Init()
	Remotes.Sprint.OnServerEvent:Connect(function(player, on)
		on = on == true
		if turns[player] == nil or on == player:GetAttribute("Sprinting") then
			return -- still loading, or nothing to change
		end
		local left = now(player)
		if not on or left >= Game.StaminaNeeded then
			set(player, on, left)
		end
	end)
end

return SprintService
