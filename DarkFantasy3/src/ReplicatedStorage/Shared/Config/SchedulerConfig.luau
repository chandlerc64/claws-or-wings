--[[
	SchedulerConfig — the client's one frame loop (Shared/Modules/Scheduler; harvested from Steal A Halloween Egg's
	2026-10-17 perf pass: "fully professional in the MicroProfiler"). Every client per-frame job runs from ONE
	RenderStepped and ONE Heartbeat connection, each job inside its own debug.profilebegin(<Name>) block, so the
	MicroProfiler shows "Scheduler.Render" / "Scheduler.Heartbeat" with a named child per system.
	  Tiers     Phase = "Render" (RenderStepped: anything the camera draws this frame) or "Heartbeat" (logic, input sends,
	            audio); Hz = how often the job runs (nil = every frame). A reduced-rate job gets the real time since its
	            last run as dt, so time-based motion lands exactly where it would have at full rate.
	  Lod       Scheduler.Due(item, dt, position, radius) for one moving thing: nil = skip it this frame (off screen, or far
	            and not due yet), else the seconds owed since it last moved. Within Near studs of the camera it moves every
	            frame; farther it moves at FarHz (staggered per item, so a field of props never moves all on one frame);
	            off screen it waits (the owed time is banked and paid on its first visible frame). Margin = extra radius
	            share so a prop is already moving as it slides in at the screen edge. Pass your own lod table as Due's 5th
	            argument for a different crowd (e.g. other players' pets).
	  Near = math.huge by default (2026-10-14, Preston in SAHE: "the animations still are choppy at range ... drop it
	  COMPLETLEY"): anything on screen moves every frame at any distance; Due only skips things OFF screen. +1 Log Rolling
	  ran Near 90 / FarHz 30 (pets 70 / 20) on a huge map; lower it only for a measured cost.
]]
return {
	Tiers = {
		Frame = { Phase = "Render" }, -- cameras, cutscenes, own pets, anything the eye tracks
		Motion = { Phase = "Render" }, -- decor motion: runs every frame, each item through Scheduler.Due (Lod below)
		Gui = { Phase = "Render", Hz = 30 }, -- GUI text / numbers that change slower than the eye can see (countdowns, labels, auto scroll)
		Step = { Phase = "Heartbeat" }, -- every simulation step (input sends)
		Audio = { Phase = "Heartbeat", Hz = 20 }, -- volume eases
		Logic = { Phase = "Heartbeat", Hz = 10 }, -- state checks (guides, billboard open / close, zone checks)
	},
	Lod = { Near = math.huge, FarHz = 60, Margin = 1.25 }, -- every frame whenever on screen (header: no distance slowing)
	Stats = { Every = 2 }, -- seconds between PerfStats reports (Scheduler header)
}
