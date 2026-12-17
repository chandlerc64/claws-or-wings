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
	-- The saved choice (Settings window row, SettingsConfig): applied on join and on every change; the Toggle key saves it too.
	SettingKey = "CameraView",
	-- LockFirstPerson pins the mouse to the screen centre, so an open window's buttons could never be clicked.
	-- While any ClientState menu is open (Gear, Class, Smith, Inn, Apothecary, Results...), CameraController shows a
	-- zero-size Modal button, which frees the mouse; it locks again when the menu closes.
	FreeMouseInMenus = true,
	-- Holding this key frees the mouse as well, for on-screen buttons that are not windows (the tutorial's SKIP pill, the
	-- TopbarPlus icons). A click while it is held is not a swing (CombatController asks CameraController.MouseFree).
	-- nil = off. FreeMouseInMenus must be on: both use the same Modal button.
	FreeMouseKey = Enum.KeyCode.LeftAlt,
}
