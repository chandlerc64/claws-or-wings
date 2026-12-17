"""
Dark Fantasy 3 class attack clips: Quaternius UAL (CC0) motion retargeted to a blocky R15, then finished for combat.

  py -I build_attacks.py [spec.json] [out.json]      (defaults: attacks_spec.json -> attacks.json)

Retarget: retarget_r15.py (kit copy, RobloxKit examples/dhs/pipeline/tools; rig from r15_rig.json = the default
blocky R15 measured in Studio). On top of it, per clip (spec keys):
  Wrist = 1            lock each Hand to its forearm (taste: R15 hands are never their own moving joint)
  Travel = 0.0         share of the source's sideways / forward hip travel kept (0 = in place: the game moves the body)
  ArmOut = degrees     swing both whole arms out from the body about the chest's forward axis (air between arm and body)
  Upper = true         also write <Name>_Upper: only the waist up (LowerTorso and legs left unkeyed, weight 0), for
                       attacking while walking (taste: moving while busy = legs only)
Every clip keeps the kit tool's keys (Start/End trim, Speed, Upright, Ground, GroundSmooth, Loop).

Output JSON (one source for review and upload, built into KeyframeSequences by build_keyframes.luau):
  { Clips = [ { Name, Loop, Length, Hit, Keys = [ { T, Root = {x,y,z}, J = { Joint = {9 rotation numbers} } } ] } ] }
Hit = the clip time where the weapon hand moves fastest inside the spec's HitWindow (the contact frame);
AnimationConfig copies it, and the controller plays the clip at Hit / CombatConfig windup speed.
"""
import json, sys, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import retarget_r15 as R  # noqa: E402

UAL = 'C:/Users/Preston/RobloxPacks/QuaterniusUAL/'
LEGS = {'Root', 'LeftHip', 'LeftKnee', 'LeftAnkle', 'RightHip', 'RightKnee', 'RightAnkle'}


def joint_of(part):
    return next(j for j in R.RIG['joints'] if j[2] == part)[0]


def finish(entry, keys):
    """keys = [(t, joints, root)] from retarget(); returns the finished list"""
    out = []
    travel = entry.get('Travel', 0.0)
    base = keys[0][2].copy()
    for t, joints, root in keys:
        joints = dict(joints)
        root = root.copy()
        root[0] = base[0] + (root[0] - base[0]) * travel
        root[2] = base[2] + (root[2] - base[2]) * travel
        if entry.get('Wrist', 1):
            joints['LeftWrist'] = np.eye(3)
            joints['RightWrist'] = np.eye(3)
        if entry.get('ArmOut'):
            for side, sign in (('Left', 1), ('Right', -1)):  # measured: + = away from the chest
                joints[side + 'Shoulder'] = R.axis_rot([0, 0, 1], sign * entry['ArmOut']) @ joints[side + 'Shoulder']
        out.append((t, joints, root))
    return out


def hand_speed(entry, keys):
    """time of the fastest weapon hand travel (rig space, studs/s) inside HitWindow"""
    hand = entry.get('HitHand', 'RightHand')
    lo, hi = entry.get('HitWindow', [0, 1e9])
    pos = [R.fk(j, root)[hand][1] for _, j, root in keys]
    best, at, peak = -1, keys[0][0], 0
    for i in range(1, len(keys)):
        dt = keys[i][0] - keys[i - 1][0]
        v = np.linalg.norm(pos[i] - pos[i - 1]) / dt
        mid = (keys[i][0] + keys[i - 1][0]) / 2
        if lo <= mid <= hi and v > best:
            best, at = v, mid
        peak = max(peak, v)
    return at, best


def pack(name, entry, keys, hit, upper):
    clip = {'Name': name, 'Loop': bool(entry.get('Loop')), 'Length': round(keys[-1][0], 4), 'Hit': round(hit, 4),
            'Upper': upper, 'Keys': []}
    for t, joints, root in keys:
        j = {n: [round(float(x), 6) for x in r.flatten()] for n, r in joints.items() if not (upper and n in LEGS)}
        clip['Keys'].append({'T': round(t, 4), 'Root': [round(float(x), 5) for x in root], 'J': j})
    return clip


def main():
    spec = json.load(open(os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else 'attacks_spec.json')))
    out_path = os.path.join(HERE, sys.argv[2] if len(sys.argv) > 2 else 'attacks.json')
    clips = []
    for entry in spec:
        entry = dict(entry)
        entry['Glb'] = UAL + entry['Glb']
        keys = finish(entry, R.retarget(entry))
        hit, speed = hand_speed(entry, keys)
        clips.append(pack(entry['Name'], entry, keys, hit, False))
        if entry.get('Upper'):
            clips.append(pack(entry['Name'] + '_Upper', entry, keys, hit, True))
        print('%-22s %5.2f s  %3d keys  hit %.3f s (hand %.0f studs/s)' % (entry['Name'], keys[-1][0], len(keys), hit, speed))
    json.dump({'Clips': clips}, open(out_path, 'w'), separators=(',', ':'))
    print('wrote', os.path.relpath(out_path, HERE), '%.0f KB' % (os.path.getsize(out_path) / 1024))


if __name__ == '__main__':
    main()
