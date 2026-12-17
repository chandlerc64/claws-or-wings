--[[
	PortalConfig - walk-up teleports between places in the same server (PortalService, server).
	A portal is a BasePart tagged `Tag` with attributes:
	  PortalId   string, this portal's own name (other portals send players here)
	  Target     string, the PortalId to send players to
	  Prompt     optional action text (default ActionText)
	  Place      optional object text (default ObjectText)
	The player arrives standing on the target part's top face, facing its LookVector, ArriveOffset studs in front.
	First use: the valley crypt gate (PortalId "CryptGate") <-> the Sunken Crypt stair foot ("CryptArrival").
]]
return {
	Tag = "Portal",
	PromptDistance = 8, -- studs
	PromptHoldTime = 0.4, -- seconds; a short hold so nobody teleports by brushing past
	ActionText = "Enter",
	ObjectText = "Passage",
	ArriveOffset = 3, -- studs in front of the target part
	Cooldown = 2, -- seconds per player between teleports
}
