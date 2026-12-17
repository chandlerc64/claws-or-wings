--[[
	SettingsConfig — the Settings window (SettingsMenu) and the saved settings (SettingsService). Kit Settings system,
	Dark Fantasy 3 rows. The Settings TopbarPlus icon (TopbarConfig) opens it.
	Rows, in order:
	  Kind "Choice"       a saved string data.Settings[Key], one of Options (Default for new saves); the button steps to
	                      the next option and shows Labels[option]
	  Kind "Steps"        a saved number data.Settings[Key], one of Steps (Default for new saves); the button steps to
	                      the next value and wraps, showing a percent (0 = Labels.Off)
	  Kind "Toggle"       a saved boolean data.Settings[Key]; Inverted = the saved key means "off"
	  Kind "SkipTutorial" a SKIP button, shown only while the tutorial runs (the "Tutorial" player attribute)
	The server accepts only these keys, and only a value the row allows (SettingsService). Who reads each key:
	  CameraView   CameraController (CameraConfig.SettingKey): first / third person on join and on change; V saves it too
	  MusicVolume  MusicController (MusicConfig.SettingKey): the Music SoundGroup volume x this
	  SoundVolume  SoundController (SoundConfig.SettingKey): the Sfx master AudioFader (world sounds, ambience,
	               footsteps) and the UI sounds x this
]]
local IconPick = require(script.Parent.Parent.Modules.IconPick)
local CameraConfig = require(script.Parent.CameraConfig)
local MusicConfig = require(script.Parent.MusicConfig)
local SoundConfig = require(script.Parent.SoundConfig)

local VOLUME = { 0, 0.25, 0.5, 0.75, 1 } -- volume steps: one tap goes to the next, 100% wraps to OFF

return {
	Menu = "Settings", -- the ClientState menu name; its window look is UiPackConfig.Menus.Settings (grey header)
	Rows = {
		{
			Key = CameraConfig.SettingKey, Kind = "Choice", Options = { "First", "Third" }, Default = CameraConfig.Default,
			Labels = { First = "FIRST", Third = "THIRD" }, Title = "Camera", Desc = "First or third person (V)",
			Icon = IconPick.Image("SettingsCamera"),
		},
		{
			Key = MusicConfig.SettingKey, Kind = "Steps", Steps = VOLUME, Default = 1, Title = "Music", Desc = "Village and dungeon music",
			Icon = IconPick.Image("SettingsMusic"),
		},
		{
			Key = SoundConfig.SettingKey, Kind = "Steps", Steps = VOLUME, Default = 1, Title = "Sounds",
			Desc = "Effects and ambience", Icon = IconPick.Image("SettingsSound"),
		},
		{
			Key = "SkipTutorial", Kind = "SkipTutorial", Title = "Tutorial", Desc = "Skip the tutorial",
			Icon = "rbxassetid://100127205971263",
		},
	},
	Labels = { Off = "OFF", Percent = "%d%%", Skip = "SKIP" },
	-- UiPackConfig palettes: a Choice shows On, a Steps row On above 0 and Off at 0. DF3: iron with an ember rim for a
	-- live value, plain blackened iron for OFF, oxblood for SKIP (the kit's lime / pink read as a simulator).
	Buttons = { On = "Ember", Off = "Iron", Skip = "Blood" },
	-- Settings also mirrored to Player attributes (SettingsService, on load and on every change) for systems that read an
	-- attribute instead of ClientState. None in Dark Fantasy 3 yet.
	Attributes = {},
}
