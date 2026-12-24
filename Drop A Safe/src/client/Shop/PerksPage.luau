-- The REBIRTH tab: one row per rebirth upgrade, bought with rebirth points.
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.Perks)
local Perks = require(Shared.Util.Perks)
local Remotes = require(Shared.Remotes)
local Theme = require(script.Parent.Parent.UI.Theme)
local Sounds = require(script.Parent.Parent.Effects.Sounds)

local PerksPage = {}
local player = Players.LocalPlayer

function PerksPage.New(parent)
	local frame = Theme.New("Frame", { Name = "Perks", Parent = parent, Visible = false, BackgroundTransparency = 1 })
	local points = Theme.Text({ Name = "Points", Parent = frame, FontFace = Theme.Font, TextColor3 = Theme.Gold, TextXAlignment = Enum.TextXAlignment.Center })
	local rows = {}
	for i, id in Config.Order do
		local row = Theme.New("Frame", { Name = id, Parent = frame, BackgroundColor3 = Theme.Inset, BorderSizePixel = 0 }, { Theme.Corner() })
		local title = Theme.Text({ Name = "Title", Parent = row, FontFace = Theme.Font })
		local line = Theme.Text({ Name = "Line", Parent = row, TextColor3 = Theme.Muted })
		local buy = Theme.Button({ Name = "Buy", Parent = row, AnchorPoint = Vector2.new(1, 0.5) })
		buy.Activated:Connect(function()
			Remotes.BuyPerk:FireServer(id)
		end)
		rows[i] = { Id = id, Frame = row, Title = title, Line = line, Buy = buy }
	end

	local page = { Frame = frame }

	function page.Refresh()
		local have = Perks.Points(player)
		points.Text = if (player:GetAttribute("Rebirths") or 0) == 0 then "REBIRTH TO EARN POINTS" else "REBIRTH POINTS: " .. have
		for _, row in rows do
			local perk, level = Config[row.Id], Perks.Level(player, row.Id)
			local full = level >= perk.Max
			local can = not full and have >= perk.Cost
			row.Title.Text = string.upper(perk.Name) .. "  " .. level .. "/" .. perk.Max
			row.Line.Text = if full then perk.Line(level) else "Next: " .. perk.Line(level + 1)
			row.Buy.Text = if full then "MAX" else perk.Cost .. (if perk.Cost == 1 then " POINT" else " POINTS")
			row.Buy.BackgroundColor3 = if can then Theme.Green else Theme.Off
			row.Buy.TextColor3 = if can then Theme.Ink else Theme.Muted
		end
	end

	function page.Layout(small)
		local head, gap = if small then 24 else 40, if small then 4 else 8
		points.Size, points.TextSize = UDim2.new(1, 0, 0, head), if small then 18 else 30
		local share = 1 / #rows
		for i, row in rows do
			row.Frame.Position = UDim2.new(0, 0, share * (i - 1), head * (1 - share * (i - 1)) + gap)
			row.Frame.Size = UDim2.new(1, 0, share, -head * share - gap)
			row.Title.Position, row.Title.Size, row.Title.TextSize = UDim2.new(0, 10, 0, 0), UDim2.new(0.66, -10, 0.55, 0), if small then 17 else 28
			row.Line.Position, row.Line.Size, row.Line.TextSize = UDim2.new(0, 10, 0.55, 0), UDim2.new(0.66, -10, 0.45, 0), if small then 12 else 18
			row.Buy.Position, row.Buy.Size, row.Buy.TextSize = UDim2.new(1, -6, 0.5, 0), UDim2.new(0.3, 0, 1, -10), if small then 17 else 28
		end
	end

	function page.First()
		return rows[1].Buy
	end

	local function changed()
		if frame.Visible then
			page.Refresh()
		end
	end
	player:GetAttributeChangedSignal("Rebirths"):Connect(changed)
	for _, id in Config.Order do
		local had = player:GetAttribute(id) -- nil until the save has loaded, which is not a purchase
		player:GetAttributeChangedSignal(id):Connect(function()
			local now = player:GetAttribute(id)
			if had and now > had then
				Sounds.Cue("Upgrade")
			end
			had = now
			changed()
		end)
	end
	page.Refresh()
	return page
end

return PerksPage
