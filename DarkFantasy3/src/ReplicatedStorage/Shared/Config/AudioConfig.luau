--[[
	AudioConfig - the world sound bank on the Audio API (Shared/Modules/Sfx plays it: AudioPlayer -> Wire -> an
	AudioEmitter for 3D or the master AudioFader for 2D; one AudioListener on the camera hears the emitters).
	CombatFx, Ambience and Footstep configs name sounds from here, so every id lives in this one table.
	(The kit's SoundConfig / SoundController still play the UI and notification sounds on classic Sound objects.)

	Every take is Pro Sound Effects library audio (Roblox-licensed, uploader 7462895450), measured 2026-12-17 in
	Studio with an AudioAnalyzer: Volume x Gain is set so the measured peak lands near the target in the comment.
	A sound:
	  Takes   { { id, gain?, start?, stop? } }  gain scales Volume for that take (levels the takes against each other);
	          start / stop (seconds) cut one hit out of a long take (PlaybackRegion). A different take than the last
	          one plays every time.
	  Volume  base amplitude
	  Pitch   { min, max } random PlaybackSpeed per play (repeats never sound identical)
	  Near / Far  3D only: full volume inside Near studs, silent past Far (a 3D play farther than Far is skipped)
	  Cap     { count, window }: at most count plays of this sound per window seconds (default Caps)
	  Loop    true = an ambience bed (Sfx.Loop), never a one-shot
]]
return {
	Volume = 1, -- the master AudioFader every sound goes through
	Group = "Sfx", -- AudioInteractionGroup of our listener and emitters (keeps a voice-chat listener from doubling them)
	Caps = { 3, 0.25 }, -- default: at most 3 plays of one sound per 0.25 s
	Near = 6, -- default 3D distances
	Far = 90,
	MaxLife = 8, -- seconds: a one-shot that never fires Ended is destroyed after this

	Sounds = {
		-- Player attacks ----------------------------------------------------------------------- (peak targets)
		SwordSwing = { Volume = 0.4, Pitch = { 0.92, 1.05 }, -- thick quick whoosh (0.3)
			Takes = { { 9120742716, 1 }, { 9120742729, 2.2 }, { 9120742903, 1.85 }, { 9120742710, 2.3 } } },
		DaggerSwing = { Volume = 0.35, Pitch = { 1.05, 1.2 }, -- fast airy slice (0.2)
			Takes = { { 9120704978, 2.5 }, { 9126229255, 1.15 }, { 9120709477, 1.9, 0.2 } } },
		SwordHit = { Volume = 0.45, Pitch = { 0.9, 1.05 }, -- blade through wood, metal shing (0.45)
			Takes = { { 9119746598, 1, 0, 0.6 }, { 9119746592, 1, 0, 0.6 }, { 9119746759, 1, 0, 0.6 }, { 9119746751, 1, 0, 0.7 } } },
		DaggerHit = { Volume = 0.5, Pitch = { 1, 1.15 }, -- wet knife stab (0.35)
			Takes = { { 9116197520, 1 }, { 9116197517, 2 }, { 9116197790, 1.5 } } },
		FleshThud = { Volume = 0.4, Pitch = { 0.85, 1.05 }, -- low body thud layered under every hit on flesh (0.3)
			Takes = { { 9114482141, 1 }, { 9114482300, 1.3 }, { 9114482147, 1, 0.3 } } },
		BoltCast = { Volume = 0.4, Pitch = { 1, 1.15 }, -- magic zoom-up whoosh as the bolt leaves (0.23)
			Takes = { { 9125648149, 1 }, { 9125647922, 0.9, 0.15 } } },
		BoltHit = { Volume = 0.45, Pitch = { 0.9, 1.05 }, -- short explosive sizzle (0.25)
			Takes = { { 9119165650, 0.8, 0.2 }, { 9119166435, 1.1, 0.1 } } },
		MagicZap = { Volume = 0.35, Pitch = { 0.8, 0.95 }, -- buzzy zap layered on bolt impacts (0.25)
			Takes = { { 9119594871, 0.85 }, { 9119594718, 1.1 } } },
		Nova = { Volume = 0.6, Pitch = { 0.85, 0.95 }, Cap = { 2, 0.5 }, -- big beefy magic burst (0.55)
			Takes = { { 9116384485, 1 } } },
		NovaBoom = { Volume = 0.9, Pitch = { 0.9, 1 }, Cap = { 2, 0.5 }, -- deep resonant boom under the nova (0.4)
			Takes = { { 9125934358, 1, 1.25, 4.2 } } },
		Block = { Volume = 0.4, Pitch = { 0.95, 1.1 }, -- shield clang (0.4)
			Takes = { { 9119072660, 1, 0, 0.6 }, { 9119072674, 1, 0, 0.6 } } },
		GuardBreak = { Volume = 0.8, Pitch = { 0.8, 0.9 }, Cap = { 1, 0.5 }, -- railroad hammer on steel (0.4)
			Takes = { { 9125669515, 1 }, { 9125669412, 1.05 } } },
		Dodge = { Volume = 0.35, Pitch = { 1.1, 1.25 }, -- quick whoosh back (0.35)
			Takes = { { 9126228631, 1, 0.45, 1.1 } } },
		PlayerHurt = { Volume = 0.45, Pitch = { 0.85, 1 }, -- beefy punch on you (0.45)
			Takes = { { 9117969687, 1 }, { 9117969717, 1 } } },
		DummyHit = { Volume = 0.5, Pitch = { 0.9, 1.1 }, -- solid thunk on the wooden training dummy (0.35)
			Takes = { { 9126266203, 1 }, { 9126266094, 1 } } },

		-- Enemies ------------------------------------------------------------------------------------------
		GhoulGrowl = { Volume = 0.6, Pitch = { 0.75, 0.9 }, Cap = { 2, 0.5 }, -- windup growl (0.35)
			Takes = { { 9114624343, 1, 0.25, 2.8 }, { 9125889693, 1.3, 0.25, 3.2 } } },
		BruteGrowl = { Volume = 0.8, Pitch = { 0.55, 0.65 }, Cap = { 1, 0.5 }, Near = 10, Far = 140, -- the Sexton, an octave down
			Takes = { { 9114624343, 1, 0.25, 2.8 }, { 9125889693, 1.3, 0.25, 3.2 } } },
		EnemySwipe = { Volume = 0.5, Pitch = { 0.75, 0.9 }, -- heavy arm swing when the strike lands (0.34)
			Takes = { { 9120728815, 1 }, { 9120729007, 2.2 } } },
		ArrowLoose = { Volume = 0.6, Pitch = { 0.95, 1.1 }, -- arrow out, whooshing (0.24)
			Takes = { { 9113166206, 1, 0.85 }, { 9113166361, 1, 0.85 }, { 9113166362, 1.5, 0.85 } } },
		ArrowImpact = { Volume = 0.4, Pitch = { 0.9, 1.1 }, -- wooden strike, thud (0.34)
			Takes = { { 9113161857, 1, 0.55 } } },
		WraithShriek = { Volume = 2, Pitch = { 1.1, 1.3 }, Cap = { 2, 0.5 }, -- processed ghastly wail on its windup (0.28)
			Takes = { { 9114568392, 1, 2.4, 4.2 } } },
		WraithLunge = { Volume = 0.45, Pitch = { 1, 1.2 }, -- reversed suction whoosh (0.35)
			Takes = { { 9120735973, 1, 0.9, 2.2 } } },
		BoneHit = { Volume = 0.6, Pitch = { 0.95, 1.15 }, -- dry bone crack (0.33)
			Takes = { { 9113542363, 1 }, { 9113546532, 0.8, 0, 0.7 } } },
		GhostHit = { Volume = 0.5, Pitch = { 0.65, 0.75 }, -- low sizzle: blades pass through smoke (0.22)
			Takes = { { 9119166435, 1, 0.1 } } },
		BodyFall = { Volume = 0.9, Pitch = { 0.85, 1 }, Cap = { 2, 0.4 }, -- ghoul collapse (0.4)
			Takes = { { 9113480915, 1 }, { 9113470802, 0.8, 0.5 } } },
		BoneClatter = { Volume = 0.55, Pitch = { 0.9, 1.05 }, Cap = { 2, 0.4 }, -- archer falls apart (0.4)
			Takes = { { 9126254743, 1, 0.2 }, { 9126258354, 1.2 } } },
		WraithFade = { Volume = 3, Pitch = { 1.1, 1.25 }, Cap = { 2, 0.4 }, -- swirling ghost wind (0.35)
			Takes = { { 9114574159, 1, 0, 4 } } },
		BruteDeath = { Volume = 0.7, Pitch = { 0.65, 0.7 }, Cap = { 1, 1 }, Near = 12, Far = 160, -- low roar exhale (0.4)
			Takes = { { 9116300504, 1, 0.4 } } },

		-- Footsteps (FootstepConfig picks one by floor material) --------------------------------------- (0.12)
		StepStone = { Volume = 0.18, Pitch = { 0.9, 1.1 }, Near = 3, Far = 45, Cap = { 6, 0.25 },
			Takes = { { 9118250959, 1, 0, 0.3 }, { 9118249853, 1.15, 0, 0.3 }, { 9118249166, 1.2, 0, 0.3 } } },
		StepWood = { Volume = 0.18, Pitch = { 0.9, 1.1 }, Near = 3, Far = 45, Cap = { 6, 0.25 },
			Takes = { { 9125818083, 1.1, 0, 0.25 }, { 9125818080, 1, 0, 0.25 }, { 9125816969, 1.1, 0, 0.25 } } },
		StepDirt = { Volume = 1.5, Pitch = { 0.9, 1.1 }, Near = 3, Far = 45, Cap = { 6, 0.25 },
			Takes = { { 9118688017, 1, 0.15, 0.45 }, { 9118686201, 1.4 }, { 9118687051, 1.6 } } },
		StepSoft = { Volume = 0.4, Pitch = { 0.9, 1.1 }, Near = 3, Far = 45, Cap = { 6, 0.25 },
			Takes = { { 9114523345, 1.1 }, { 9114523358, 1 } } },
		StepWater = { Volume = 1.2, Pitch = { 0.9, 1.1 }, Near = 3, Far = 45, Cap = { 6, 0.25 },
			Takes = { { 9117948597, 1, 0.1, 0.8 }, { 9117947974, 2.5 } } },

		-- Ambience beds (AmbienceConfig layers; RMS targets ~0.02-0.035 under the music) -------------------
		VillageCrickets = { Loop = true, Volume = 2.2, Takes = { { 9112764891 } } }, -- night crickets, no traffic
		VillageWind = { Loop = true, Volume = 1, Takes = { { 9114574159 } } }, -- swirling ghost wind, low
		TavernWalla = { Loop = true, Volume = 0.35, Takes = { { 9112746060 } } }, -- bar crowd, glasses
		TavernFire = { Loop = true, Volume = 4, Takes = { { 9112780462 } } }, -- crackling hearth
		CryptRumble = { Loop = true, Volume = 0.25, Takes = { { 9112824733 } } }, -- very deep rumble, slow swells
		CryptChoir = { Loop = true, Volume = 2, Takes = { { 9125440168 } } }, -- whispering choral wind

		-- Ambience one-shots (played 3D at a random spot around you) ---------------------------------------
		Owl = { Volume = 0.5, Pitch = { 0.95, 1.05 }, Near = 20, Far = 160, Takes = { { 9117181540, 1, 0.2 }, { 9117181543, 2, 1 } } },
		Raven = { Volume = 0.4, Pitch = { 0.9, 1.1 }, Near = 20, Far = 160, Takes = { { 9118066001 }, { 9118066003 }, { 9118067220 } } },
		Wolves = { Volume = 1.5, Pitch = { 0.95, 1.05 }, Near = 60, Far = 260, Takes = { { 9120052385 } } },
		WindGust = { Volume = 0.25, Pitch = { 0.85, 1 }, Near = 20, Far = 160, Takes = { { 9120697823, 1, 0.4 }, { 9120698415, 1, 0.7 } } },
		Drip = { Volume = 0.8, Pitch = { 0.85, 1.15 }, Near = 10, Far = 90, Takes = { { 9126181980, 2 }, { 9126190343, 0.3, 1, 3 } } },
		Chains = { Volume = 0.25, Pitch = { 0.65, 0.75 }, Near = 10, Far = 90, Takes = { { 9113763590, 1, 0.35 } } },
	},
}
