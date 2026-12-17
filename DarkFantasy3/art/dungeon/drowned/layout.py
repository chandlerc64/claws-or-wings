"""layout.py - the Drowned Ossuary proof: port pairing over the sample route (same rules and helpers as the Sunken
Crypt's layout.py), plus two checks against the built source (build/meta.json, from build_drowned.py):
  * cell ownership: every exported mesh, collider and light centre lies inside a cell its own room owns (DungeonService
    cuts the placed source into 16-stud cells by part centre, so a stray centre would land in the wrong room);
  * the lane test result written by the build (12-stud lane clear of solid geometry and colliders up to 7 studs).
Run: py layout.py   (after the build; prints PASS or raises)."""
import json
from pathlib import Path

HERE = Path(__file__).parent
GRID = 16
SIDES = {'Straight': 'SN', 'Moonwell': 'SN', 'Turn': 'EN', 'Cross': 'SENW',
         'Tee': 'SEW', 'Tomb': 'S', 'Shrine': 'S', 'Descent': 'SN', 'Sanctum': 'S'}
STEP = {'S': (0, -1), 'E': (1, 0), 'N': (0, 1), 'W': (-1, 0)}


def step(x, y, r):
    for _ in range(r % 4):
        x, y = -y, x
    return x, y


def snap(name, x, y, q=0, z=0):
    span = 3 if name == 'Sanctum' else 1
    a, b = step(span, span, q)
    return name, [(x - min(a, 0)) * GRID, (y - min(b, 0)) * GRID, z, q % 4]


def proof():
    """the crypt's nine placements (identical cells: DungeonConfig.Rooms carries over) + a branch for Turn/Cross/Tomb."""
    cells = [snap('Descent', 0, -1, z=12)]
    for y in range(6):
        if y == 2:
            cells.extend([snap('Tee', 0, y, 1), snap('Shrine', 1, y, 3)])
        else:
            cells.append(snap('Moonwell' if y % 3 == 1 else 'Straight', 0, y))
    cells.append(snap('Sanctum', -1, 6))
    cells += [snap('Cross', 4, 2), snap('Tomb', 4, 3), snap('Turn', 5, 2, 2), snap('Tomb', 5, 1, 2)]
    return cells


def footprint(name, x, y, q):
    span = 3 if name == 'Sanctum' else 1
    out = []
    for i in range(span):
        for j in range(span):
            a, b = step(i * 16 + 8, j * 16 + 8, q)
            out.append(((x + a) // GRID, (y + b) // GRID))
    return out


def ports(cells):
    exits = set()
    for name, (x, y, z, q) in cells:
        span = 3 if name == 'Sanctum' else 1
        for side in SIDES[name]:
            dx, dy = STEP[side]
            a, b = step((dx + 1) * 8 * span, (dy + 1) * 8 * span, q)
            level = z - 12 if name == 'Descent' and side == 'N' else z
            exits.add((x + a, y + b, level, *step(dx, dy, q)))
    return exits


def closure_port(x, y, z, q):
    """a south-edge closure placed at [x, y, z, q] seals the port at its edge midpoint (facing out of the room)."""
    a, b = step(8, 0, q)
    return (x + a, y + b, z, *step(0, -1, q))


def check(cells, closures):
    occupied = set()
    for name, (x, y, z, q) in cells:
        assert x % GRID == y % GRID == z % 12 == 0
        for c in footprint(name, x, y, q):
            assert c not in occupied, (name, c)
            occupied.add(c)
    exits = ports(cells)
    unmatched = sorted(p for p in exits if (*p[:3], -p[3], -p[4]) not in exits)
    sealed = {closure_port(*pl) for _, pl in closures}
    assert sealed <= set(unmatched), (sealed, unmatched)
    open_ = [p for p in unmatched if p not in sealed]
    assert open_ == [(8, -16, 12, 0, -1)], open_
    return occupied, exits, unmatched


def ownership(cells):
    """every mesh / collider / light centre of placement k must sit in a cell of room k's footprint."""
    meta = json.loads((HERE / 'build' / 'meta.json').read_text())
    assert [s['room'] for s in meta['source']] == [c[0] for c in cells], 'build/meta.json is stale: rebuild'
    bad, n = [], 0
    for s, (name, (x, y, z, q)) in zip(meta['source'], cells):
        own = set(footprint(name, x, y, q))
        items = [(m['name'], m['centre']) for m in s['meshes']] + [('collider ' + c['part'], c['pos']) for c in s['colliders']] + \
                [('light ' + L['kind'], L['pos']) for L in s['lights']]
        for label, (rx, ry, rz) in items:              # Roblox-local (x, y, z) -> cell (floor(x/16), floor(-z/16))
            n += 1
            cell = (int(rx // GRID), int((-rz) // GRID))
            if cell not in own:
                bad.append((s['asset'], label, cell))
    assert not bad, bad[:20]
    assert not meta['lane_fail'], meta['lane_fail'][:6]
    return n


if __name__ == '__main__':
    sample = json.loads((HERE / 'sample.json').read_text())
    cells = [tuple([p[0], p[1]]) for p in proof()]
    assert [[c[0], c[1]] for c in cells] == [[p[0], p[1]] for p in sample['placements']], 'sample.json differs from proof()'
    occupied, exits, unmatched = check(cells, sample['closures'])
    kit = json.loads((HERE / 'kit.json').read_text()) if (HERE / 'kit.json').exists() else None
    if kit:
        assert [[p[0], p[1]] for p in kit['sample']] == [[p[0], p[1]] for p in sample['placements']]
    n = ownership(cells)
    joined = (len(exits) - len(unmatched)) // 2
    print(f'PASS: {len(cells)} placements, {len(occupied)} footprint cells, {joined} joined seams, one open entrance '
          f'(stair top), {len(sample["closures"])} branch ports sealed by Gate/Portcullis; {n} mesh/collider/light centres '
          f'in their own room cells; 12-stud lane clear')
