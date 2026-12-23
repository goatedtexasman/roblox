-- The odds floating over the safe in the drop cutscene: "1 IN 60". They count up to every new
-- rarity and punch in size. Sized in studs.
local TweenService = game:GetService("TweenService")
local Theme = require(script.Parent.Theme)

local OddsTag = {}
OddsTag.__index = OddsTag
local WIDTH, HEIGHT = 9, 1.6 -- studs
local COUNT = 0.3 -- seconds
local BIG = 350 -- from these odds up (Legendary) the words stay bigger
local PUNCH = TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

local function size(scale)
	return UDim2.fromScale(WIDTH * scale, HEIGHT * scale)
end

-- 20000 -> "1 IN 20,000". Good up to 999,999.
local function odds(number)
	local digits = string.gsub(tostring(number), "^(%d+)(%d%d%d)$", "%1,%2")
	return "1 IN " .. digits
end

function OddsTag.New(parent)
	local part = Theme.New("Part", {
		Name = "OddsTag", Parent = parent, Size = Vector3.one, Transparency = 1, Anchored = true,
		CanCollide = false, CanTouch = false, CanQuery = false, CastShadow = false,
	})
	local gui = Theme.New("BillboardGui", { Name = "Odds", Parent = part, Adornee = part, Size = size(1), LightInfluence = 0, Enabled = false })
	local label = Theme.Label({ Name = "Words", Parent = gui, Size = UDim2.fromScale(1, 1) })
	return setmetatable({ Part = part, Gui = gui, Label = label, Number = 1, Run = 0 }, OddsTag)
end

function OddsTag:Place(position)
	self.Part.Position = position
end

-- Counts from the number showing up to this one. Common is no news, so 1 shows nothing.
function OddsTag:Set(oneIn, color)
	self.Run += 1 -- stops a count that is still going
	local run, from = self.Run, self.Number
	self.Gui.Enabled = oneIn > 1
	if oneIn <= 1 then
		self.Number = 1
		return
	end
	self.Label.TextColor3 = color
	-- Rarer punches harder
	local rest = if oneIn >= BIG then 1.25 else 1
	self.Gui.Size = size(rest * (1.3 + 0.07 * math.log10(oneIn)))
	TweenService:Create(self.Gui, PUNCH, { Size = size(rest) }):Play()
	task.spawn(function()
		local start = os.clock()
		while self.Run == run do
			local done = math.min((os.clock() - start) / COUNT, 1)
			self.Number = math.max(2, math.round(from + (oneIn - from) * done))
			self.Label.Text = odds(self.Number)
			if done == 1 then
				break
			end
			task.wait()
		end
	end)
end

function OddsTag:Destroy()
	self.Run += 1
	self.Part:Destroy()
end

return OddsTag
