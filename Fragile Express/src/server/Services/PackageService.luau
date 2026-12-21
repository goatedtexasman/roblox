--[[
	PackageService
	Spawns packages from Config.PackageData, runs PackageIntegrity on them, and
	decides how each flight ends. Physics is server-owned (network owner nil)
	so clients cannot fake a soft landing. A carried package is the exception:
	it rides on the player's client-owned character until they recover.

	Outcomes reported to OrderService through PackageService.OnOutcome:
	  "Delivered"  at rest inside the target Drop Zone (with fraction, bullseye, upright)
	  "Broken"     Integrity hit 0
	  "Missed"     at rest outside the zone, did not settle within 5 s of first
	               touch, or fell out of the world

	Package part attributes (for UI/VFX): PackageId, OrderId, PackageType,
	Integrity, MaxIntegrity, Broken, Carried. Packages live in Workspace.Packages.
	Optional art: put a Part, or a welded Model with PrimaryPart, named after
	the package id (e.g. "FishTank") in ServerStorage.Packages.
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Debris = game:GetService("Debris")
local HttpService = game:GetService("HttpService")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local PackageIntegrity = require(script.Parent.PackageIntegrity)
local DropZone = require(script.Parent.DropZone)

local PackageService = {}

export type Outcome = {
	Kind: string, -- "Delivered" | "Broken" | "Missed"
	Reason: string?,
	Fraction: number,
	Bullseye: boolean,
	Upright: boolean,
	Position: Vector3,
	Gentle: boolean, -- set down from a Catch Net: counts as Perfect
	ComboLinks: number, -- relay relaunches this package went through
}

export type PackageRecord = {
	Id: string,
	Part: BasePart,
	Root: Instance, -- what to destroy (part, or the model it came from)
	Order: any,
	Launcher: Player,
	Integrity: PackageIntegrity.Component,
	Carrier: Player?,
	Weld: WeldConstraint?,
	RestTimer: number,
	SpawnedAt: number,
	Done: boolean,
	-- Catch Net / relay (ComboTracker)
	Catcher: Player?, -- holding it in a Catch Net right now
	CaughtAt: number,
	Gentle: boolean, -- set down by a catcher
	ComboLinks: number,
	LaunchedAt: number,
}

-- Set by OrderService: (record, outcome) -> ()
PackageService.OnOutcome = nil :: ((PackageRecord, Outcome) -> ())?

local active: { [string]: PackageRecord } = {}
local folder: Folder

local function makePart(typeId: string): (BasePart, Instance)
	local def = Config.PackageData[typeId]
	local templates = ServerStorage:FindFirstChild("Packages")
	local template = templates and templates:FindFirstChild(typeId)
	local part: BasePart
	local root: Instance
	if template and template:IsA("BasePart") then
		part = template:Clone()
		root = part
	elseif template and template:IsA("Model") and template.PrimaryPart then
		local clone = template:Clone()
		for _, d in clone:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = false
				if d ~= clone.PrimaryPart then
					d.Massless = true
				end
			end
		end
		part = clone.PrimaryPart :: BasePart
		root = clone
	else
		part = Instance.new("Part")
		part.Size = def.Size
		part.Color = def.Color
		part.Material = Enum.Material.SmoothPlastic
		part.Transparency = def.Transparency or 0
		root = part
	end
	part.Name = "Package"
	part.Anchored = false
	part.CanCollide = true
	local density = Config.WeightDensity[def.Weight] or 0.7
	-- Low elasticity so packages settle instead of bouncing forever.
	part.CustomPhysicalProperties = PhysicalProperties.new(density, 0.7, 0.1, 1, 1)
	return part, root
end

-- Rarity look (design doc): Uncommon green trim, Rare blue glow, Epic purple
-- glow and trail, Legendary gold glow. Glows are visible to the whole server.
local function dressRarity(part: BasePart, root: Instance, rarity: string?)
	local def = Config.RarityDef(rarity)
	part:SetAttribute("Rarity", def.Name)
	if def.Name == "Common" then
		return
	end
	local box = Instance.new("SelectionBox")
	box.Name = "RarityTrim"
	box.Adornee = part
	box.Color3 = def.Color
	box.LineThickness = 0.08
	box.SurfaceTransparency = 1
	box.Parent = part
	if def.Name == "Uncommon" then
		return
	end
	local light = Instance.new("PointLight")
	light.Color = def.Color
	light.Range = if def.Name == "Legendary" then 18 else 12
	light.Brightness = 3
	light.Parent = part
	local hl = Instance.new("Highlight")
	hl.Name = "RarityGlow"
	hl.FillColor = def.Color
	hl.FillTransparency = 0.6
	hl.OutlineColor = def.Color
	hl.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
	hl.Adornee = root
	hl.Parent = part
	if def.Name == "Epic" or def.Name == "Legendary" then
		local a0 = Instance.new("Attachment")
		a0.Position = Vector3.new(0, part.Size.Y / 2, 0)
		a0.Parent = part
		local a1 = Instance.new("Attachment")
		a1.Position = Vector3.new(0, -part.Size.Y / 2, 0)
		a1.Parent = part
		local trail = Instance.new("Trail")
		trail.Attachment0 = a0
		trail.Attachment1 = a1
		trail.Color = ColorSequence.new(def.Color)
		trail.Transparency = NumberSequence.new(0.2, 1)
		trail.Lifetime = 0.6
		trail.LightEmission = 1
		trail.Parent = part
	end
end

local function shatter(part: BasePart)
	-- Placeholder; the VFX thread can replace it (listen for Broken = true).
	local rng = Random.new()
	for _ = 1, 8 do
		local shard = Instance.new("Part")
		shard.Size = part.Size * rng:NextNumber(0.15, 0.35)
		shard.Color = part.Color
		shard.Transparency = part.Transparency
		shard.CFrame = part.CFrame * CFrame.new(rng:NextUnitVector() * 0.5)
		shard.CanQuery = false
		shard:SetAttribute("Shard", true)
		shard.Parent = folder
		shard.AssemblyLinearVelocity = part.AssemblyLinearVelocity * 0.3 + rng:NextUnitVector() * 20
		Debris:AddItem(shard, 3)
	end
end

local function finish(record: PackageRecord, outcome: Outcome, despawnAfter: number)
	if record.Done then
		return
	end
	record.Done = true
	active[record.Id] = nil
	record.Integrity:Destroy()
	if record.Weld then
		record.Weld:Destroy()
	end
	record.Part:SetAttribute("Carried", false)
	if despawnAfter <= 0 then
		record.Root:Destroy()
	else
		Debris:AddItem(record.Root, despawnAfter)
	end
	local cb = PackageService.OnOutcome
	if cb then
		task.spawn(cb, record, outcome)
	end
end

local function outcomeAt(record: PackageRecord, kind: string, reason: string?): Outcome
	local part = record.Part
	local _, bullseye = DropZone.Check(record.Order.DropZonePart, part.Position)
	return {
		Kind = kind,
		Reason = reason,
		Fraction = record.Integrity.Integrity / record.Integrity.MaxIntegrity,
		Bullseye = kind == "Delivered" and bullseye,
		Upright = part.CFrame.UpVector.Y > 0.3,
		Position = part.Position,
		Gentle = record.Gentle,
		ComboLinks = record.ComboLinks,
	}
end

-- integrity: starting Integrity (PackageData + Bubble Wrap bonus).
function PackageService.Spawn(launcher: Player, order: any, cframe: CFrame, integrity: number): PackageRecord
	local part, root = makePart(order.PackageType)
	local id = HttpService:GenerateGUID(false)
	if root:IsA("Model") then
		root:PivotTo(cframe)
	else
		part.CFrame = cframe
	end
	part:SetAttribute("PackageId", id)
	part:SetAttribute("OrderId", order.Id)
	part:SetAttribute("PackageType", order.PackageType)
	part:SetAttribute("Broken", false)
	part:SetAttribute("Carried", false)
	part:SetAttribute("ComboLinks", 0)
	dressRarity(part, root, order.Rarity)
	root.Parent = folder
	part:SetNetworkOwner(nil)

	local record: PackageRecord = {
		Id = id,
		Part = part,
		Root = root,
		Order = order,
		Launcher = launcher,
		Integrity = PackageIntegrity.new(part, integrity, integrity),
		Carrier = nil,
		Weld = nil,
		RestTimer = 0,
		SpawnedAt = os.clock(),
		Done = false,
		Catcher = nil,
		CaughtAt = 0,
		Gentle = false,
		ComboLinks = 0,
		LaunchedAt = os.clock(),
	}
	active[id] = record
	return record
end

function PackageService.Launch(record: PackageRecord, velocity: Vector3)
	record.Part.AssemblyLinearVelocity = velocity
	record.Part.AssemblyAngularVelocity = Random.new():NextUnitVector() * 2
	record.Integrity:Reset()
	record.LaunchedAt = os.clock()
	record.SpawnedAt = os.clock()
	record.RestTimer = 0
end

local function weldTo(record: PackageRecord, anchor: BasePart, offset: CFrame)
	local part = record.Part
	for _, d in record.Root:GetDescendants() do
		if d:IsA("BasePart") then
			d.Massless = true
		end
	end
	part.Massless = true
	part.CanCollide = false
	part.CFrame = anchor.CFrame * offset
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = anchor
	weld.Part1 = part
	weld.Parent = part
	record.Weld = weld
end

local function unweld(record: PackageRecord)
	if record.Weld then
		record.Weld:Destroy()
		record.Weld = nil
	end
	local part = record.Part
	for _, d in record.Root:GetDescendants() do
		if d:IsA("BasePart") and d ~= part then
			d.Massless = true -- art parts stay massless; the PrimaryPart carries the mass
		end
	end
	part.Massless = false
	part.CanCollide = true
end

-- Weld the package to a self-launching player's torso.
function PackageService.Attach(record: PackageRecord, player: Player)
	local character = player.Character
	local torso = character and (character:FindFirstChild("UpperTorso") or character:FindFirstChild("Torso")) :: BasePart?
	if not torso then
		return
	end
	weldTo(record, torso, CFrame.new(0, 0, -(torso.Size.Z / 2 + record.Part.Size.Z / 2)))
	record.Carrier = player
	record.Integrity.Carried = true
	record.Part:SetAttribute("Carried", true)
end

-- Catch Net: the catcher holds the package in front of them, no damage.
function PackageService.Catch(record: PackageRecord, player: Player): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root or record.Done or record.Carrier then
		return false
	end
	weldTo(record, root, CFrame.new(0, 1, -(root.Size.Z / 2 + record.Part.Size.Z / 2 + 1.5)))
	record.Part.AssemblyLinearVelocity = Vector3.zero
	record.Carrier = player
	record.Catcher = player
	record.CaughtAt = os.clock()
	record.Integrity.Paused = true
	record.Part:SetAttribute("Carried", true)
	record.Part:SetAttribute("CaughtBy", player.UserId)
	return true
end

function PackageService.GetHeld(player: Player): PackageRecord?
	for _, r in active do
		if r.Catcher == player and not r.Done then
			return r
		end
	end
	return nil
end

-- Catcher sets the package down gently at their feet. Inside the zone this is
-- a Perfect delivery (design doc: "a catch counts as Perfect").
function PackageService.SetDown(player: Player): boolean
	local record = PackageService.GetHeld(player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not record or not root then
		return false
	end
	unweld(record)
	record.Carrier = nil
	record.Catcher = nil
	record.Gentle = true
	local part = record.Part
	part.CFrame = CFrame.new(root.Position + root.CFrame.LookVector * 2.5 - Vector3.new(0, 2, 0)) * root.CFrame.Rotation
	part.AssemblyLinearVelocity = Vector3.zero
	part.AssemblyAngularVelocity = Vector3.zero
	part:SetAttribute("Carried", false)
	part:SetAttribute("CaughtBy", 0)
	part:SetNetworkOwner(nil)
	record.Integrity:Reset() -- stays Paused: a gentle set-down can't break it
	record.SpawnedAt = os.clock()
	record.RestTimer = 0
	return true
end

-- Relay Slingshot: fire the held package again. Adds a combo link.
function PackageService.Relaunch(record: PackageRecord, muzzle: CFrame, velocity: Vector3)
	unweld(record)
	record.Carrier = nil
	record.Catcher = nil
	record.Gentle = false
	record.ComboLinks = math.min(record.ComboLinks + 1, Config.Catch.ComboMaxLinks)
	local part = record.Part
	part:SetAttribute("Carried", false)
	part:SetAttribute("CaughtBy", 0)
	part:SetAttribute("ComboLinks", record.ComboLinks)
	if record.Root:IsA("Model") then
		record.Root:PivotTo(muzzle)
	else
		part.CFrame = muzzle
	end
	part:SetNetworkOwner(nil)
	record.Integrity.Paused = false
	PackageService.Launch(record, velocity)
end

function PackageService.GetActive(): { [string]: PackageRecord }
	return active
end

-- Called by RagdollService when the carrier recovers: put the package down
-- at their feet and let the normal settle check run.
function PackageService.DropCarried(player: Player)
	for _, record in active do
		if record.Carrier == player and not record.Done then
			local part = record.Part
			unweld(record)
			record.Carrier = nil
			record.Catcher = nil
			record.Integrity.Carried = false
			record.Integrity.Paused = false
			part:SetAttribute("CaughtBy", 0)
			local character = player.Character
			local hrp = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if hrp then
				part.CFrame = CFrame.new(hrp.Position - Vector3.new(0, 1.5, 0)) * CFrame.Angles(0, select(2, hrp.CFrame:ToEulerAnglesYXZ()), 0)
			end
			part.AssemblyLinearVelocity = Vector3.zero
			part:SetAttribute("Carried", false)
			part:SetNetworkOwner(nil)
			record.Integrity:Reset()
			record.RestTimer = 0
		end
	end
end

function PackageService.IsOrderInFlight(orderId: string): boolean
	for _, r in active do
		if r.Order.Id == orderId and not r.Done then
			return true
		end
	end
	return false
end

function PackageService.CancelOrder(orderId: string)
	for _, r in active do
		if r.Order.Id == orderId then
			r.Done = true
			active[r.Id] = nil
			r.Integrity:Destroy()
			r.Root:Destroy()
		end
	end
end

local function step(dt: number)
	local dz = Config.DropZone
	local now = os.clock()
	for _, record in active do
		if record.Done then
			continue
		end
		local part = record.Part
		if not part.Parent or part.Position.Y < workspace.FallenPartsDestroyHeight + 25 then
			finish(record, outcomeAt(record, "Missed", "Lost"), 0)
			continue
		end

		local damage = record.Integrity:Step()
		if damage >= Config.Damage.MinDamageToReport then
			Remotes.Get("PackageDamaged"):FireAllClients({
				PackageId = record.Id,
				OrderId = record.Order.Id,
				Integrity = record.Integrity.Integrity,
				MaxIntegrity = record.Integrity.MaxIntegrity,
				Damage = damage,
				Position = part.Position,
			})
		end
		if record.Integrity.Integrity <= 0 then
			part:SetAttribute("Broken", true)
			shatter(part)
			finish(record, outcomeAt(record, "Broken"), 0)
			continue
		end

		if record.Carrier then
			-- Settling is decided after the carrier recovers and drops it.
			local carrier = record.Carrier :: Player
			if not carrier.Parent then
				finish(record, outcomeAt(record, "Missed", "CarrierLeft"), 0)
			elseif record.Catcher and not (record.Weld and record.Weld.Parent and record.Weld.Part0 and record.Weld.Part0:IsDescendantOf(workspace)) then
				-- Catcher reset or died: the package just falls.
				PackageService.DropCarried(carrier)
			end
			continue
		end

		local speed = part.AssemblyLinearVelocity.Magnitude
		if speed < dz.RestSpeed and now - record.SpawnedAt > 0.5 then
			record.RestTimer += dt
			if record.RestTimer >= dz.RestTime then
				local inside = DropZone.Check(record.Order.DropZonePart, part.Position)
				if not inside and record.Order.Tutorial then
					-- First-ever shot: a near miss on the hay field still counts.
					local zp = record.Order.DropZonePart
					local flat = Vector2.new(part.Position.X - zp.Position.X, part.Position.Z - zp.Position.Z).Magnitude
					local radius = zp:GetAttribute("Radius") or Config.DropZone.Radius
					inside = flat <= radius * Config.Onboarding.TutorialRadiusScale
				end
				if not inside and record.Order.Tutorial then
					print(("[Onboarding] tutorial package rested at %s, pad at %s"):format(tostring(part.Position), tostring(record.Order.DropZonePart.Position)))
				end
				if inside then
					finish(record, outcomeAt(record, "Delivered"), 3)
				else
					finish(record, outcomeAt(record, "Missed", "OutsideZone"), dz.MissedDespawn)
				end
				continue
			end
		else
			record.RestTimer = 0
		end

		local first = record.Integrity.FirstTouch
		if first and now - first > dz.SettleWindow then
			finish(record, outcomeAt(record, "Missed", "DidNotSettle"), dz.MissedDespawn)
		elseif not first and now - record.SpawnedAt > dz.MaxFlightTime then
			finish(record, outcomeAt(record, "Missed", "Lost"), 0)
		end
	end
end

function PackageService.Init()
	folder = workspace:FindFirstChild("Packages") :: Folder
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Packages"
		folder.Parent = workspace
	end
	RunService.Heartbeat:Connect(step)
	Players.PlayerRemoving:Connect(function(player)
		for _, r in active do
			if r.Launcher == player and r.Carrier == player then
				r.Done = true
				active[r.Id] = nil
				r.Integrity:Destroy()
				r.Root:Destroy()
			end
		end
	end)
end

return PackageService
