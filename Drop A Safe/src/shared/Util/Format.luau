local Format = {}
local SUFFIX = { "", "K", "M", "B", "T", "Qa", "Qi" }

function Format.Number(n)
	local index = 1
	while n >= 1000 and index < #SUFFIX do
		n /= 1000
		index += 1
	end
	if index == 1 then
		return tostring(math.floor(n))
	end
	return (string.format("%.1f", math.floor(n * 10) / 10):gsub("%.0$", "")) .. SUFFIX[index]
end

function Format.Cash(n)
	return "$" .. Format.Number(n)
end

return Format
