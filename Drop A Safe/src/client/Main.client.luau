-- Client entry point. Loads every controller, then starts each one.
local Controllers = script.Parent.Controllers
for _, name in { "EffectsController", "HudController", "ShopController", "DropController", "GuideController", "PromptController" } do
	local controller = require(Controllers[name])
	task.spawn(controller.Start)
end
