--[[
	Studio only. In the server command bar while playing:
	  game.ServerStorage.Debug:Invoke("Cash", 1e6)      give every player cash
	  game.ServerStorage.Debug:Invoke("Loot", "Dino")   put loot in every player's hands
	  game.ServerStorage.Debug:Invoke("Pass", "Luck")   own a pass that has no Id yet; "NoPass" takes it back
	  game.ServerStorage.Debug:Invoke("Plus", true)     be a Roblox Plus member, or false
	  game.ServerStorage.Debug:Invoke("Receipt", { PurchaseId = "a", ProductId = -2 })   a made-up purchase of vault box 2
	  game.ServerStorage.Debug:Invoke("Friend", 101)    a made-up friend with this user id came through your invite
	  game.ServerStorage.Debug:Invoke("Invited", 101)   you came through this user id's invite
	  game.ServerStorage.Debug:Invoke("Airdrop")        or "Lucky"
	  game.ServerStorage.Debug:Invoke("Leftover", "Dino")  loot of a made-up other player and an airdrop's, in front of the yard
	  game.ServerStorage.Debug:Invoke("NextLoot", "Dino")  the next safe that smashes holds this
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local LootConfig = require(game:GetService("ReplicatedStorage").Shared.Config.Loot)
local DataService = require(script.Parent.DataService)
local FriendService = require(script.Parent.FriendService)
local LootService = require(script.Parent.LootService)
local PassService = require(script.Parent.PassService)
local PlusService = require(script.Parent.PlusService)
local ProductService = require(script.Parent.ProductService)
local SafeService = require(script.Parent.SafeService)
local StunService = require(script.Parent.StunService)
local EventService = require(script.Parent.EventService)

local DebugService = {}

local COMMANDS = {
	Cash = function(player, amount) DataService.AddCash(player, amount) end,
	Loot = function(player, id) LootService.Give(player, LootConfig.ById[id]) end,
	Pass = function(player, id) PassService.Pretend(player, id, true) end,
	NoPass = function(player, id) PassService.Pretend(player, id, false) end,
	Plus = function(player, has) PlusService.Pretend(player, has) end,
	Friend = function(player, id) FriendService.Pretend(player, id) end,
	Invited = function(player, id) FriendService.Arrived(player, id) FriendService.Counted(player, id) end,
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
		if command == "Receipt" then -- for the first player; returns what Roblox would be told
			return ProductService.Process({ PurchaseId = value.PurchaseId, ProductId = value.ProductId, PlayerId = Players:GetPlayers()[1].UserId }).Name
		end
		if command == "Leftover" then -- tests/owner.client.lua
			local item = LootConfig.ById[value]
			LootService.Spawn(item, Vector3.new(-25, 0, 110), { UserId = 1, Parent = Players })
			LootService.Spawn(item, Vector3.new(25, 0, 110), nil)
			return
		end
		if command == "NextLoot" then
			SafeService.NextLoot = LootConfig.ById[value]
			return
		end
		for _, player in Players:GetPlayers() do
			COMMANDS[command](player, value)
		end
	end
	bindable.Parent = game:GetService("ServerStorage")
end

return DebugService
