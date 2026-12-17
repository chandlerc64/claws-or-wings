--[[
	PortalConfig - teleports between places in the same server (PortalService, server; PortalController, client).
	A portal is a BasePart tagged `Tag` with attributes:
	  PortalId   string, this portal's own name (other portals send players here)
	  Target     string, the PortalId to send players to (none = arrival-only pad)
	  Walk       bool, true = a walk-in volume: anyone whose root enters the part's box goes (no prompt).
	             Otherwise the part gets a ProximityPrompt (hold PromptHoldTime).
	  Prompt     optional action text (default ActionText)
	  Place      optional object text (default ObjectText)
	The player arrives standing on the target part's top face, facing its LookVector, ArriveOffset studs in front.
	Live: the village DungeonGate stair foot (PortalId "CryptGate", Walk) -> the Sunken Crypt stair foot
	("CryptArrival"); the crypt's "CryptExit" prompt -> the gate forecourt pad ("GateArrival", faces the square).
	Item 5 (dungeon runs) takes over a portal with PortalService.SetRoute(portalId, fn) instead of editing parts.
]]
return {
	Tag = "Portal",
	PromptDistance = 8, -- studs
	PromptHoldTime = 0.4, -- seconds; a short hold so nobody teleports by brushing past
	ActionText = "Enter",
	ObjectText = "Passage",
	ArriveOffset = 3, -- studs in front of the target part
	Cooldown = 2, -- seconds per player between teleports
	WalkCheck = 0.15, -- seconds between walk-in volume checks (server)
	FadeOut = 0.45, -- seconds to black before the move (client fade, server waits this long)
	FadeHold = 0.15, -- seconds held black after the move, so streaming / the camera settle unseen
	FadeIn = 0.7, -- seconds back from black
	FadeColor = Color3.fromRGB(4, 2, 8), -- near-black with a violet cast (DF3 night)
	Bridges = { "PortalEvent" },
}
