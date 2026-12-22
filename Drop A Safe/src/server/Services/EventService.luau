-- Server-wide events: Lucky Minute (loot luck x2) and airdropped safes anyone can grab.
-- Workspace attributes for the client: LuckMultiplier, LuckyEndsAt, NextLuckyAt (server time).
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local Safes = require(Shared.Config.Safes)
local Remotes = require(Shared.Remotes)
local SafeService = require(script.Parent.SafeService)

local EventService = {}
local GOLD = Color3.fromRGB(255, 220, 90)

function EventService.Airdrop()
	local rng = Random.new()
	local tier = Safes[if rng:NextNumber() < 0.2 then 3 else 2]
	local angle = rng:NextNumber(0, math.pi * 2)
	local radius = rng:NextNumber(50, 110)
	Remotes.Toast:FireAllClients("AIRDROP! A " .. tier.Name .. " is falling. First one there keeps it!", GOLD)
	Remotes.Sound:FireAllClients("Airdrop")
	SafeService.Release(tier, CFrame.new(math.sin(angle) * radius, 650, math.cos(angle) * radius), Vector3.zero, nil)
end

function EventService.Lucky()
	workspace:SetAttribute("LuckMultiplier", Game.LuckyMultiplier)
	workspace:SetAttribute("LuckyEndsAt", workspace:GetServerTimeNow() + Game.LuckySeconds)
	Remotes.Toast:FireAllClients("LUCKY MINUTE! Every safe is " .. Game.LuckyMultiplier .. "x luckier!", GOLD)
	task.wait(Game.LuckySeconds)
	workspace:SetAttribute("LuckMultiplier", 1)
	workspace:SetAttribute("LuckyEndsAt", nil)
end

function EventService.Start()
	workspace:SetAttribute("LuckMultiplier", 1)
	task.spawn(function()
		while true do
			task.wait(Game.AirdropEvery)
			EventService.Airdrop()
		end
	end)
	while true do
		workspace:SetAttribute("NextLuckyAt", workspace:GetServerTimeNow() + Game.LuckyEvery)
		task.wait(Game.LuckyEvery)
		EventService.Lucky()
	end
end

return EventService
