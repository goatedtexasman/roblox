--[[
	Rules of the upgrade tree. Shared, so the menu shows exactly what the server will sell.
	Every function takes a get(stat) that returns the player's level, or nil before it loads.

	State of a node:
	  "Owned"    every level bought
	  "Open"     the next one to buy
	  "Mystery"  one step past an open node: shown as "?"
	  "Hidden"   further away
]]
local Upgrades = require(script.Parent.Parent.Config.Upgrades)

local Tree = {}
Tree.Nodes = Upgrades.Nodes
Tree.ById = {} -- nodes also get From, the level their first purchase starts at

local reached = {}
for _, node in Tree.Nodes do
	node.From = reached[node.Stat] or Upgrades[node.Stat].Start
	reached[node.Stat] = node.To
	Tree.ById[node.Id] = node
end
for _, id in Upgrades.Order do
	assert(reached[id] == Upgrades[id].Max, "The tree does not hold every level of " .. id)
end
for _, node in Tree.Nodes do
	assert(node.After == "Hub" or Tree.ById[node.After], "Nothing opens " .. node.Id)
end

-- For passing to the functions below
function Tree.Reader(player)
	return function(stat)
		return player:GetAttribute(stat)
	end
end

function Tree.Level(stat, get)
	return get(stat) or Upgrades[stat].Start
end

function Tree.State(node, get)
	local level = Tree.Level(node.Stat, get)
	if level >= node.To then
		return "Owned"
	end
	-- Something half bought stays open, whatever came before it
	if level > node.From then
		return "Open"
	end
	if level < node.From then
		-- An earlier node of the same stat comes first
		local before = Tree.ById[node.After]
		return if before and Tree.State(before, get) == "Open" then "Mystery" else "Hidden"
	end
	if node.After == "Hub" then
		return "Open"
	end
	local state = Tree.State(Tree.ById[node.After], get)
	return if state == "Owned" then "Open" elseif state == "Open" then "Mystery" else "Hidden"
end

-- Price of the next level in an open node
function Tree.Cost(node, get)
	return Upgrades[node.Stat].Cost(Tree.Level(node.Stat, get))
end

-- The node a stat's next level is in, or nil at the maximum
function Tree.NodeFor(stat, get)
	local level = Tree.Level(stat, get)
	for _, node in Tree.Nodes do
		if node.Stat == stat and level >= node.From and level < node.To then
			return node
		end
	end
	return nil
end

return Tree
