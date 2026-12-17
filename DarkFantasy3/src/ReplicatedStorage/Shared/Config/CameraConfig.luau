--[[
	CameraConfig — first person by default, third person as an option (Dark Fantasy 3 brief).
	CameraController applies Default on spawn; the Toggle action flips between the two views.
]]
return {
	Default = "First", -- "First" | "Third"
	FieldOfView = 78,
	Third = { MinZoom = 6, MaxZoom = 18 }, -- studs
	Toggle = {
		Keyboard = Enum.KeyCode.V,
		Gamepad = Enum.KeyCode.ButtonR3,
	},
	Attribute = "CameraView", -- local player attribute mirroring the current view ("First"/"Third")
}
