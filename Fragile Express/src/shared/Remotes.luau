--[[
	Remotes (ReplicatedStorage.Shared.Remotes)
	Single list of every network event. The server creates them under
	ReplicatedStorage.Remotes on start; clients wait for them.

	Usage (either side):  local Remotes = require(Shared.Remotes)
	                      Remotes.Get("AcceptOrder"):FireServer(offerId)

	See README.md "UI contract" for each event's payload.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Remotes = {}

-- Names marked (doc) come from the design doc's "System names" table; the
-- rest are additions this scripting pass needed.
Remotes.Events = {
	-- Client -> Server
	"AcceptOrder", -- (doc) (offerId: string?)  nil drops the active order
	"JoinCrew", -- (doc) (hostUserId: number?)  nil or own id = go solo
	"LaunchRequest", -- (doc) (action: "Charge" | "Release" | "Cancel" | "Exit" | "Mode", arg: any?)
	"BuyUpgrade", -- (doc) (id: "Power" | "AimAssist" | "BubbleWrap" | "Reload" | "Cannon" | "MegaCannon")

	-- Server -> Client
	"DeliveryResolved", -- (doc) (info: DeliveryResolvedInfo)  to every crew member
	"OrdersUpdated", -- (state: { HostUserId, Offers: {OrderInfo}, Active: OrderInfo? })
	"OpenOrderBoard", -- ()  player used the Order Board prompt
	"PackageDamaged", -- (info: { PackageId, OrderId, Integrity, MaxIntegrity, Damage, Position })  all clients
	"Launched", -- (info: { Launcher: Model, UserId, Mode, Power, Velocity, PackageId? })  all clients, for VFX/SFX
	"Notify", -- (text: string, kind: "info" | "good" | "bad")
	"RagdollStart", -- (muzzle: CFrame, velocity: Vector3)  internal: RagdollClient
	"RagdollEnd", -- ()  internal: RagdollClient
	"ComboUpdated", -- (info: { Event, Links, PackageName, UserId, RelayDeadline?, Result? })  to every crew member
	"ZoneUnlocked", -- (info: { Zone, Name, PayMultiplier })  to every crew member when the host's Stars open a zone
	"OnboardingStep", -- (step: "Start" | "Launched" | "Done", info: { Target: Vector3?, Board: Vector3? })
	"Announcement", -- (text: string, kind: "legendary" | "combo")  to every player
}

Remotes.UnreliableEvents = {
	"AimLauncher", -- Client -> Server (yaw: number, pitch: number) degrees, ~15 Hz while operating
}

local FOLDER_NAME = "Remotes"

local function getFolder(): Folder
	if RunService:IsServer() then
		local folder = ReplicatedStorage:FindFirstChild(FOLDER_NAME)
		if not folder then
			folder = Instance.new("Folder")
			folder.Name = FOLDER_NAME
			folder.Parent = ReplicatedStorage
		end
		return folder :: Folder
	end
	return ReplicatedStorage:WaitForChild(FOLDER_NAME) :: Folder
end

-- Server only: create every remote. Called once by Main.server.
function Remotes.Init()
	assert(RunService:IsServer(), "Remotes.Init is server-only")
	local folder = getFolder()
	for _, name in Remotes.Events do
		if not folder:FindFirstChild(name) then
			local e = Instance.new("RemoteEvent")
			e.Name = name
			e.Parent = folder
		end
	end
	for _, name in Remotes.UnreliableEvents do
		if not folder:FindFirstChild(name) then
			local e = Instance.new("UnreliableRemoteEvent")
			e.Name = name
			e.Parent = folder
		end
	end
end

function Remotes.Get(name: string): any
	local folder = getFolder()
	if RunService:IsServer() then
		local r = folder:FindFirstChild(name)
		assert(r, "Unknown remote " .. name .. " (did Remotes.Init run?)")
		return r
	end
	return folder:WaitForChild(name)
end

return Remotes
