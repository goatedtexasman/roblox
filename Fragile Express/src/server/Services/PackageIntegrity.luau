--[[
	PackageIntegrity
	Per-package component that turns hard hits into Integrity loss.

	damage = max(0, impactSpeed - 20) x 1.5            (design doc)
	  x 0.5 if the hit was on a SoftSurface (tagged part, or attribute Soft = true)
	  x 0.5 while a self-launching player carries the package

	"Impact speed" is measured as the sudden change in velocity within one
	physics step, which catches hits from any direction and ignores gravity
	(~3 studs/s per step).
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local PackageIntegrity = {}
PackageIntegrity.__index = PackageIntegrity

export type Component = typeof(setmetatable(
	{} :: {
		Part: BasePart,
		Integrity: number,
		MaxIntegrity: number,
		LastVelocity: Vector3,
		LastSoftTouch: number,
		SoftMultiplier: number,
		Pending: { Damage: number, At: number }?,
		FirstTouch: number?,
		CreatedAt: number,
		Carried: boolean,
		Paused: boolean,
		Connection: RBXScriptConnection?,
	},
	PackageIntegrity
))

local function isSoft(hit: BasePart): boolean
	if CollectionService:HasTag(hit, Config.Tags.SoftSurface) or hit:GetAttribute("Soft") == true then
		return true
	end
	local model = hit:FindFirstAncestorWhichIsA("Model")
	return model ~= nil and CollectionService:HasTag(model, Config.Tags.SoftSurface)
end

local function isIgnored(hit: BasePart): boolean
	-- Do not count the launcher that fired it, or other packages' shards.
	local model = hit:FindFirstAncestorWhichIsA("Model")
	if model and CollectionService:HasTag(model, Config.Tags.Launcher) then
		return true
	end
	return hit:GetAttribute("Shard") == true
end

function PackageIntegrity.new(part: BasePart, integrity: number, maxIntegrity: number): Component
	local self = setmetatable({
		Part = part,
		Integrity = integrity,
		MaxIntegrity = maxIntegrity,
		LastVelocity = part.AssemblyLinearVelocity,
		LastSoftTouch = -math.huge,
		SoftMultiplier = Config.Damage.SoftSurfaceMultiplier,
		Pending = nil :: { Damage: number, At: number }?,
		FirstTouch = nil,
		CreatedAt = os.clock(),
		Carried = false,
		Paused = false,
		Connection = nil,
	}, PackageIntegrity)

	self.Connection = part.Touched:Connect(function(hit)
		if self.Paused or isIgnored(hit) then
			return
		end
		if self.Carried and part.Parent and hit:IsDescendantOf(part.Parent) then
			return
		end
		local now = os.clock()
		if isSoft(hit) then
			-- A part's SoftMultiplier attribute overrides the default (Drop Zone
			-- crash mats are softer than hay). Keep the softest touch in the window.
			local mult = hit:GetAttribute("SoftMultiplier")
			if typeof(mult) ~= "number" then
				mult = Config.Damage.SoftSurfaceMultiplier
			end
			if now - self.LastSoftTouch >= 0.12 or mult < self.SoftMultiplier then
				self.SoftMultiplier = mult
			end
			self.LastSoftTouch = now
		end
		if not self.Carried and not self.FirstTouch and now - self.CreatedAt > Config.Damage.LaunchGrace then
			self.FirstTouch = now
		end
	end)
	part:SetAttribute("Integrity", integrity)
	part:SetAttribute("MaxIntegrity", maxIntegrity)
	return self
end

local SOFT_WINDOW = 0.12 -- seconds a hard impact waits for its soft Touched event

-- Call every Heartbeat. Returns damage dealt this step (0 if none).
function PackageIntegrity.Step(self: Component): number
	local part = self.Part
	local v = part.AssemblyLinearVelocity
	local dv = (v - self.LastVelocity).Magnitude
	self.LastVelocity = v
	if self.Paused then
		return 0 -- held in a Catch Net: no damage
	end
	local now = os.clock()
	if now - self.CreatedAt < Config.Damage.LaunchGrace then
		return 0
	end
	local d = Config.Damage
	local fresh = math.max(0, dv - d.SafeImpact) * d.DamagePerStud
	local damage = 0
	-- Touched fires a frame or two AFTER the velocity change. A hard impact with
	-- no soft touch yet waits up to SOFT_WINDOW for one before it counts in full.
	local pending = self.Pending
	if pending then
		local soft = self.LastSoftTouch > pending.At - SOFT_WINDOW
		if soft then
			damage += pending.Damage * self.SoftMultiplier
			self.Pending = nil
		elseif now - pending.At >= SOFT_WINDOW then
			damage += pending.Damage
			self.Pending = nil
		end
	end
	if fresh > 0 then
		if now - self.LastSoftTouch < SOFT_WINDOW then
			damage += fresh * self.SoftMultiplier
		elseif self.Pending then
			self.Pending.Damage += fresh
		else
			self.Pending = { Damage = fresh, At = now }
		end
	end
	if damage <= 0 then
		return 0
	end
	if self.Carried then
		damage *= d.CarriedMultiplier
	end
	if not self.Carried and not self.FirstTouch then
		self.FirstTouch = now
	end
	self.Integrity = math.max(0, self.Integrity - damage)
	part:SetAttribute("Integrity", self.Integrity)
	return damage
end

-- Resets the velocity history, e.g. after the package is dropped by a carrier.
function PackageIntegrity.Reset(self: Component)
	self.LastVelocity = self.Part.AssemblyLinearVelocity
	self.Pending = nil
	self.CreatedAt = os.clock()
	self.FirstTouch = nil
end

function PackageIntegrity.Destroy(self: Component)
	if self.Connection then
		self.Connection:Disconnect()
		self.Connection = nil
	end
end

return PackageIntegrity
