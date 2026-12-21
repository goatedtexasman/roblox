--!nonstrict
-- Theme: colors, fonts, sizes and tunable numbers shared by every Fragile Express screen.
-- Bright, cartoony, high-contrast so it reads on small phone screens.

local Theme = {}

Theme.Colors = {
	Primary = Color3.fromRGB(255, 170, 35), -- delivery orange
	Secondary = Color3.fromRGB(70, 160, 255), -- sky blue
	Success = Color3.fromRGB(85, 205, 90),
	Danger = Color3.fromRGB(255, 80, 80),
	Warning = Color3.fromRGB(255, 205, 60),
	Purple = Color3.fromRGB(175, 110, 255),
	Panel = Color3.fromRGB(42, 46, 78),
	PanelLight = Color3.fromRGB(62, 68, 110),
	PanelDark = Color3.fromRGB(28, 30, 54),
	Text = Color3.fromRGB(255, 255, 255),
	TextDim = Color3.fromRGB(190, 196, 232),
	Stroke = Color3.fromRGB(18, 20, 38),
	Cash = Color3.fromRGB(110, 225, 80),
	Star = Color3.fromRGB(255, 212, 50),
	StarEmpty = Color3.fromRGB(78, 82, 112),
	Disabled = Color3.fromRGB(105, 108, 130),
	Gold = Color3.fromRGB(255, 196, 40),
}

Theme.Font = Enum.Font.FredokaOne -- headings, numbers, buttons
Theme.FontBody = Enum.Font.GothamBold -- small body text

Theme.Corner = UDim.new(0, 14)

-- Everything is laid out in pixels for this reference screen, then a UIScale
-- shrinks or grows it to the player's viewport (see Util.autoScale).
Theme.ReferenceSize = Vector2.new(900, 500)
Theme.MinScale = 0.6
Theme.MaxScale = 1.4

-- Fragility levels 1..5 (1 = sturdy, 5 = extremely fragile).
Theme.FragilityLabels = { "Sturdy", "Careful", "Fragile", "Very fragile", "EXTREMELY FRAGILE" }
Theme.FragilityColors = {
	Color3.fromRGB(85, 205, 90),
	Color3.fromRGB(170, 215, 70),
	Color3.fromRGB(255, 205, 60),
	Color3.fromRGB(255, 140, 50),
	Color3.fromRGB(255, 70, 90),
}

-- Delivery Result names come from the design doc (DeliveryResult enum).
Theme.Results = {
	Perfect = { title = "PERFECT DELIVERY!", color = Color3.fromRGB(255, 212, 50), stars = 3, quip = "Not a scratch on it!" },
	Good = { title = "DELIVERED!", color = Color3.fromRGB(85, 205, 90), stars = 2, quip = "A few bumps. Customer is happy." },
	Dented = { title = "DENTED...", color = Color3.fromRGB(255, 150, 50), stars = 1, quip = "It rattles now. That's normal, right?" },
	Broken = { title = "TOTAL WRECK!", color = Color3.fromRGB(255, 80, 80), stars = 0, quip = "Well... it arrived. In pieces." },
	Missed = { title = "MISSED!", color = Color3.fromRGB(150, 155, 185), stars = 0, quip = "The order is back on the board." },
}

return Theme
