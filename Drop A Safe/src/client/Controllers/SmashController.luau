-- A safe hits the ground: debris, dust, sparks, flash, scorch mark, sound and camera punch,
-- all bigger for longer falls. Then the loot roll: with the cutscene for the player who dropped it,
-- just the roll in the wreck for anyone nearby.
local Lighting = game:GetService("Lighting")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Shared = game:GetService("ReplicatedStorage").Shared
local LootConfig = require(Shared.Config.Loot)
local Safes = require(Shared.Config.Safes)
local Models = require(Shared.Util.Models)
local Format = require(Shared.Util.Format)
local Remotes = require(Shared.Remotes)
local Burst = require(script.Parent.Parent.Effects.Burst)
local CameraFx = require(script.Parent.Parent.Effects.CameraFx)
local Chunks = require(script.Parent.Parent.Effects.Chunks)
local Sounds = require(script.Parent.Parent.Effects.Sounds)
local LootRoll = require(script.Parent.Parent.Effects.LootRoll)
local CutsceneController = require(script.Parent.CutsceneController)
local LootController = require(script.Parent.LootController)
local RevealController = require(script.Parent.RevealController)

local SmashController = {}
local player = Players.LocalPlayer
local rng = Random.new()
local BIGGEST_FALL = 600
local ROLL_DISTANCE = 250 -- further away nobody sees the roll
local STONE = Color3.fromRGB(165, 170, 180)
local flash

local function screenFlash(strength)
	if GuiService.ReducedMotionEnabled then
		return
	end
	flash.Brightness = strength
	TweenService:Create(flash, TweenInfo.new(0.25), { Brightness = 0 }):Play()
end

-- What each wrecked thing paid floats up from it. In the cutscene the camera is right there, so
-- it is small and stays behind the safe.
local function payout(spot, cash)
	local close = player:GetAttribute("Cutscene")
	local width = if close then 5 else 11
	local part = Burst.Part({ Name = "WreckCash", Size = Vector3.one, Transparency = 1, Position = spot + Vector3.new(0, 3, 0) })
	local label = Models.Label(part, { { "+" .. Format.Cash(cash), Color3.fromRGB(110, 255, 120) } }, { Width = width, MaxDistance = 700 })
	label.Size = UDim2.fromScale(width, width * 0.36)
	label.AlwaysOnTop = not close
	TweenService:Create(part, TweenInfo.new(1.8, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = spot + Vector3.new(0, 13, 0) }):Play()
	task.delay(1.8, part.Destroy, part)
end

local function onSmashed(info)
	local tier = Safes[1]
	for _, candidate in Safes do
		if candidate.Id == info.SafeId then
			tier = candidate
		end
	end
	local position = info.Position
	if info.LootPosition and position.Y - info.LootPosition.Y < 10 then
		-- It hit the roof of a car or a stall, which is gone now: the crater is on the ground
		position = Vector3.new(position.X, math.min(position.Y, info.LootPosition.Y - 2.6), position.Z)
	end
	local mine = info.OwnerId == player.UserId
	local item = info.LootId and LootConfig.ById[info.LootId]
	local fall = math.clamp(info.Fall / BIGGEST_FALL, 0, 1)
	local camera = workspace.CurrentCamera
	local distance = if camera then (camera.CFrame.Position - position).Magnitude else 0
	local detail = Burst.Detail(position)

	if mine then
		-- Always worth seeing from the top of the tower
		detail = math.max(detail, 0.35)
	end
	if detail > 0 then
		local scale = 1 + fall
		local speed = 28 + fall * 60
		-- With an owner the safe itself stays whole for the opening, so only bits come off now
		Chunks.Throw(position, (if info.RevealAt then 7 else 18) * detail, tier.Color, tier.Material, speed)
		Chunks.Throw(position, 9 * detail, STONE, Enum.Material.Concrete, speed * 0.8)
		Burst.Emit(position + Vector3.new(0, 1.5, 0), {
			{ Burst.Dust(scale, Color3.fromRGB(205, 198, 185)), 34 * detail },
			{ Burst.Sparks(scale, Color3.fromRGB(255, 190, 80)), (30 + 30 * fall) * detail },
		}, Color3.fromRGB(255, 215, 140))
		Burst.FlashBall(position + Vector3.new(0, 2, 0), 7 + fall * 9, Color3.fromRGB(255, 245, 215))
		Burst.Scorch(position, 6 + fall * 9)
		for _, spot in info.Wrecked or {} do
			if typeof(spot) == "Vector3" then
				Chunks.Throw(spot, (if mine and info.RevealAt then 4 else 8) * detail, Color3.fromHSV(rng:NextNumber(), 0.55, 0.9), Enum.Material.Metal, speed)
				if detail >= 0.5 then
					Burst.Emit(spot, { { Burst.Dust(0.7, Color3.fromRGB(120, 118, 125)), 10 * detail } })
				end
			end
		end
	end
	Burst.Shockwave(position, 12 + fall * 40, Color3.fromRGB(255, 240, 200), 0.45 + fall * 0.2)
	if item and not info.RevealAt then
		-- Nobody's loot, so no mystery: a second ring in its colour tells everyone how good it is
		local rarity = LootConfig.RarityById[item.Rarity]
		local rank = table.find(LootConfig.Rarities, rarity) or 1
		if rank >= 3 then
			task.delay(0.12, function()
				Burst.Shockwave(position, 10 + rank * 7, rarity.Color, 0.8)
				Burst.Emit(position + Vector3.new(0, 3, 0), { { Burst.Sparks(1 + rank * 0.15, rarity.Color), (rank * 10) * math.max(detail, 0.2) } }, rarity.Color)
			end)
		end
	end

	-- Three layers, up to 1.6x louder and deeper from the top floor
	-- The cutscene puts your ears right next to it, so it is turned down there.
	local loud = (1 + fall * 0.6) * (if mine and player:GetAttribute("Cutscene") then 0.5 else 1)
	Sounds.Cue("Boom", position, loud, 0.62 - fall * 0.15)
	Sounds.Cue("Metal", position, loud, rng:NextNumber(0.85, 1))
	Sounds.Cue("Rubble", position, loud, rng:NextNumber(0.9, 1.1))
	if #(info.Wrecked or {}) > 0 then
		Sounds.Cue("Wreck", position)
		if mine and info.WreckCash then
			for _, spot in info.Wrecked do
				payout(spot, info.WreckCash)
			end
		end
	end

	-- Close smashes hit everyone hard. Far ones are only felt by the player who dropped the safe.
	local near = math.clamp(1 - distance / 280, 0, 1)
	local feel = (if mine then math.max(near, 0.45) else near) * (0.55 + fall * 0.65)
	if feel > 0.03 then
		CameraFx.Shake(feel * 1.6)
		CameraFx.Punch(feel * 1.8)
		CameraFx.Fov(feel * 14)
		screenFlash(feel * 0.16)
	end
	if not item or not info.RevealAt then
		return
	end
	if not mine then
		if distance < ROLL_DISTANCE then
			LootRoll.Play({ Item = item, Tier = tier, Position = info.LootPosition, RevealAt = info.RevealAt })
		end
	elseif not CutsceneController.Land(info, item, tier) then
		LootController.Unveil(info.RevealAt)
		RevealController.Show(item, info.Luck)
	end
end

function SmashController.Start()
	flash = Instance.new("ColorCorrectionEffect")
	flash.Name = "SmashFlash"
	flash.Parent = Lighting
	Remotes.Smashed.OnClientEvent:Connect(onSmashed)
end

return SmashController
