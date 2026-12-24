-- The helicopter and the pendulum under it, calculated by us so it never depends on loose physics.
-- State: x, z, vx, vz (helicopter) and ox, oz, ovx, ovz (magnet, relative to the helicopter).
local Swing = {}

function Swing.new(x, z)
	return { x = x, z = z, vx = 0, vz = 0, ox = 0, oz = 0, ovx = 0, ovz = 0, rope = 22 }
end

local function step(s, dt, inX, inZ, mass, c)
	local top = c.TopSpeed / (1 + mass / c.MassSpeed)
	local limit = c.Acceleration / (1 + mass / c.MassHandling)
	local ax = (inX * top - s.vx) * c.Response
	local az = (inZ * top - s.vz) * c.Response
	local size = math.sqrt(ax * ax + az * az)
	if size > limit then
		ax, az = ax * limit / size, az * limit / size
	end

	s.vx += ax * dt
	s.vz += az * dt
	s.x = math.clamp(s.x + s.vx * dt, -c.HalfSize, c.HalfSize)
	s.z = math.clamp(s.z + s.vz * dt, -c.HalfSize, c.HalfSize)

	-- A heavy ball keeps swinging longer
	local damping = c.Damping / (1 + mass / c.MassHandling)
	local pull = c.Gravity / s.rope
	s.ovx += (-pull * s.ox - damping * s.ovx - ax) * dt
	s.ovz += (-pull * s.oz - damping * s.ovz - az) * dt
	s.ox += s.ovx * dt
	s.oz += s.ovz * dt

	local far = math.sqrt(s.ox * s.ox + s.oz * s.oz)
	local most = s.rope * 0.9
	if far > most then
		s.ox, s.oz = s.ox * most / far, s.oz * most / far
		s.ovx *= 0.5
		s.ovz *= 0.5
	end
end

function Swing.step(s, dt, inX, inZ, lower, mass, config)
	local target = lower and config.RopeLong or config.RopeShort
	local move = config.RopeSpeed * dt
	s.rope += math.clamp(target - s.rope, -move, move)
	-- Small steps keep the swing the same on slow phones
	local count = math.max(1, math.ceil(dt * 120))
	for _ = 1, count do
		step(s, dt / count, inX, inZ, mass, config)
	end
end

-- World position of the magnet. It never goes under the ground.
function Swing.magnet(s, cruise, radius)
	local drop = math.sqrt(math.max(0, s.rope * s.rope - s.ox * s.ox - s.oz * s.oz))
	return s.x + s.ox, math.max(radius, cruise - drop), s.z + s.oz
end

return Swing
