--!nonstrict
-- Fragile Express UI entry point (LocalScript). Lives in StarterPlayer > StarterPlayerScripts.
-- Every other file in this folder is a ModuleScript child of this LocalScript.

local Remotes = require(script.Remotes)
local Theme = require(script.Theme)

Remotes.init()
require(script.OrderState).init()

local HUD = require(script.HUD).new()
require(script.OrderCard).new()
require(script.PowerMeter).new()
require(script.ResultPopup).new()
require(script.OrderBoard).new()
require(script.ComboCounter).new()
require(script.ZoneUnlockPopup).new()
require(script.Onboarding).new()
local upgradeShop = require(script.UpgradeShop).new()
local crewPanel = require(script.CrewPanel).new()
local shop = require(script.Shop).new(function(text, kind)
	HUD:toast(text, kind)
end)

HUD:addMenuButton("UpgradesButton", "⬆", "Upgrades", Theme.Colors.Secondary, upgradeShop.modal.toggle)
HUD:addMenuButton("CrewButton", "👥", "Crew", Theme.Colors.Purple, crewPanel.modal.toggle)
HUD:addMenuButton("ShopButton", "🛒", "Shop", Theme.Colors.Primary, shop.modal.toggle)

if Remotes.MockMode then
	require(script.Mock)()
end
