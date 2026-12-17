"""Build the nine-placement proof and check every exit from grid occupancy."""
import json
from pathlib import Path

GRID=16
SIDES={'Straight':'SN','Moonwell':'SN','Turn':'EN','Cross':'SENW',
       'Tee':'SEW','Tomb':'S','Shrine':'S','Descent':'SN','Sanctum':'S'}
STEP={'S':(0,-1),'E':(1,0),'N':(0,1),'W':(-1,0)}

def step(x,y,r):
    for _ in range(r%4): x,y=-y,x
    return x,y

def snap(name,x,y,q=0,z=0):
    span=3 if name=='Sanctum' else 1
    a,b=step(span,span,q)
    return name,[(x-min(a,0))*GRID,(y-min(b,0))*GRID,z,q%4]

def proof():
    cells=[snap('Descent',0,-1,z=12)]
    for y in range(6):
        if y==2:
            cells.extend([snap('Tee',0,y,1),snap('Shrine',1,y,3)])
        else:cells.append(snap('Moonwell' if y%3==1 else 'Straight',0,y))
    cells.append(snap('Sanctum',-1,6))
    return cells

def check(cells):
    occupied=set()
    exits=set()
    for name,(x,y,z,q) in cells:
        span=3 if name=='Sanctum' else 1
        assert x%GRID==y%GRID==z%12==0
        for i in range(span):
            for j in range(span):
                a,b=step(i*16+8,j*16+8,q)
                assert (x+a,y+b) not in occupied
                occupied.add((x+a,y+b))
        for side in SIDES[name]:
            dx,dy=STEP[side]
            a,b=step((dx+1)*8*span,(dy+1)*8*span,q)
            level=z-12 if name=='Descent' and side=='N' else z
            exits.add((x+a,y+b,level,*step(dx,dy,q)))
    unmatched=[p for p in exits if (*p[:3],-p[3],-p[4]) not in exits]
    assert unmatched==[(8,-16,12,0,-1)],unmatched
    assert len(occupied)==17 and len(exits)==17
    return cells

if __name__=='__main__':
    cells=check(proof())
    assert json.loads(json.dumps(cells))==json.loads(Path('kit.json').read_text())['sample']
    print('PASS: 9 placements, 17 footprint cells, 8 joined seams and one entrance')

