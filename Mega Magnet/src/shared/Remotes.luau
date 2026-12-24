-- Every client/server message
local RunService = game:GetService("RunService")

local EVENTS = {
	Report = "UnreliableRemoteEvent", -- client -> server: helicopter and magnet position
	Others = "UnreliableRemoteEvent", -- server -> clients: userId, helicopter, magnet
	Grab = "RemoteEvent", -- client: item part
	Release = "RemoteEvent", -- client
	Crash = "RemoteEvent", -- client
	State = "RemoteEvent", -- server: userId, haul, yard (nil = player left), walking, look
	Note = "RemoteEvent", -- server: text for this player
	Buy = "RemoteEvent", -- client: upgrade id
	Paint = "RemoteEvent", -- client: paint id to buy or put on
	NewHeli = "RemoteEvent", -- client: buy the next helicopter
	Met = "RemoteEvent", -- client: heard the uncle's story
	Land = "RemoteEvent", -- client: get out at my pad
	Profile = "RemoteEvent", -- server: this player's levels, paint, owned paints, met
	Ready = "RemoteEvent", -- client: listening, send me everyone's state
}

local Remotes = {}
for name, class in EVENTS do
	if RunService:IsServer() then
		local event = Instance.new(class)
		event.Name = name
		event.Parent = script
		Remotes[name] = event
	else
		Remotes[name] = script:WaitForChild(name)
	end
end
return Remotes
