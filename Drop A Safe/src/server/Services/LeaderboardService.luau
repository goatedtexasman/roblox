--[[
	Fills in Map.Leaderboard with the best players of all time: most cash held at once, and
	rebirths. Everybody's best is kept in two OrderedDataStores. Players in this server show their
	live numbers, and if saving is off the board just ranks who is here.
]]
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserService = game:GetService("UserService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Game = require(Shared.Config.Game)
local World = require(Shared.Config.World)
local Format = require(Shared.Util.Format)
local DataService = require(script.Parent.DataService)
local map = require(script.Parent.Parent.World.Map)

local LeaderboardService = {}
local MAX = 9e15 -- stores only take whole numbers
local BOARDS = {
	{ Name = "Cash", Key = "BestCash", Show = Format.Cash },
	{ Name = "Rebirths", Key = "Rebirths", Show = Format.Number },
}
local names = {} -- [user id] = display name
local stored = {} -- [board name] = { [user id] = value }, as last read
local written = {} -- [board name] = { [user id] = value }, so nothing is saved twice

local function valueOf(player, board)
	local data = DataService.Get(player)
	return data and math.floor(math.min(data[board.Key] or 0, MAX))
end

local function save(player)
	-- A save that failed to load looks like a new player. Never put that on the board.
	if not DataService.CanSave(player) then
		return
	end
	-- Read everything first: the data is gone by the second write if they are leaving
	local values = {}
	for _, board in BOARDS do
		values[board.Name] = valueOf(player, board)
	end
	for _, board in BOARDS do
		local value = values[board.Name]
		if board.Store and value and value > 0 and written[board.Name][player.UserId] ~= value then
			local ok, err = pcall(board.Store.SetAsync, board.Store, tostring(player.UserId), value)
			if ok then
				written[board.Name][player.UserId] = value
				stored[board.Name][player.UserId] = value
			else
				warn("[LeaderboardService] Save failed:", err)
			end
		end
	end
end

local function read()
	local unknown = {}
	for _, board in BOARDS do
		if board.Store then
			local ok, page = pcall(function()
				return board.Store:GetSortedAsync(false, World.Leaderboard.Rows):GetCurrentPage()
			end)
			if ok then
				local list = {}
				for _, entry in page do
					local id = tonumber(entry.key)
					list[id] = entry.value
					if not names[id] and not table.find(unknown, id) then
						table.insert(unknown, id)
					end
				end
				stored[board.Name] = list
			else
				warn("[LeaderboardService] Read failed:", page)
			end
		end
	end
	if #unknown > 0 then
		local ok, infos = pcall(UserService.GetUserInfosByUserIdsAsync, UserService, unknown)
		for _, info in if ok then infos else {} do
			names[info.Id] = info.DisplayName
		end
	end
end

local function draw()
	local gui = map.Leaderboard.Board.SurfaceGui
	for _, board in BOARDS do
		local best = table.clone(stored[board.Name])
		for _, player in Players:GetPlayers() do
			names[player.UserId] = player.DisplayName
			best[player.UserId] = math.max(best[player.UserId] or 0, valueOf(player, board) or 0)
		end
		local order = {}
		for id, value in best do
			if value > 0 then
				table.insert(order, id)
			end
		end
		table.sort(order, function(a, b)
			return if best[a] == best[b] then a < b else best[a] > best[b]
		end)
		for i = 1, World.Leaderboard.Rows do
			local row, id = gui[board.Name]["Row" .. i], order[i]
			row.Player.Text = if id then names[id] or "Player" else ""
			row.Value.Text = if id then board.Show(best[id]) else ""
			row.Face.Image = if id then string.format("rbxthumb://type=AvatarHeadShot&id=%d&w=150&h=150", id) else ""
		end
	end
end

function LeaderboardService.PlayerRemoving(player)
	task.spawn(save, player)
end

function LeaderboardService.Init()
	for _, board in BOARDS do
		stored[board.Name], written[board.Name] = {}, {}
		if DataService.SavingIsOn() then
			local ok, store = pcall(function()
				return DataStoreService:GetOrderedDataStore(Game.DataStoreName .. "_Top" .. board.Name .. (if RunService:IsStudio() then "_Studio" else ""))
			end)
			board.Store = if ok then store else nil
		end
	end
end

function LeaderboardService.Start()
	task.spawn(function()
		while true do
			draw()
			task.wait(Game.BoardDrawSeconds)
		end
	end)
	while true do
		read()
		task.wait(Game.BoardSaveSeconds)
		for _, player in Players:GetPlayers() do
			save(player)
		end
	end
end

return LeaderboardService
