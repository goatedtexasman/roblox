--[[
	Game passes: who owns what, and opening Roblox's purchase window.
	Keeps the attributes that Util/Passes reads. Ownership is asked again every minute and never
	saved, because a free trial or a refund can end it. Only a Kept one is saved, by KeptService.

	Pretend purchases (Studio, passes without an Id) last until the player leaves.
]]
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local RunService = game:GetService("RunService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Passes)
local Vault = require(Shared.Config.Vault)
local Passes = require(Shared.Util.Passes)
local Remotes = require(Shared.Remotes)
local DataService = require(script.Parent.DataService)
local KeptService = require(script.Parent.KeptService)

local PassService = {}
local CHECK_SECONDS = 60
local RETRY_SECONDS = 5
local JOIN_WAIT = 5 -- a slow answer from Roblox must not hold up joining for longer
local oddsAllowed = setmetatable({}, { __mode = "k" }) -- [player] = bool; nil until Roblox has told us
local pretend = setmetatable({}, { __mode = "k" }) -- [player] = { [id] = true }
local GOLD = Color3.fromRGB(255, 220, 90)

-- true, false, or nil if Roblox did not answer
local function owns(player, id)
	if Config[id].Kept then
		return KeptService.Owns(player, Config[id].Kept)
	end
	if Config[id].Id == 0 then
		return pretend[player] ~= nil and pretend[player][id] == true
	end
	local ok, result = pcall(function()
		return MarketplaceService:UserOwnsGamePassAsync(player.UserId, Config[id].Id)
	end)
	if not ok then
		warn("[PassService] Could not check", id, "for", player.Name, result)
		return nil
	end
	return result
end

local function checkPolicy(player)
	if oddsAllowed[player] == nil then
		local ok, policy = pcall(function()
			return PolicyService:GetPolicyInfoForPlayerAsync(player)
		end)
		if ok then
			oddsAllowed[player] = not policy.ArePaidRandomItemsRestricted
		else
			warn("[PassService] No policy for", player.Name, policy)
		end
	end
	return oddsAllowed[player]
end

-- May this player have paid random items? nil if Roblox has not answered. May wait.
PassService.OddsAllowed = checkPolicy

-- Returns false if it should be tried again soon
local function check(player, id)
	local pass = Config[id]
	local key = Passes.Attribute(id)
	if pass.Id == 0 and not RunService:IsStudio() then
		return true
	end
	if pass.ChangesOdds and not checkPolicy(player) then
		player:SetAttribute(key, nil)
		return oddsAllowed[player] ~= nil
	end
	local owned = owns(player, id)
	if owned == nil then
		return false -- keep what we knew
	end
	local before = player:GetAttribute(key)
	player:SetAttribute(key, if owned then "Owned" else "ForSale")
	if owned and before == "ForSale" and not pass.Kept then -- KeptService says it itself
		Remotes.Toast:FireClient(player, pass.Name .. " is yours. Thank you", GOLD)
	end
	return true
end

-- Asks about every pass at once. Returns false if any should be tried again soon.
local function checkAll(player)
	local left, fine = #Config.Order, true
	for _, id in Config.Order do
		task.spawn(function()
			fine = check(player, id) and fine
			left -= 1
		end)
	end
	while left > 0 do
		task.wait()
	end
	return fine
end

function PassService.Buy(player, id)
	if type(id) ~= "string" or not table.find(Config.Order, id) or Passes.State(player, id) ~= "ForSale" then
		return
	end
	if Config[id].Kept then
		KeptService.Buy(player, Config[id].Kept)
	elseif Config[id].Id == 0 then
		PassService.Pretend(player, id, true)
	else
		MarketplaceService:PromptGamePassPurchase(player, Config[id].Id)
	end
end

-- Studio only: own a pass without buying it, or stop owning it
function PassService.Pretend(player, id, owned)
	if RunService:IsStudio() and Config[id].Id == 0 then
		if Config[id].Kept then
			DataService.Set(player, Config[id].Kept, owned)
		else
			pretend[player] = pretend[player] or {}
			pretend[player][id] = owned
		end
		check(player, id)
	end
end

-- Loads before PlotService, which needs to know the passes to work out the cash earned while away
function PassService.PlayerAdded(player)
	local done = false
	task.spawn(function()
		local fine = checkAll(player)
		done = true
		while player.Parent do
			task.wait(if fine then CHECK_SECONDS else RETRY_SECONDS)
			if player.Parent then
				fine = checkAll(player)
			end
		end
	end)
	local stop = os.clock() + JOIN_WAIT
	while not done and os.clock() < stop do
		task.wait()
	end
end

function PassService.Init()
	KeptService.Sell(Config.Luck.Kept, {
		Item = Config.Luck,
		StandIn = -201,
		Spare = Vault.SpareBoost,
		Given = function(player)
			task.spawn(check, player, "Luck") -- may wait for Roblox
		end,
	})
	Remotes.BuyPass.OnServerEvent:Connect(PassService.Buy)
	-- Cheaters can fake this event, so it only means "ask Roblox again now"
	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, bought)
		for _, id in Config.Order do
			if bought and Config[id].Id == passId and player.Parent == Players then
				check(player, id)
			end
		end
	end)
end

return PassService
