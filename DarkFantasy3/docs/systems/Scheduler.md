# Scheduler

The client's one frame loop. Every per-frame client job binds here instead of connecting its own `RenderStepped` /
`Heartbeat`, and runs inside `debug.profilebegin(<Name>)`, so the MicroProfiler shows `Scheduler.Render` /
`Scheduler.Heartbeat` with one labelled block per system. Harvested from Steal A Halloween Egg (2026-10-17 perf pass);
+1 Log Rolling runs the same module.

## Files

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Modules/Scheduler.luau` | `Bind`, `Every`, `Due`, `OnScreen`, `Eye`, `job:Stop()` |
| `ReplicatedStorage/Shared/Config/SchedulerConfig.luau` | `Tiers`, `Lod`, `Stats` |

## API (client)

- `Scheduler.Bind(name, tier, fn)`: `fn(dt)` every frame of that tier. A reduced-rate tier passes the real seconds
  since its last run, so time-based motion lands where it would at full rate.
- `Scheduler.Every(name, seconds, fn)`: `fn(dt)` every `seconds` on Heartbeat. It replaces `while true do ...
  task.wait(n) end` polls. The first run is `seconds` after binding.
- `job:Stop()`: unbinds (transient jobs: fly-ins, fades).
- `Scheduler.Due(item, dt, position, radius, lod?)`: per-item LOD. `nil` = skip this frame, else the seconds owed since
  the item last moved (banked while off screen).
- `Scheduler.OnScreen(position, radius)` / `Scheduler.Eye()`: this frame's camera frustum test and position.
- A job that errors is reported once and keeps its slot.

## Config knobs

- `Tiers`: `Frame` and `Motion` (Render, every frame), `Gui` (Render, 30 Hz), `Step` (Heartbeat), `Audio` (20 Hz),
  `Logic` (10 Hz). Add a tier for a new rate rather than throttling inside a job.
- `Lod = { Near, FarHz, Margin }`: default `Near = math.huge` (Preston: no distance slowing; only off-screen skipping).
- `Stats.Every`: seconds between PerfStats reports.

## Studio

Nothing. Measuring: set the LocalPlayer attribute `PerfStats = true` and every `Stats.Every` seconds each job's ms per
second lands as an attribute on `LocalPlayer.SchedulerStats`. `PerfStats = "Drive"` also runs the Render jobs from
Heartbeat (a hidden Studio window renders no frames, so RenderStepped never fires there).

## Traps

- Never connect `RenderStepped` / `Heartbeat` in a controller; bind a job. Thirty separate connections cost more than
  their work and show up as anonymous blocks in the profiler.
- Slowing motion at range looked choppy (SAHE). Prefer off-screen skipping (`Due`) to lowering `Near`.
- Every kit client loop binds here (Shop rainbow + note refresh, UiPack Art, WorldSigns, WorldLabels, RarityShimmer,
  Ambient floats / schools, Tutorial, Rewards refresh, Music checks). UiKit and UiPack (core) depend on Scheduler, so
  it is always installed. The deliberate exceptions: `BindToRenderStep` jobs that must run at a set render priority
  after the camera or layout (CameraZoom, Intro, Milestone, Tutorial's Spotlight), and Loading's ReplicatedFirst
  screen, which runs before `ReplicatedStorage.Shared` has replicated.
- Scheduler is client-only: it connects `RenderStepped` when first required, so a server script must never require
  a module that requires it (Shared modules like UiPack.Art and ShopCards are client-only for that reason).
