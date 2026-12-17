"""build_tavern.py - The Gilded Raven, Hollowmere's tavern (Dark Fantasy 3 social hub), built from the town kit.

GOTHIC PASS (ART_DIRECTION v2 + Atlas's de-Halloween notes): footprint 64 x 52 studs outside, ashlar walls 3.5 thick
-> hall 57 x 45 inside.  Front door (an oversized 8 x 13 lancet with an iron-strapped leaf) on the NORTH wall (+Y),
facing the market square.  Ground storey: cold limestone ashlar 16 high with a battered plinth, a string course at 7,
a corbelled cornice, lancet windows with stone tracery in deep reveals (dim, candle-lit), stepped buttresses between
the bays.  Timber-frame upper storey (12) jettied over the cornice, steep slate roof (ridge along X) with slate
dormers.  Open hall to the roof trusses, south third has an upper floor at z=16 (4 inn rooms 14.25 x 9.6 behind a
railed walkway, each with a working swing door) with the bar under it; hearth on the west wall, stairs along the east
wall with a clear foot, bard stage on the north wall, 4 long tables + 2 card tables with walkable aisles,
3 candle chandeliers.  A round ashlar tower with a steep slate spire and pinnacles stands on
the NE (front) corner.

Coordinates: Blender X east, Y north, Z up, origin = SW outside corner at floor level (z=0 = hall floor top).
Roblox: (x, y, z) -> (x, z, -y); see tavern/GildedRaven.json for colliders, lights and the placement note.
usage: blender -b --factory-startup --python-exit-code 1 -P build_tavern.py [-- norender]
"""
import sys, os, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import bpy
from mathutils import Vector, Matrix
import hm, kit
sys.path.insert(0, os.path.join(HERE, "..", "gothic", "lib"))
import gothic as GS
GS.register(hm, os.path.join(HERE, "..", "gothic", "textures"))
import nightrender as NR
hm.EMIT["FlameCard"] = float(os.environ.get("TAV_FLAME", "1.25"))      # night street: tongues of flame, not a blown-out blob
from kit import M
try:
    import props
except Exception as e:          # props.py is built in parallel; the shell still builds without it
    props = None
    print("PROPS MISSING:", e)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(HERE, "tavern"); REN = os.path.join(HERE, "renders", "tavern")
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)

LX, LY = 64.0, 52.0       # outside footprint
T = 3.5                   # stone wall thickness (gothic: 3-5)
G = 16.0                  # ground storey height (upper floor top)
U = 12.0                  # upper storey height
EAVE = G + U              # 28
PITCH = 50.0
GOTH = dict(plinth=True, strings=(7.0,), cornice=True)
TOWER_C = (LX + 3.5, LY + 3.5)     # round tower centre (NE front corner)
TOWER_R = 7.0
TOWER_H = EAVE + 16.0
GAL_Y = 19.0              # upper floor covers y 2..19 (inside)
ROOM_Y = 13.5             # partition between inn rooms and walkway (rooms 9.6 deep inside, walkway 5.5)
ROOMS = 4                 # 4 rooms 14.25 wide: dividers at x 17.75 / 32 / 46.25 miss every upper window
STAIR_X = LX - T - 3.2    # stair centre line (east wall); it rises south from y=44 to the gallery edge at y=19
STAIR_Y0, STAIR_RUN = 44.0, 25.0
DOORS = []                # swing doors: separate assets (tavern/GildedRaven_<name>.fbx) + hinge data in the json


def stair_z(y):
    """tread height of the east stair at hall y."""
    return max(0.0, min(G, G * (STAIR_Y0 - y) / STAIR_RUN))


def swing_door(name, frame, x0, w, h, arch, y, seed, hinge, open_deg, start_open):
    """a door leaf built CLOSED as its own asset so Roblox can swing it (DoorService).  frame = the wall transform
    the leaf is built in; open_deg = how far it opens into the room.  Records the hinge in Blender world space."""
    D = hm.Asset("GildedRaven_" + name, seed=seed)
    D.push(frame)
    kit.door_leaf(D, x0, w, 0.0, h, arch=arch, y=y, seed=seed, open_deg=0.0, hinge=hinge)
    hinge_w = D.T(((x0 if hinge == "left" else x0 + w), y, 0.0))
    D.pop()
    sgn = 1 if hinge == "left" else -1
    DOORS.append(dict(name=name, asset=D, hinge=hinge_w, h=h, open_yaw=sgn * open_deg, start_open=start_open))


def wall_xf(p0, d):
    """kit walls run +X with their outer face -Y; walking the footprint CCW, this puts every outer face outside."""
    return M((p0[0], p0[1], 0), rz=math.atan2(d[1], d[0]))


def stone_storey(A):
    """ashlar ground storey: plinth, string course at 7, corbelled cornice, lancet windows (stone tracery, deep
    reveals, dim candle glow, some dark), stepped buttresses between the bays, the oversized lancet front door."""
    win = lambda x, glow=0.55: dict(x=x, w=4.4, z=3.6, h=9.6, arch=True, sill=True, glow=glow)
    door = dict(x=28.0, w=8.0, z=0.0, h=13.0, arch=True, threshold=True)
    L_SN, L_EW = LX - T, LY - T
    # (start corner, direction, length, openings, buttress x positions) - walls walk the footprint CCW
    walls = [
        ("S", (0, 0), (1, 0), L_SN, [win(6.0, 0.0), win(22.0, 0.4), win(38.0, 0.0), win(52.0, 0.45)], (14.5, 30.5, 46.5)),
        ("E", (LX, 0), (0, 1), L_EW, [win(6.0, 0.35), win(20.0, 0.0), win(32.0, 0.5)], (13.5, 28.0, 40.0)),
        ("N", (LX, LY), (-1, 0), L_SN, [win(6.0, 0.0), win(16.0, 0.6), door, win(44.0, 0.0), win(53.0, 0.45)], (13.0, 24.0, 41.0)),
        ("W", (0, LY), (0, -1), L_EW, [win(3.0, 0.4), win(30.0, 0.0), win(41.0, 0.45)], (17.0, 37.4)),
    ]
    out = {}
    for i, (nm, p0, d, L, ops, buts) in enumerate(walls):
        A.push(wall_xf(p0, d))
        kit.stone_wall(A, L, G, T, ops, inner="stone", seed=300 + i, ends=(True, False), **GOTH)
        for o in ops:
            if o is door:
                continue
            kit.window(A, o, T, seed=310 + i * 7 + int(o["x"]), depth_in=T * 0.55, glow=o["glow"])
        for k, bx in enumerate(buts):
            kit.buttress(A, bx, G, d=3.4, w=2.8, seed=330 + i * 5 + k)
        A.pop()                                  # (stone_wall records its own cut colliders)
        out[nm] = (p0, d, L, ops)
    # front door: one oversized strapped plank leaf, a working swing door that starts open OUT onto the street.
    # Chandler (playtest 2026-12-17): swinging in, the open leaf stood 8 studs into the hall at the doorway's east
    # edge and walled off the door -> stair route.  -78 = outward (matches Atlas's live fix, place save v31).
    swing_door("FrontDoor", wall_xf((LX, LY), (-1, 0)), door["x"], door["w"], door["h"], True, T * 0.55, 321,
               "left", -78.0, True)
    A.light((LX / 2, LY + 1.2, 4.5), colour=(1.0, 0.6, 0.3), power=90, roblox_range=14, brightness=0.9, kind="spill")
    return out


def upper_storey(A):
    """second storey in ashlar too (fix round: no half-timber, no shutters): 12 high on the ground storey's
    cornice, lancet windows over the ground-floor bays with deep stone sills, a corbelled cornice at the eaves."""
    win = lambda x, glow: dict(x=x, w=3.4, z=1.9, h=7.4, arch=True, sill=True, glow=glow)
    L_SN, L_EW = LX - T, LY - T
    walls = [
        ("S", (0, 0), (1, 0), L_SN, [win(6.5, 0.35), win(22.5, 0.0), win(38.5, 0.4), win(52.5, 0.0)]),
        ("E", (LX, 0), (0, 1), L_EW, [win(6.5, 0.0), win(20.5, 0.4), win(32.5, 0.0)]),
        ("N", (LX, LY), (-1, 0), L_SN, [win(6.5, 0.0), win(16.5, 0.4), win(30.3, 0.0), win(44.5, 0.45), win(53.5, 0.0)]),
        ("W", (0, LY), (0, -1), L_EW, [win(3.5, 0.0), win(30.5, 0.35), win(41.5, 0.0)]),
    ]
    for i, (nm, p0, d, L, ops) in enumerate(walls):
        A.push(M((0, 0, G)) @ wall_xf(p0, d))
        kit.stone_wall(A, L, U, T, ops, inner="plaster", seed=360 + i, ends=(True, False), base_plinth=False,
                       strings=(), cornice=True)
        for o in ops:
            kit.window(A, o, T, seed=370 + i * 7 + int(o["x"]), depth_in=T * 0.55, glow=o["glow"])
        A.pop()


def roof(A):
    A.push(M((0, 0, EAVE)))
    rz = kit.gable_roof(A, LX, LY, 0.0, pitch_deg=PITCH, overhang=2.4, mat="SlateAtlas", seed=360, sag=1.1, expo=1.3,
                        sh_w=1.9, gable_ext=1.6)
    A.pop()
    # gable ends in coursed stone with coping up the rakes, a lancet window each
    for (xf, wo) in ((M((0, LY, EAVE), rz=-math.pi / 2), dict(x=LY / 2 - 2.5, w=5.0, z=EAVE + 5.0, h=7.0, arch=True)),
                     (M((LX, 0, EAVE), rz=math.pi / 2), dict(x=LY / 2 - 2.5, w=5.0, z=EAVE + 5.0, h=7.0, arch=True))):
        A.push(xf @ M((0, 0, -EAVE)))
        kit.gable_stone(A, LY, EAVE, EAVE + rz, T=2.4, window_o=wo, seed=361 + int(xf[0][3]), glow=0.0)
        A.pop()
    # dormers: 3 on the north (front) slope, 2 on the south
    tanp = math.tan(math.radians(PITCH))
    for x in (14.0, 32.0, 50.0):
        yf = LY - 4.0; zb = EAVE + (LY - yf) * tanp - 0.6
        A.push(M((x, yf, zb), rz=math.pi))
        kit.dormer(A, 0.0, w=6.5, h=6.0, mat="SlateAtlas", seed=370 + int(x), glow=0.35 if x == 32.0 else 0.0)      # stone gabled (polish round); one dimly lit
        A.pop()
    for x in (20.0, 44.0):
        yf = 4.0; zb = EAVE + yf * tanp - 0.6
        A.push(M((x, yf, zb)))
        kit.dormer(A, 0.0, w=6.5, h=6.0, mat="SlateAtlas", seed=380 + int(x))
        A.pop()
    # chimney from the hearth (west wall, y ~34) up through the north slope
    yc = 34.0
    zr = EAVE + (LY - yc) * tanp
    kit.chimney(A, 4.5, yc, zr - 4.0, (EAVE + LY / 2 * tanp) - zr + 9.0, w=4.4, d=4.0, seed=390, pots=3)
    # interior roof structure: tie beams with king posts and raking struts every 8, purlins
    for x in [4.0 + 8.0 * i for i in range(8)]:
        A.box("Timber", (x, LY / 2, EAVE - 0.6), (1.3, LY - 1.0, 1.7), bev=0.1, grain=(0, 1, 0))
        A.box("Timber", (x, LY / 2, EAVE + (LY / 2 * tanp) / 2), (1.1, 1.1, LY / 2 * tanp - 1.0), bev=0.08, grain=(0, 0, 1))
        for sgn in (-1, 1):
            p = Vector((x, LY / 2, EAVE + 0.4)); q = Vector((x, LY / 2 + sgn * (LY / 2 - 3.0), EAVE + 3.0 * tanp * 0.95))
            mid = (p + q) / 2; dv = q - p
            A.box("Timber", tuple(mid), (0.9, dv.length, 0.9), rot=(math.atan2(dv.z, dv.y), 0, 0), bev=0.07, grain=(0, 1, 0))
    for frac in (0.33, 0.66):
        for sgn in (-1, 1):
            y = LY / 2 + sgn * (LY / 2) * (1 - frac)
            z = EAVE + (LY / 2) * frac * tanp - 1.9
            A.box("Timber", (LX / 2, y, z), (LX - 1.0, 1.0, 1.0), bev=0.07, grain=(1, 0, 0))
    return rz


def floors(A):
    import random
    rnd = random.Random(42)
    # hall floor: boards along X, random lengths, tiny height jitter
    y = T
    while y < LY - T - 0.1:
        bw = min(1.25, LY - T - y)
        x = T - rnd.uniform(0, 6)
        while x < LX - T:
            ln = rnd.uniform(7, 14)
            xa, xb = max(T, x), min(LX - T, x + ln)
            if xb - xa > 0.4:
                A.box("Planks", ((xa + xb) / 2, y + bw / 2, -0.15 + rnd.uniform(-0.015, 0.015)), (xb - xa - 0.04, bw - 0.05, 0.3),
                      bev=0.02, grain=(1, 0, 0), front_axis="z")
            x += ln
        y += bw
    A.box("Dirt", (LX / 2, LY / 2, -0.8), (LX + 1, LY + 1, 1.0), front_axis="z")
    A.collider((LX / 2, LY / 2, -0.5), (LX, LY, 1.0))
    # upper floor over the south third (z = G), joists + boards + a carrying beam on posts at y = GAL_Y
    for x in [T + 0.5 + 2.6 * i for i in range(int((LX - 2 * T) / 2.6) + 1)]:
        A.box("Timber", (x, (T + GAL_Y) / 2, G - 1.1), (0.7, GAL_Y - T + 1.0, 1.1), bev=0.05, grain=(0, 1, 0))
    A.box("Timber", (LX / 2, GAL_Y - 0.3, G - 1.3), (LX - 2 * T + 0.6, 1.4, 1.6), bev=0.1, grain=(1, 0, 0))
    for x in (T + 0.7, 14.0, 26.0, 38.0, 50.0, LX - T - 0.7):
        A.box("Timber", (x, GAL_Y - 0.3, (G - 2.0) / 2), (1.3, 1.3, G - 2.0), bev=0.1, grain=(0, 0, 1))
        A.collider((x, GAL_Y - 0.3, (G - 2.0) / 2), (1.3, 1.3, G - 2.0))
    y = T
    while y < GAL_Y + 0.3:
        bw = 1.25
        A.box("Planks", (LX / 2, y + bw / 2, G - 0.25), (LX - 2 * T - 0.1, bw - 0.05, 0.5), bev=0.02, grain=(1, 0, 0), front_axis="z")
        y += bw
    A.collider((LX / 2, (T + GAL_Y) / 2, G - 0.5), (LX - 2 * T, GAL_Y - T, 1.0))
    # partition between inn rooms and the walkway: timber frame + plaster, one door per room.  Each door sits
    # 1.2 from the room's west divider and swings 90 deg into the room, flat against that divider; the swing
    # zone (x0+1.2..x0+5.2, 4 deep) is kept clear of furniture.  Built in the partition frame (rz=pi: local x
    # runs west from the east wall, local +y points into the rooms).
    rooms = ROOMS; rw = (LX - 2 * T) / rooms
    PART = M((LX - T, ROOM_Y, G), rz=math.pi)
    DW, DH = 4.0, 8.0
    ops = []
    for i in range(rooms):
        x0w = T + rw * i
        ops.append(dict(x=(LX - T) - (x0w + 1.2 + DW), w=DW, z=0.0, h=DH, arch=False))
    A.push(PART)
    kit.timber_storey(A, LX - 2 * T, U - 0.5, 0.8, ops, seed=400, braces=False)
    A.pop()
    for i, o in enumerate(ops):
        swing_door(f"InnDoor{i + 1}", PART, o["x"], o["w"], o["h"], False, 0.2, 410 + i, "right", 90.0, False)
    # room dividers (plaster) between the inn rooms
    for i in range(1, rooms):
        x = T + rw * i
        A.push(M((x, T, G), rz=math.pi / 2))
        A.panel("Plaster", [(0, 0), (ROOM_Y - T, 0), (ROOM_Y - T, U - 0.5), (0, U - 0.5)], [], -0.3, 0.3)
        A.pop()
        A.collider((x, (T + ROOM_Y) / 2, G + U / 2), (0.6, ROOM_Y - T, U))
    return rw


def tower(A):
    """round ashlar tower on the NE front corner (it reads over the facade from the square) with the steep slate
    spire, its stone eaves course and pinnacles (kit.cap_spire - replaces the storybook witch hat)."""
    cx, cy = TOWER_C
    A.push(M((cx, cy, 0)))
    kit.round_tower(A, r=TOWER_R, h=TOWER_H, seed=450, windows=[dict(a=math.radians(130), z=5.0, w=2.4, h=5.6),
                                                                  dict(a=math.radians(100), z=18.5, w=2.4, h=5.6, glow=0.4),
                                                                  dict(a=math.radians(160), z=30.0, w=2.4, h=5.6)],
                    lean=(0.5, 0.3), strings=(12.0, 27.0),
                    slits=[dict(a=math.radians(110), z=7.5, h=3.2), dict(a=math.radians(145), z=14.0, h=3.0),
                           dict(a=math.radians(95), z=31.5, h=3.2), dict(a=math.radians(175), z=21.0, h=3.0)],
                    parapet=True)
    A.pop()
    A.push(M((cx + 0.5, cy + 0.3, TOWER_H - 0.7)))
    kit.cap_spire(A, r=TOWER_R - 0.9, h=(TOWER_R - 0.9) * 4.0, seed=452)
    A.pop()


def exterior_dressing(A):
    """exported with the building: hanging sign on an iron bracket, door steps."""
    sx, sy = LX / 2 + 5.8, LY
    A.box("Iron", (sx, sy + 2.0, 15.2), (0.25, 4.4, 0.25), bev=0.03, grain=(0, 1, 0))
    A.tube("Iron", [(sx, sy + 0.2, 13.4), (sx, sy + 1.2, 14.4), (sx, sy + 2.6, 15.1)], 0.08, segs=6)
    for k in (0.8, 3.4):
        A.tube("Iron", [(sx, sy + k, 15.1), (sx, sy + k, 14.3)], 0.05, segs=4)
    A.box("Wood", (sx, sy + 2.1, 12.9), (0.35, 4.6, 2.6), bev=0.06, grain=(0, 1, 0))
    for side, xo in ((1, 0.19), (-1, -0.19)):
        pts = [(sx + xo, sy + 2.1 - 2.15 * side, 11.75), (sx + xo, sy + 2.1 + 2.15 * side, 11.75),
               (sx + xo, sy + 2.1 + 2.15 * side, 14.05), (sx + xo, sy + 2.1 - 2.15 * side, 14.05)]
        P = A.P("Sign")
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        P.add_face([A.T(p) for p in pts], uvs)
    for k in range(2):
        A.box("StoneAtlas", (LX / 2, LY + 1.4 + k * 1.2, -0.25 - k * 0.35), (11.0 - k * 0.4, 1.6, 0.7), bev=0.1,
              cell=(12 + k) % 16, front_axis="z")


def interior_props(A, rw):
    if props is None:
        return []
    placed = []
    def put(fn, loc, rz=0.0, **kw):
        A.push(M(loc, rz=rz))
        fn(A, **kw)
        A.pop()
        placed.append(fn.__name__)
    put(props.hearth, (T, 34.0, 0.0), rz=math.pi / 2, w=16.0, d=5.0, h_room=EAVE)
    put(props.bar_counter, (29.0, 15.2, 0.0), rz=math.pi, L=22.0, ret=8.0)
    put(props.back_bar, (29.0, T + 0.05, 0.0), rz=math.pi, L=22.0)
    # stair along the east wall, rail on the hall (west) side; its foot (x 54-60.5, y 44-48.5) stays open
    put(props.stairs, (STAIR_X, STAIR_Y0, 0.0), rz=math.pi, width=6.0, rise=G, run=STAIR_RUN, rail_side=1)
    # bard stage: 10 x 7 against the north wall WEST of the front door (x 9-19, clear of the hearth at x <= 8.5).
    # Chandler (playtest): with the stage at x 39.5-49.5 the stair foot was only reachable through a 4-stud slot
    # between the stage and the stair rail, round the bench ends. Now x 36-54, y 37.5-48.5 (door -> stair foot) is open.
    put(props.stage, (14.0, LY - T - 3.5, 0.0), rz=0.0, w=10.0, d=7.0, h=1.5)
    # long tables (benches reach 3.45 each side): two rows per side with 3+ stud aisles between bench backs,
    # to the gallery posts (y 18.7), the card tables, the stage steps and the stair
    for (x, y) in ((17.0, 24.5), (17.0, 34.0), (45.0, 24.5), (45.0, 34.0)):
        put(props.long_table, (x, y, 0.0), L=10.0, seed=int(x * 10 + y))
    # card table (+4 stools) at mid-hall: the stage move (e32e2a8) left it sunk into the stage at (14, 45); Atlas moved it
    # in the place (v46, Roblox +17 x / +16 z = here (31, 29), where v31 had it) and walk-tested round it
    put(props.card_table, (31.0, 29.0, 0.0), seed=501)
    put(props.card_table, (24.0, 45.5, 0.0), seed=502)
    for (x, y) in ((20.0, 30.0), (36.0, 33.0), (52.0, 30.0)):
        put(props.chandelier, (x, y, EAVE - 1.5), r=3.4, drop=10.5, candles=12, seed=int(x))
    for x in (8.0, 56.0):
        put(props.wall_sconce, (x, LY - T - 0.1, 8.5), rz=0.0)
    for y in (27.0, 38.0):                       # over the stair, 7 above its treads (clear of heads)
        put(props.wall_sconce, (LX - T - 0.1, y, stair_z(y) + 7.0), rz=-math.pi / 2)
    put(props.notice_board, (39.0, LY - T - 0.05, 4.5), rz=0.0)
    # hanging lanterns under the gallery (light the bar zone)
    for x in (9.0, 21.0, 37.0, 49.0):
        A.tube("Iron", [(x, GAL_Y - 0.3, G - 2.1), (x, GAL_Y - 0.3, G - 3.6)], 0.05, segs=4)
        A.lathe("Iron", [(0.05, 0.9), (0.5, 0.45), (0.55, 0.32)], segs=8, center=(x, GAL_Y - 0.3, G - 5.0), cap_top=False)
        A.lathe("LampGlass", [(0.36, 0), (0.44, 0.5), (0.4, 0.95)], segs=8, center=(x, GAL_Y - 0.3, G - 5.95))
        A.lathe("Iron", [(0.5, 0), (0.45, 0.15), (0.15, 0.22)], segs=8, center=(x, GAL_Y - 0.3, G - 6.2))
        A.light((x, GAL_Y - 0.3, G - 5.5), power=230, roblox_range=22, brightness=1.5)
    # walkway railing along the gallery edge, running up to the stair's open stringer (no gap to fall through)
    rail_x1 = STAIR_X - 3.0 - 0.3
    put(props.railing, (T + 0.4, GAL_Y + 0.2, G), L=rail_x1 - (T + 0.4))
    # inn rooms (x0..x0+rw, y T..ROOM_Y): bed along the back wall with its head on the east divider, side table
    # by the head, chest against the back wall in the west half; the door swing zone (x0+1.2..5.2, y > ROOM_Y-4.4)
    # and a walk line from the door to the bed stay empty
    for i in range(ROOMS):
        x0 = T + rw * i
        put(props.bed, (x0 + rw - 0.3 - 3.7, T + 2.4, G), rz=-math.pi / 2, seed=600 + i)
        put(props.side_table, (x0 + rw - 1.6, T + 6.2, G), seed=620 + i)
        put(props.chest, (x0 + 3.0, T + 1.25, G), rz=math.pi, seed=610 + i)
        put(props.wall_sconce, (x0 + 3.0, T + 0.1, G + 6.8), rz=math.pi, seed=630 + i)     # over the chest
    return placed


def main():
    hm.reset()
    t0 = time.time()
    A = hm.Asset("GildedRaven", seed=7)
    stone_storey(A)
    upper_storey(A)
    rz = roof(A)
    rw = floors(A)
    tower(A)
    exterior_dressing(A)
    placed = interior_props(A, rw)
    coll = bpy.data.collections.new("GildedRaven"); bpy.context.scene.collection.children.link(coll)
    root, objs = A.finish(coll)
    mats, tot = A.report()
    parts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
    doors = []
    for d in DOORS:
        droot, dobjs = d["asset"].finish(coll)
        hm.export_fbx(droot, os.path.join(OUT, droot.name + ".fbx"))
        meshes = {}
        for o in dobjs:
            vs = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = Vector([min(v[k] for v in vs) for k in range(3)]); hi = Vector([max(v[k] for v in vs) for k in range(3)])
            c = (lo + hi) / 2; hv = d["hinge"] - c
            meshes[o.name] = dict(center=[round(c.x, 3), round(c.z, 3), round(-c.y, 3)],          # Roblox space
                                  hinge_from_center=[round(hv.x, 3), round(hv.z, 3), round(-hv.y, 3)])
        hw = d["hinge"]
        doors.append(dict(name=d["name"], fbx=droot.name + ".fbx", hinge=[round(hw.x, 3), round(hw.z, 3), round(-hw.y, 3)],
                          height=d["h"], open_yaw_deg=d["open_yaw"], start_open=d["start_open"], meshes=meshes,
                          tris=d["asset"].report()[1]))
        if d["start_open"] or os.environ.get("TAV_DOORS_OPEN"):   # posed the way the game starts (or all open to check swings)
            pv = Matrix.Translation(hw) @ Matrix.Rotation(math.radians(d["open_yaw"]), 4, "Z") @ Matrix.Translation(-hw)
            droot.matrix_world = pv @ droot.matrix_world
    bad = {k: v for k, v in parts.items() if v > hm.TRI_LIMIT}
    if bad:
        raise SystemExit(f"VALIDATION FAILED: MeshParts over {hm.TRI_LIMIT}: {bad}")
    meta = dict(building="The Gilded Raven", tris_total=tot, tris_by_material=mats, meshparts=parts,
                footprint_studs=[LX, LY], hall_inside_studs=[LX - 2 * T, LY - 2 * T], ground_storey=G, eave=EAVE,
                ridge=round(EAVE + rz, 2), props=placed, colliders=hm.roblox_colliders(root), lights=hm.roblox_lights(root),
                doors=doors,
                doors_note="Each door is its own FBX, modelled CLOSED in tavern space (same origin as GildedRaven.fbx). "
                           "Import each as a Model tagged 'SwingDoor' with attributes OpenYaw (deg, + = counter-clockwise "
                           "seen from above), StartOpen, and on its DoorPlanks MeshPart HingeOffset = hinge_from_center "
                           "(Vector3, closed pose). DoorService swings it about the hinge.",
                placement="Origin = SW outside corner at hall-floor level. Front door faces +Y Blender = -Z Roblox (north). "
                          "Put it on the south edge of the market square with its door facing the square.")
    json.dump(meta, open(os.path.join(OUT, "GildedRaven.json"), "w"), indent=1)
    hm.export_fbx(root, os.path.join(OUT, "GildedRaven.fbx"))
    hm.save_blend(os.path.join(OUT, "GildedRaven.blend"))
    print(f"TAVERN {tot} tris, {len(objs)} MeshParts (max {max(parts.values())}), {len(meta['colliders'])} colliders, "
          f"{len(meta['lights'])} lights, props {len(placed)}, built in {round(time.time() - t0, 1)} s")
    if "norender" not in ARGS:
        renders(root)


def street_dressing():
    """render-only dressing of the square in front of the tavern, from the gothic set (art/gothic) + town props.
    Density layers (ART_DIRECTION v2 s2): structure = tavern + tower + spire (3 heights); break-up = buttresses,
    ruined wall end, broken pillar, gate piers; dressing = 3 clusters (door: stores, candles, lanterns, banner;
    east yard: gate, fence, pillar, rubble, brazier; square: cart, ruin); clutter = loose stones, sacks, straw,
    chips hugging the wall feet, the kerb and the ruin; decay = grime, moss, wet base, puddles on every surface."""
    import random
    D = hm.Asset("StreetDressing", seed=77)
    rnd = random.Random(78)
    def put(fn, loc, rz=0.0, **kw):
        D.push(M(loc, rz=rz)); fn(D, **kw); D.pop()
    # cluster 1: the door
    put(GS.clutter_stores, (16.5, LY + 5.4, 0.0), rz=math.pi + 0.06, seed=901)
    put(GS.candle_group, (25.8, LY + 1.55, 0.0), rz=math.pi, seed=902, n=4)
    put(GS.lantern_bracket, (26.3, LY, 0.0), rz=math.pi, seed=903, mount=8.0)
    put(GS.lantern_bracket, (37.7, LY, 0.0), rz=math.pi, seed=904, mount=8.0)
    put(GS.banner_tattered, (23.0, LY + 2.1, 0.0), rz=math.pi, seed=905, mount=12.6)                    # hung off a buttress face
    put(props.barrel, (45.6, LY + 2.0, 0.0), seed=906)
    put(props.barrel, (47.7, LY + 2.6, 0.0), r=1.15, h=2.9, seed=907)
    # cluster 2: the east yard under the tower
    put(GS.brazier, (40.0, LY + 5.9, 0.0), seed=910)                                                     # against a buttress
    D.push(M((40.0, LY, 0.0), rz=math.pi))
    kit.decal(D, "SootStain", -1.45, 1.45, 10.5, 3.6, y=-3.46)          # soot it has laid on the buttress face above it
    D.pop()
    put(GS.gate_iron, (61.0, LY + 13.5, 0.0), rz=math.pi, seed=911)
    put(GS.fence_iron, (80.2, LY + 13.5, 0.0), rz=math.pi, seed=912)
    put(GS.pillar_broken, (54.0, LY + 18.5, 0.0), rz=0.7, seed=913)
    put(GS.rubble_pile, (0, 0, 0), seed=914, r=3.6, cx=50.5, cy=LY + 17.0, n=40)
    # cluster 3: the square - a cart, a ruined wall end framing the left of the view
    put(props.cart, (23.0, LY + 15.0, 0.0), rz=2.5, seed=920)
    put(GS.ruin_wall_end, (48.0, LY + 26.6, 0.0), rz=math.pi + 0.34, seed=921, L=9.0, T=3.0, H=7.0)     # face-on to the camera, standing end at the frame edge, stepping down toward the door
    put(GS.rubble_pile, (0, 0, 0), seed=922, r=2.4, cx=40.5, cy=LY + 26.0, n=18)
    # clutter: loose stones + chips along the wall foot, the kerb of the steps and round the ruin; sacks; straw
    def stone(x, y, s):
        GS.rough_block(D, rnd, (x, y, s * 0.3), (s, s * rnd.uniform(0.6, 0.9), s * rnd.uniform(0.4, 0.7)), yaw=rnd.uniform(0, 3),
                       tilt=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)), cell=rnd.randrange(16))
    n_cl = 0
    for i in range(26):                               # wall foot (outside the plinth line), skipping the steps
        x = rnd.uniform(4.0, 60.0)
        if 25.0 < x < 39.0:
            continue
        stone(x, LY + rnd.uniform(1.0, 1.9), rnd.uniform(0.25, 0.7)); n_cl += 1
    for i in range(10):                               # kerb of the steps
        x = rnd.choice((rnd.uniform(25.0, 26.6), rnd.uniform(37.4, 39.0)))
        stone(x, LY + rnd.uniform(1.0, 3.6), rnd.uniform(0.2, 0.45)); n_cl += 1
    for i in range(14):                               # round the ruin and the pillar
        stone(rnd.uniform(38.0, 56.0), LY + rnd.uniform(16.0, 30.0), rnd.uniform(0.25, 0.8)); n_cl += 1
    for (x, y, sc, ly, yw) in ((12.2, LY + 3.0, 0.8, True, 0.4), (21.8, LY + 2.4, 0.75, False, 0.0), (49.6, LY + 3.4, 0.7, True, -0.6)):
        GS.sack(D, rnd, x, y, s=sc, lying=ly, yaw=yw); n_cl += 1
    for i in range(16):                               # straw blown along the wall
        x = rnd.uniform(8.0, 24.0)
        D.box("Hay", (x, LY + rnd.uniform(1.2, 4.5), 0.03), (rnd.uniform(0.5, 1.1), 0.06, 0.04), rot=(0, 0, rnd.uniform(0, 3)), bev=0.0)
        n_cl += 1
    # foreground clutter hugging the edges of the view: the ruin foot (left) and round the cart (right)
    for i in range(12):
        stone(rnd.uniform(39.0, 50.0), LY + rnd.uniform(25.5, 30.5), rnd.uniform(0.2, 0.75)); n_cl += 1
    put(props.barrel, (49.4, LY + 27.5, 0.0), seed=930, lying=True); n_cl += 1
    props.crate(D, 2.2, 931, 28.2, LY + 19.6, 0.0, 0.35); n_cl += 1
    for (x, y, sc, ly, yw) in ((26.4, LY + 20.8, 0.7, False, 0.0), (29.8, LY + 21.4, 0.75, True, 1.1)):
        GS.sack(D, rnd, x, y, s=sc, lying=ly, yaw=yw); n_cl += 1
    for i in range(8):
        stone(rnd.uniform(18.0, 30.0), LY + rnd.uniform(16.0, 24.0), rnd.uniform(0.18, 0.5)); n_cl += 1
    for i in range(12):
        D.box("Hay", (rnd.uniform(20.0, 31.0), LY + rnd.uniform(15.0, 23.0), 0.03), (rnd.uniform(0.5, 1.1), 0.06, 0.04),
              rot=(0, 0, rnd.uniform(0, 3)), bev=0.0); n_cl += 1
    for i in range(24):                               # damp foot of the ruin (camera side)
        GS.moss_tuft(D, rnd, rnd.uniform(40.0, 49.0), LY + rnd.uniform(25.8, 28.5), 0.0, rnd.uniform(0.35, 0.8))
    for i in range(30):                               # moss in the shaded wall foot and the gutters between the steps and the plinth
        x = rnd.uniform(4.0, 60.0)
        if 26.0 < x < 38.0:
            continue
        GS.moss_tuft(D, rnd, x, LY + rnd.uniform(0.95, 1.6), 0.0, rnd.uniform(0.3, 0.85))
    # polish round: no moss domes on the cobble tops.  Low, thin moss bedded IN the mud joints (its top stays
    # below the sett tops, so it only shows in the gaps), thickest at the wall foot and the ruin, none on the path.
    for i in range(2600):
        x = rnd.uniform(14.0, 56.0); y = LY + rnd.uniform(2.0, 26.0)
        edge = min(y - LY, 0.0 if (39.0 < x < 51.0 and LY + 20.0 < y < LY + 30.0) else 99.0)    # near the wall foot or the ruin
        if 33.5 < x < 40.5 and y < LY + 16.0:         # the trodden path to the door stays clean
            continue
        warm = 24.0 < x < 47.0 and y < LY + 14.0      # where the door spill, lanterns and brazier light the setts
        if rnd.random() > (0.9 if (edge < 4.0 or warm) else 0.75):
            continue
        r = rnd.uniform(0.3, 0.65)
        D.lathe("Moss", [(r, 0.0), (r * 0.8, 0.05), (r * 0.4, 0.09), (0.02, 0.1)], segs=7,
                center=(x, y, -0.01), rot=(0, 0, rnd.uniform(0, 3)), cap_bot=False)
    for (cx, cx2) in ((24.0, 27.6), (36.6, 39.2)):     # moss caught in the lantern / candle pools by the door
        for k in range(9):
            GS.moss_tuft(D, rnd, rnd.uniform(cx, cx2), LY + rnd.uniform(0.95, 1.5), 0.0, rnd.uniform(0.35, 0.8))
    for (cx, cy) in ((24.4, LY + 3.9), (39.6, LY + 3.9), (41.4, LY + 3.9), (22.6, LY + 3.9)):   # buttress feet
        for k in range(3):
            GS.moss_tuft(D, rnd, cx + rnd.uniform(-1.4, 1.4), cy + rnd.uniform(0.0, 0.5), 0.0, rnd.uniform(0.3, 0.7))
    coll = bpy.data.collections.new("StreetDressing"); bpy.context.scene.collection.children.link(coll)
    root, objs = D.finish(coll)
    print("STREET clutter pieces (loose):", n_cl)
    return root


def renders(root):
    NR.setup(samples=int(os.environ.get("TAV_SAMPLES", "160")), res=(1600, 1000), moon_strength=2.4, sky_strength=0.10)
    # the square in front (north, +Y) is cobbled; a dirt yard behind and to the sides
    NR.street(kit.cobble_tile, -500, 500, -500, 500, cobble_rects=[(-16.0, LY + 0.5, 6, 3), (-16.0, -16.0, 1, 4)], seed=400)
    droot = street_dressing()
    NR.wet(mat_names=("Dirt",), cover=0.38)        # puddles lie in the mud between the setts, not on every top
    NR.hills()
    NR.no_card_shadows()
    mist = NR.haze((-500, -500, -1), (500, 500, 70), density=float(os.environ.get("TAV_MIST", "0.0016")), colour=(0.56, 0.64, 0.78),
                   anisotropy=0.3, name="Mist")
    smoke = NR.haze((T + 0.1, T + 0.1, 0.05), (LX - T - 0.1, LY - T - 0.1, EAVE + 6), density=0.0035, colour=(0.95, 0.82, 0.66),
                    anisotropy=0.55, name="Smoke")
    NR.add_asset_lights(root, scale=3.0, kinds=("int", "spill"))
    NR.add_asset_lights(droot, scale=3.0, kinds=("int", "spill"))
    # moonlight catch on the ruin (it stands in the tavern's moon shadow): a cold, soft spot from high behind-left
    # that grazes its top beds and step edges so it reads as broken stone, not a black mass.  Render-only.
    kd = bpy.data.lights.new("RuinMoonCatch", "SPOT"); kd.energy = float(os.environ.get("TAV_RUIN_CATCH", "15000"))
    kd.color = (0.62, 0.72, 0.95); kd.spot_size = math.radians(24); kd.spot_blend = 0.8; kd.shadow_soft_size = 2.5
    ko = bpy.data.objects.new("RuinMoonCatch", kd); bpy.context.scene.collection.objects.link(ko)
    ko.location = (48.0, LY + 7.0, 34.0)          # high over the far side of the ruin: grazes its tops toward the camera
    ko.rotation_euler = (Vector((45.0, LY + 24.5, 3.5)) - ko.location).to_track_quat("-Z", "Y").to_euler()
    moon = bpy.data.objects["Moon"]
    glass = bpy.data.materials["WindowGlow"]
    gb = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gcol = gb.inputs["Base Color"].links[0].from_socket
    glow_ext = hm.EMIT["WindowGlow"] * float(os.environ.get("TAV_GLOW", "0.25"))      # dim, candle-lit windows
    shots = {
        "street_eye": ((30.0, LY + 34.0, 5.5), (42.0, LY, 13.0), 18),
        "ext_front_34": ((LX + 62, LY + 96, 30), (LX / 2 + 4, LY / 2, 28), 26),
        "ext_back_34": ((-35, -55, 30), (LX / 2, LY / 2, 18), 30),
        "int_hall_from_door": ((LX / 2, LY - 6, 6.0), (LX / 2 - 6, 12, 7), 18),
        "int_hearth": ((24, 30, 6.0), (T, 34, 6), 22),
        "int_stairs": ((34.0, 27.0, 7.0), (56.0, 41.0, 5.0), 18),
        "int_room_bed": ((T + 14.25 + 2.6, 12.0, G + 5.5), (T + 14.25 + 11.0, 5.0, G + 2.0), 14),
        "int_room_door": ((T + 14.25 + 12.0, 5.0, G + 6.0), (T + 14.25 + 2.5, 12.0, G + 3.5), 14),
        "ruin_check": ((34.0, LY + 36.0, 7.0), (46.0, LY + 26.0, 3.0), 30),     # debug close-up (only on request)
    }
    only = os.environ.get("TAV_SHOTS")
    res_env = os.environ.get("TAV_RES")
    if res_env:
        w, h = res_env.split("x"); bpy.context.scene.render.resolution_x = int(w); bpy.context.scene.render.resolution_y = int(h)
    for name, (loc, tgt, lens) in shots.items():
        if (only and name not in only.split(",")) or (not only and name == "ruin_check"):
            continue
        ext = not name.startswith("int")
        for o in [o for o in bpy.data.objects if o.name.startswith("MoonDisc")]:
            bpy.data.objects.remove(o)
        # moon low behind the building for the front views: the facade sits in cool shadow, rims catch the moonlight
        az = float(os.environ.get("TAV_MOON_AZ", "150")) if loc[1] > LY / 2 else -55.0
        moon.rotation_euler = (math.radians(90 - float(os.environ.get("TAV_MOON_EL", "34"))), 0, math.radians(az))
        mist.hide_render = not ext
        smoke.hide_render = ext
        gb.inputs["Emission Strength"].default_value = glow_ext if ext else 0.0
        if ext and not gb.inputs["Base Color"].links:
            glass.node_tree.links.new(gcol, gb.inputs["Base Color"])
        elif not ext and gb.inputs["Base Color"].links:
            glass.node_tree.links.remove(gb.inputs["Base Color"].links[0])
            gb.inputs["Base Color"].default_value = (0.03, 0.025, 0.02, 1)
        bpy.context.scene.view_settings.exposure = float(os.environ.get("TAV_EXP_EXT" if ext else "TAV_EXP_INT", "0.7" if ext else "1.65"))
        cam = NR.camera(loc, tgt, lens=lens)
        if ext:
            NR.moon_in_view(cam, right=-0.62 if name == "ext_back_34" else 0.70, up=0.66, size_deg=2.2)
        NR.render(os.path.join(REN, name + ".png"))


main()
