--!nonstrict
-- Remotes: the RemoteEvent names the UI uses. They match the gameplay team's
-- ReplicatedStorage.Shared.Remotes list; the server creates them in ReplicatedStorage.Remotes.
--
-- If ReplicatedStorage.Remotes is missing while testing in Studio, the UI switches to
-- MOCK mode (see Mock.luau) so every screen can be previewed with no server scripts.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Remotes = {}

Remotes.FOLDER_NAME = "Remotes"

Remotes.Names = {
	-- client -> server
	AcceptOrder = "AcceptOrder", -- (offerId: string?) nil drops the active order
	JoinCrew = "JoinCrew", -- (hostUserId: number?) nil = go solo
	LaunchRequest = "LaunchRequest", -- ("Charge" | "Release", serverTime | "Cancel" | "Exit" | "Mode", "Package"|"Self")
	BuyUpgrade = "BuyUpgrade", -- (id: "Power"|"AimAssist"|"BubbleWrap"|"Reload"|"Cannon"|"MegaCannon")
	EquipSkin = "EquipSkin", -- UI GUESS, not on the server yet (skins are not in the MVP)

	-- server -> client
	OrdersUpdated = "OrdersUpdated", -- (state: { HostUserId, Offers = {OrderInfo}, Active = OrderInfo? })
	OpenOrderBoard = "OpenOrderBoard", -- ()
	DeliveryResolved = "DeliveryResolved", -- (info: DeliveryResolvedInfo)
	PackageDamaged = "PackageDamaged", -- ({ PackageId, OrderId, Integrity, MaxIntegrity, Damage, Position })
	Notify = "Notify", -- (text: string, kind: "info" | "good" | "bad")
	ComboUpdated = "ComboUpdated", -- ({ Event = "Catch"|"Relay"|"SetDown"|"End", Links, PackageName, UserId, RelayDeadline?, Result? })
	ZoneUnlocked = "ZoneUnlocked", -- ({ Zone, Name, PayMultiplier })
	OnboardingStep = "OnboardingStep", -- (step: "Start"|"Launched"|"Done", info)
	Announcement = "Announcement", -- (text: string, kind: "legendary"|"combo") server-wide
}

Remotes.MockMode = false

local folder: Instance? = nil
local handlers: { [string]: { (...any) -> () } } = {}
local mockServer: { [string]: (...any) -> ...any } = {}

function Remotes.init(timeout: number?)
	folder = ReplicatedStorage:WaitForChild(Remotes.FOLDER_NAME, timeout or 6)
	if not folder then
		if RunService:IsStudio() then
			Remotes.MockMode = true
			warn("[FragileUI] ReplicatedStorage.Remotes not found: running in MOCK mode (Studio preview only).")
		else
			warn("[FragileUI] ReplicatedStorage.Remotes not found: UI is waiting for the server.")
			task.spawn(function()
				folder = ReplicatedStorage:WaitForChild(Remotes.FOLDER_NAME)
			end)
		end
	end
end

-- Listen for a server -> client event.
function Remotes.on(name: string, fn: (...any) -> ())
	handlers[name] = handlers[name] or {}
	table.insert(handlers[name], fn)
	if Remotes.MockMode then
		return
	end
	task.spawn(function()
		while not folder do
			task.wait(1)
		end
		local remote = (folder :: Instance):WaitForChild(name, 30)
		if remote and (remote:IsA("RemoteEvent") or remote:IsA("UnreliableRemoteEvent")) then
			(remote :: any).OnClientEvent:Connect(fn)
		else
			warn(("[FragileUI] RemoteEvent %s.%s not found; that UI feature stays idle."):format(Remotes.FOLDER_NAME, name))
		end
	end)
end

-- Send a client -> server request.
function Remotes.fire(name: string, ...: any)
	if Remotes.MockMode then
		local fn = mockServer[name]
		if fn then
			task.spawn(fn, ...)
		end
		return
	end
	local remote = folder and folder:FindFirstChild(name)
	if remote and remote:IsA("RemoteEvent") then
		remote:FireServer(...)
	else
		warn(("[FragileUI] Tried to fire missing RemoteEvent %s"):format(name))
	end
end

-- Mock helpers: pretend the server fired `name` to this client / handle a client request.
function Remotes.emitLocal(name: string, ...: any)
	for _, fn in handlers[name] or {} do
		task.spawn(fn, ...)
	end
end

function Remotes.mockServerHandler(name: string, fn: (...any) -> ...any)
	mockServer[name] = fn
end

-- Server "good" / "bad" -> UI "success" / "error"
function Remotes.toastKind(kind: string?): string
	if kind == "good" or kind == "success" then
		return "success"
	elseif kind == "bad" or kind == "error" then
		return "error"
	end
	return "info"
end

return Remotes
