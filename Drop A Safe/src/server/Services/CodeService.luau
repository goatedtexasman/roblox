-- Promo codes (server/Codes). Saved as Codes = { [code] = true }, so each pays once per player.
local AnalyticsService = game:GetService("AnalyticsService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Codes = require(script.Parent.Parent.Codes)
local DataService = require(script.Parent.DataService)

local CodeService = {}
local lastTry = setmetatable({}, { __mode = "k" })
local TRY_SECONDS = 0.5
local LONGEST = 30

-- Returns true if it paid, and what to tell the player
function CodeService.Redeem(player, text)
	local data = DataService.Get(player)
	if not data then
		return false, "Save still loading"
	end
	if type(text) ~= "string" or #text > LONGEST then
		return false, "Not a code"
	end
	local name = string.upper((string.gsub(text, "%s", "")))
	local code = Codes[name]
	if not code then
		return false, "Not a code"
	elseif data.Codes[name] then
		return false, "Already used"
	elseif code.Off then
		return false, "This code has ended"
	end
	data.Codes[name] = true
	DataService.AddCash(player, code.Cash)
	-- Counts each code in Creator Hub. Does nothing in Studio.
	pcall(function()
		AnalyticsService:LogCustomEvent(player, "CodeUsed", 1, { [Enum.AnalyticsCustomFieldKeys.CustomField01.Name] = name })
	end)
	return true, name .. " paid " .. Format.Cash(code.Cash)
end

function CodeService.Init()
	Remotes.RedeemCode.OnServerEvent:Connect(function(player, text)
		local now = os.clock()
		if now - (lastTry[player] or 0) < TRY_SECONDS then
			Remotes.RedeemCode:FireClient(player, false, "Too fast")
			return
		end
		lastTry[player] = now
		local paid, words = CodeService.Redeem(player, text)
		Remotes.RedeemCode:FireClient(player, paid, words)
		Remotes.Sound:FireClient(player, if paid then "Coins" else "Error")
	end)
end

return CodeService
