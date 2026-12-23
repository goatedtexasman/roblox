--[[
	Promo codes through the real shop page. While a "fresh" playtest runs:
	  node tools/studio.js run Client tests/codes.client.lua
	then the friend rewards: node tools/studio.js run Server tests/friends.server.lua
	Leaves the shop open on CODES, for a picture.
]]
local player = game.Players.LocalPlayer
local remotes = game.ReplicatedStorage.Remotes
local results = {}
local function check(name, ok, detail)
	table.insert(results, (if ok then "PASS  " else "FAIL  ") .. name .. (if detail ~= nil then "  [" .. tostring(detail) .. "]" else ""))
	return ok
end
local function waitFor(seconds, condition)
	local stop = os.clock() + seconds
	repeat
		local value = condition()
		if value then return value end
		task.wait(0.05)
	until os.clock() > stop
	return nil
end
waitFor(40, function() return player:GetAttribute("Plot") end)

local answers = {}
local connection = remotes.RedeemCode.OnClientEvent:Connect(function(paid, words) table.insert(answers, { paid, words }) end)
local function redeem(text)
	task.wait(0.7)
	local before, cash = #answers, player:GetAttribute("Cash")
	remotes.RedeemCode:FireServer(text)
	local answer = waitFor(3, function() return answers[before + 1] end) or {}
	task.wait(0.3)
	return answer[1], answer[2], player:GetAttribute("Cash") - cash
end
local paid, words, gained = redeem(" sock ")
check("a code pays, whatever the capitals and spaces", paid == true and gained >= 250, words)
paid, words, gained = redeem("SOCK")
check("only once", paid == false and gained < 250, words)
paid, words = redeem("NOTACODE")
check("a typo is refused", paid == false, words)
paid, words = redeem({})
check("so is anything that is not text", paid == false, words)
paid, words = redeem(string.rep("A", 5000))
check("and a very long one", paid == false, words)
local before = #answers
remotes.RedeemCode:FireServer("SPLAT")
remotes.RedeemCode:FireServer("VOID")
waitFor(3, function() return #answers >= before + 2 end)
check("no guessing many at once", answers[before + 2] and answers[before + 2][2] == "Too fast", answers[before + 2] and answers[before + 2][2])
connection:Disconnect()

-- The page
local gui = player.PlayerGui.Shop
gui.Panel.Visible = true
local page = gui.Panel:FindFirstChild("Codes")
if check("the shop has the page", page ~= nil) then
	for _, other in gui.Panel:GetChildren() do
		if other:IsA("Frame") and other ~= page and (other.Name == "Upgrades" or other.Name == "Passes" or other.Name == "Vault" or other.Name == "Pets") then other.Visible = false end
	end
	page.Visible = true
	task.wait(1)
	local function inside(a, b)
		local p, q = a.AbsolutePosition, b.AbsolutePosition
		return p.X >= q.X - 1 and p.Y >= q.Y - 1 and p.X + a.AbsoluteSize.X <= q.X + b.AbsoluteSize.X + 1 and p.Y + a.AbsoluteSize.Y <= q.Y + b.AbsoluteSize.Y + 1
	end
	for _, name in { "Dial", "Box", "Enter", "Answer" } do
		check(name .. " fits on the safe", inside(page.Safe[name], page.Safe))
	end
	check("tab is there", gui.Panel.Tabs:FindFirstChild("CODES") ~= nil and inside(gui.Panel.Tabs.CODES, gui.Panel))
end
return table.concat(results, "\n")
