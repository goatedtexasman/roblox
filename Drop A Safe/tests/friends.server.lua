--[[
	Rewards for inviting friends, with made-up friends. While a "fresh" playtest runs:
	  node tools/studio.js run Server tests/friends.server.lua
	Needs a playtest nobody has pretended friends in yet.
]]
local debug = game.ServerStorage.Debug
local player = game.Players:GetPlayers()[1]
local Config = require(game.ReplicatedStorage.Shared.Config.Friends)
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
end
local function boost() return player:GetAttribute("CashBoost") or 0 end
local each = Config.Boost * 60

local before = boost()
debug:Invoke("Friend", 101)
check("a friend pays the inviter", player:GetAttribute("Friends") == 1 and math.abs(boost() - before - each) < 3, boost() - before)
before = boost()
debug:Invoke("Friend", 101)
check("the same friend pays once", player:GetAttribute("Friends") == 1 and boost() - before < 3, boost() - before)
for id = 102, 110 do debug:Invoke("Friend", id) end
check("rewards stop at the limit", player:GetAttribute("Friends") == Config.Max and math.abs(boost() - before - each * (Config.Max - 1)) < 3, player:GetAttribute("Friends"))
local cash = player:GetAttribute("Cash")
debug:Invoke("Invited", 999)
check("the friend gets cash", player:GetAttribute("Cash") - cash >= Config.FriendCash, player:GetAttribute("Cash") - cash)
return table.concat(results, "\n")
