--!nonstrict
-- OrderState: keeps the latest OrdersUpdated state from the server and turns the server's
-- OrderInfo into what the order screens show. Live integrity comes from PackageDamaged.
--
-- Server OrderInfo (OrderService.publicOrder): Id, PackageType, PackageName, Integrity, Weight,
-- Rule, Zone, ZoneName, DestinationName, DropZonePosition, BasePay, EstimatedPay, TimeLimit,
-- Deadline, Attempts.

local Remotes = require(script.Parent.Remotes)

local OrderState = {}

OrderState.Offers = {} -- { view }
OrderState.Active = nil -- view?
OrderState.HostUserId = nil

local changed = Instance.new("BindableEvent")
OrderState.Changed = changed.Event -- fires (activeChanged: boolean)

local RULE_TEXT = {
	TimeLimit = "Deliver before the timer runs out",
	UprightOnly = "Landing upside down counts as Broken",
	NeedsCannon = "Needs a Cannon or better",
}

-- 1 (sturdy) .. 5 (extremely fragile) from max Integrity.
function OrderState.fragility(integrity: number?): number
	if not integrity then
		return 1
	elseif integrity <= 15 then
		return 5
	elseif integrity <= 25 then
		return 4
	elseif integrity <= 40 then
		return 3
	elseif integrity <= 60 then
		return 2
	end
	return 1
end

function OrderState.view(o)
	if not o then
		return nil
	end
	local rule = o.Rule
	local ruleText = rule and RULE_TEXT[rule] or nil
	if rule == "TimeLimit" and o.TimeLimit then
		ruleText = ("Deliver within %d s of accepting"):format(o.TimeLimit)
	end
	return {
		id = o.Id,
		packageName = o.PackageName or "Package",
		destination = o.DestinationName or "?",
		zone = o.ZoneName,
		integrity = o.Integrity,
		fragility = OrderState.fragility(o.Integrity),
		payout = o.EstimatedPay or o.BasePay or 0,
		rule = rule,
		ruleText = ruleText,
		deadline = if o.Deadline and o.Deadline > 0 then o.Deadline else nil,
		attempts = o.Attempts or 0,
		rarity = o.Rarity or "Common",
		rarityPay = o.RarityPay or 1,
		tutorial = o.Tutorial == true,
		integrityLeft = nil, -- filled from PackageDamaged
		maxIntegrity = nil,
	}
end

function OrderState.apply(state)
	state = state or {}
	local prev = OrderState.Active
	local active = OrderState.view(state.Active)
	-- keep the live integrity while the same attempt is in flight
	if active and prev and prev.id == active.id and prev.attempts == active.attempts then
		active.integrityLeft = prev.integrityLeft
		active.maxIntegrity = prev.maxIntegrity
	end
	OrderState.Active = active
	OrderState.HostUserId = state.HostUserId
	table.clear(OrderState.Offers)
	for i, o in state.Offers or {} do
		OrderState.Offers[i] = OrderState.view(o)
	end
	local activeChanged = (prev and prev.id) ~= (active and active.id)
	changed:Fire(activeChanged)
end

function OrderState.init()
	Remotes.on(Remotes.Names.OrdersUpdated, OrderState.apply)
	Remotes.on(Remotes.Names.PackageDamaged, function(info)
		local a = OrderState.Active
		if a and info and info.OrderId == a.id then
			a.integrityLeft = info.Integrity
			a.maxIntegrity = info.MaxIntegrity
			changed:Fire(false)
		end
	end)
end

return OrderState
