--[[
	NumberFormat — shared number text: 1234 -> "1.23K", money -> "$1.23K", seconds -> "4:05" / "1:02:03".
]]
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" }

local NumberFormat = {}

function NumberFormat.Abbreviate(value: number): string
	local tier = 1
	-- 999.995 rounds to "1000.00" at 2 decimals, so step up a suffix before that happens.
	while math.abs(value) >= 999.995 and tier < #SUFFIXES do
		value /= 1000
		tier += 1
	end
	if tier == 1 then
		-- Small incomes like 1.5 keep their decimal.
		local text = string.format("%.1f", value):gsub("%.0$", "")
		return text
	end
	local text = string.format("%.2f", value):gsub("%.?0+$", "")
	return text .. SUFFIXES[tier]
end

function NumberFormat.Money(value: number): string
	return "$" .. NumberFormat.Abbreviate(value)
end

function NumberFormat.Rate(value: number): string
	return "$" .. NumberFormat.Abbreviate(value) .. "/s"
end

-- Whole-number with thousands separators for exact costs: 7500000 -> "7,500,000".
function NumberFormat.Commas(value: number): string
	local text = tostring(math.floor(value))
	return (text:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", ""))
end

-- One-decimal compact text from fullBelow up (306214 -> "306.2K", 30600000 -> "30.6M"); below it in full with
-- commas (12240 -> "12,240"; a fraction under 1000 keeps one decimal: 1.5 -> "1.5"). Steal A Halloween Egg's
-- Sell window: exact while numbers are readable, compact once they aren't.
function NumberFormat.Compact(value: number, fullBelow: number): string
	if math.abs(value) < fullBelow then
		if math.abs(value) >= 1000 or value == math.floor(value) then
			return NumberFormat.Commas(value)
		end
		return (string.format("%.1f", value):gsub("%.0$", ""))
	end
	local tier = 1
	while math.abs(value) >= 999.95 and tier < #SUFFIXES do
		value /= 1000
		tier += 1
	end
	return (string.format("%.1f", value):gsub("%.0$", "")) .. SUFFIXES[tier]
end

-- A countdown / elapsed clock: 245 -> "4:05", 3723 -> "1:02:03" (negative = 0).
function NumberFormat.Clock(seconds: number): string
	seconds = math.max(0, math.floor(seconds))
	local h, m, s = seconds // 3600, seconds // 60 % 60, seconds % 60
	if h > 0 then
		return ("%d:%02d:%02d"):format(h, m, s)
	end
	return ("%d:%02d"):format(m, s)
end

return NumberFormat
