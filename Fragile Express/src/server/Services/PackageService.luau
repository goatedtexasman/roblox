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
	}
	active[id] = record
	return record
end

function PackageService.Launch(record: PackageRecord, velocity: Vector3)
	record.Part.AssemblyLinearVelocity = velocity
	record.Part.AssemblyAngularVelocity = Random.new():NextUnitVector() * 2
	record.Integrity:Reset()
end

-- Weld the package to a self-launching player's torso.
function PackageService.Attach(record: PackageRecord, player: Player)
	local character = player.Character
	local torso = character and (character:FindFirstChild("UpperTorso") or character:FindFirstChild("Torso")) :: BasePart?
	if not torso then
		return
	end
	local part = record.Part
	for _, d in record.Root:GetDescendants() do
		if d:IsA("BasePart") then
			d.Massless = true
		end
	end
	part.Massless = true
	part.CanCollide = false
	part.CFrame = torso.CFrame * CFrame.new(0, 0, -(torso.Size.Z / 2 + part.Size.Z / 2))
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = torso
	weld.Part1 = part
	weld.Parent = part
	record.Weld = weld
	record.Carrier = player
	record.Integrity.Carried = true
	part:SetAttribute("Carried", true)
end

-- Called by RagdollService when the carrier recovers: put the package down
-- at their feet and let the normal settle check run.
function PackageService.DropCarried(player: Player)
	for _, record in active do
		if record.Carrier == player and not record.Done then
			local part = record.Part
			if record.Weld then
				record.Weld:Destroy()
				record.Weld = nil
			end
			record.Carrier = nil
			record.Integrity.Carried = false
			part.Massless = false
			part.CanCollide = true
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
			if not record.Carrier.Parent then
				finish(record, outcomeAt(record, "Missed", "CarrierLeft"), 0)
			end
			continue
		end

		local speed = part.AssemblyLinearVelocity.Magnitude
		if speed < dz.RestSpeed and now - record.SpawnedAt > 0.5 then
			record.RestTimer += dt
			if record.RestTimer >= dz.RestTime then
				local inside = DropZone.Check(record.Order.DropZonePart, part.Position)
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
