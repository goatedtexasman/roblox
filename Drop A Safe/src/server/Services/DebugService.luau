--[[
	Studio only. In the server command bar while playing:
	  game.ServerStorage.Debug:Invoke("Cash", 1e6)      give every player cash
	  game.ServerStorage.Debug:Invoke("Loot", "Dino")   put loot in every player's hands
	  game.ServerStorage.Debug:Invoke("Pass", "Luck")   own a pass that has no Id yet; "NoPass" takes it back
	  game.ServerStorage.Debug:Invoke("Airdrop")        or "Lucky"
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local LootConfig = require(game:GetService("ReplicatedStorage").Shared.Config.Loot)
local DataService = require(script.Parent.DataService)
local LootService = require(script.Parent.LootService)
local PassService = require(script.Parent.PassService)
local StunService = require(script.Parent.StunService)
local EventService = require(script.Parent.EventService)

local DebugService = {}

local COMMANDS = {
	Cash = function(player, amount) DataService.AddCash(player, amount) end,
	Loot = function(player, id) LootService.Give(player, LootConfig.ById[id]) end,
	Pass = function(player, id) PassService.Pretend(player, id, true) end,
	NoPass = function(player, id) PassService.Pretend(player, id, false) end,
	Bonk = function(player) StunService.Bonk(player, Vector3.new(0, 35, 0), true) end,
}

function DebugService.Init()
	if not RunService:IsStudio() then
		return
	end
	local bindable = Instance.new("BindableFunction")
	bindable.Name = "Debug"
	bindable.OnInvoke = function(command, value)
		if command == "Airdrop" or command == "Lucky" then
			task.spawn(EventService[command])
			return
		end
		for _, player in Players:GetPlayers() do
			COMMANDS[command](player, value)
		end
	end
	bindable.Parent = game:GetService("ServerStorage")
end

return DebugService
