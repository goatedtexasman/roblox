-- Client entry point. Loads and starts every controller. Each runs in its own thread, so an
-- error in one leaves the others working.
if not game:IsLoaded() then
	game.Loaded:Wait()
end

local Controllers = script.Parent.Controllers
for _, name in {
	"HudController", "ShopController", "DropController", "GuideController", "PromptController", "PromptSignController", "SprintController", -- screens
	"RevealController", "CutsceneController", "SmashController", "FallingController", "BonkController", -- safes landing
	"AnimationController", "PetController", "InviteController",
	"SoundController", "MusicController", "LootController", "AlertController", "LuckyController", "ChatController", "LightingController",
} do
	task.spawn(function()
		require(Controllers[name]).Start()
	end)
end
