--[[
	DoorConfig - swing doors you can open and close (DoorService, server).
	A door is a Model tagged `Tag`. Its leaf meshes are imported CLOSED (art/town builds export each door as its own
	FBX, see art/town/tavern/GildedRaven.json "doors"). Attributes on the Model:
	  OpenYaw     degrees it swings when opened (+ = counter-clockwise seen from above); from the json open_yaw_deg
	  StartOpen   true = starts open (the tavern front door)
	  HingeOffset Vector3, hinge position relative to the PrimaryPart in its closed pose (json hinge_from_center
	              of the DoorPlanks mesh). The PrimaryPart is the DoorPlanks MeshPart.
	The leaf collides when closed and when open (it lies flat against the wall); only the swing is tweened.
]]
return {
	Tag = "SwingDoor",
	SwingTime = 0.45, -- seconds per open / close
	PromptDistance = 7, -- studs
	PromptHoldTime = 0,
	OpenText = "Open",
	CloseText = "Close",
	ObjectText = "Door",
	AutoCloseAfter = 0, -- seconds; 0 = doors stay how players leave them
}
