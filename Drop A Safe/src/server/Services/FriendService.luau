--[[
	Rewards for inviting friends (Config/Friends). Roblox says who sent the invite a player joined with.

	The friend, only the first time they ever play: cash at once. Referrer in their save holds who
	invited them until they have played StaySeconds, then the invite counts.
	Whoever invited them: timed 2x cash, right away if they are in this server, otherwise the next
	time they join. Counted friends are kept in a store of their own, because the inviter may be
	offline: { [friend's user id as string] = true }. Friends in their save is how many were paid.
]]
local AnalyticsService = game:GetService("AnalyticsService")
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Friends)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local VaultService = require(script.Parent.VaultService)

local FriendService = {}
local STORE = "DropASafe_Friends_v1"
local GOLD = Color3.fromRGB(255, 220, 90)
local store
local pretend = {} -- stands in for the store when saving is off

local function count(friends)
	local total = 0
	for _ in friends or {} do
		total += 1
	end
	return total
end

-- Returns true and the inviter's friends, or false if Roblox did not answer
local function note(inviterId, friendId)
	local function add(friends)
		friends = friends or {}
		if friends[tostring(friendId)] or count(friends) >= Config.Max then
			return nil -- nothing to change
		end
		friends[tostring(friendId)] = true
		return friends
	end
	if not store then
		pretend[inviterId] = add(pretend[inviterId]) or pretend[inviterId]
		return true
	end
	local ok, problem = pcall(function()
		store:UpdateAsync("p_" .. inviterId, add)
	end)
	if not ok then
		warn("[FriendService] Could not count an invite:", problem)
	end
	return ok
end

-- Gives an inviter whatever they are still owed
local function pay(player)
	local friends = pretend[player.UserId]
	if store then
		local ok, result = pcall(function()
			return store:GetAsync("p_" .. player.UserId)
		end)
		if not ok then
			return -- next time they join
		end
		friends = result
	end
	-- Nothing below waits, so two of these at once can't both pay
	local data = DataService.Get(player)
	if not data or (store and not DataService.CanSave(player)) then
		return
	end
	local owed = math.min(count(friends), Config.Max) - data.Friends
	if owed > 0 then
		DataService.Set(player, "Friends", data.Friends + owed)
		Remotes.Toast:FireClient(player, if owed == 1 then "A friend you invited is playing" else owed .. " friends you invited are playing", GOLD)
		VaultService.AddBoost(player, Config.Boost * owed)
	end
end

-- player came through an invite from inviterId and has played long enough
function FriendService.Counted(player, inviterId)
	if not note(inviterId, player.UserId) then
		return -- Referrer is still in their save, so it is tried again next time
	end
	if DataService.Get(player) then
		DataService.Set(player, "Referrer", 0)
	end
	pcall(function()
		AnalyticsService:LogCustomEvent(player, "InvitedFriendStayed")
	end)
	local inviter = Players:GetPlayerByUserId(inviterId)
	if inviter then
		pay(inviter)
	end
end

-- player's very first visit, and inviterId sent them
function FriendService.Arrived(player, inviterId)
	DataService.Set(player, "Referrer", inviterId)
	DataService.AddCash(player, Config.FriendCash)
	Remotes.Toast:FireClient(player, "A friend sent you: +" .. Format.Cash(Config.FriendCash), GOLD)
end

-- Studio only, through DebugService: a made-up friend of this player has joined and stayed
function FriendService.Pretend(player, friendId)
	if note(player.UserId, friendId) then
		pay(player)
	end
end

function FriendService.PlayerAdded(player)
	local data = DataService.Get(player)
	if not data or (store and not DataService.CanSave(player)) then
		return
	end
	if data.LastSeen == 0 then -- never saved before
		local inviterId = player:GetJoinData().ReferredByPlayerId
		if inviterId and inviterId > 0 and inviterId ~= player.UserId then
			FriendService.Arrived(player, inviterId)
		end
	end
	task.spawn(pay, player)
	if data.Referrer ~= 0 then
		task.delay(Config.StaySeconds, function()
			if DataService.Get(player) then
				FriendService.Counted(player, data.Referrer)
			end
		end)
	end
end

function FriendService.Init()
	if DataService.SavingIsOn() then
		local ok, result = pcall(function()
			return DataStoreService:GetDataStore(DataService.StoreName(STORE))
		end)
		if ok then
			store = result
		end
	end
end

return FriendService
