"""
Retarget clips from a Quaternius Universal Animation Library GLB to Roblox R15 KeyframeSequences (.rbxmx).
Pure Python + numpy, no Blender.

  python -I retarget_r15.py <out.rbxmx> <spec.json>
  spec.json = [ { "Name": "Slide", "Glb": "path.glb", "Clips": ["Slide_Start", "Slide_Loop"], "Loop": false,
                  "Fps": 30, "Ground": "feet" | "body" | "none", "Start": 0, "End": null, "Speed": 1 } ]
  Upright = { "UpperTorso": 0.5, "Head": 0.9 }: how much of a part's lean to remove (1 = keeps only its turn left
  and right). Mocap crouches hunch and look at the floor; a blocky R15 reads better upright with a level head.
  ArmPose = { "Forward": 20, "Out": 2, "Bend": 70, "In": 15, "Keep": 0.15 }: replaces the mocap arms with a set pose
  (degrees, in the chest's own directions: upper arm swung Forward and Out from hanging, elbow Bent forward, forearm
  turned In toward the knees) and keeps only
  the Keep fraction of the mocap arm motion on top. Mocap arms clear a round body; R15 shoulders are already a
  block away from the chest, so a mocap crouch reads as elbows flared out like a gorilla.
  ArmTuck = degrees both arms are swung in toward the body (keeps the mocap swing; for runs, where ArmPose would kill it).
  Center = true: removes the clip's average hip offset, so a swim or float hangs where the character is.
  GroundSmooth = seconds of source time the floor correction is averaged over (0 = per frame, which jitters).
  Start trims the first clip, End trims the last one (seconds of source time); Speed plays it faster (the game
  plays the clip at 1x, so the pace is baked in here).
  (several clips in one entry are played back to back)

Method: every mapped bone's world rotation is compared with a reference pose (the pack's A_TPose with the arms and
legs straightened to point down, which is the R15 rest pose). That delta is the R15 part's rotation in rig space;
a joint's transform is parent delta inverse * child delta, because R15 joint offsets carry no rotation. The pelvis
offset is scaled by the leg-length ratio. "Ground" then moves the whole body up or down per frame so the lowest
foot ("feet") or lowest body part ("body") rests on the floor, since R15 proportions differ from the source.
"""
import json, struct, sys, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = json.load(open(os.path.join(HERE, 'r15_rig.json')))
BONE = {  # R15 part -> source bone
    'LowerTorso': 'pelvis',  # spine_02, not spine_03: the R15 chest is one block, and the top of a hunched spine lies flat
    'UpperTorso': 'spine_02', 'Head': 'Head',
    'LeftUpperArm': 'upperarm_l', 'LeftLowerArm': 'lowerarm_l', 'LeftHand': 'hand_l',
    'RightUpperArm': 'upperarm_r', 'RightLowerArm': 'lowerarm_r', 'RightHand': 'hand_r',
    'LeftUpperLeg': 'thigh_l', 'LeftLowerLeg': 'calf_l', 'LeftFoot': 'foot_l',
    'RightUpperLeg': 'thigh_r', 'RightLowerLeg': 'calf_r', 'RightFoot': 'foot_r',
}
STRAIGHTEN = {  # bone -> (bone whose direction is straightened, its child): pointed straight down in the reference
    'upperarm': ('upperarm', 'lowerarm'), 'lowerarm': ('lowerarm', 'hand'), 'hand': ('lowerarm', 'hand'),
    'thigh': ('thigh', 'calf'), 'calf': ('calf', 'foot'),
}
FLIP = np.diag([-1.0, 1.0, -1.0])  # glTF faces +Z, Roblox faces -Z
COMP = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
WIDTH = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}


class Glb:
    def __init__(self, path):
        raw = open(path, 'rb').read()
        n = struct.unpack_from('<I', raw, 12)[0]
        self.g = json.loads(raw[20:20 + n])
        self.bin = raw[20 + n + 8:]
        self.nodes = self.g['nodes']
        self.parent = {c: i for i, nd in enumerate(self.nodes) for c in nd.get('children', [])}
        self.index = {nd.get('name'): i for i, nd in enumerate(self.nodes)}
        self.clips = {a['name']: a for a in self.g['animations']}

    def accessor(self, i):
        a = self.g['accessors'][i]
        v = self.g['bufferViews'][a['bufferView']]
        w = WIDTH[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        arr = np.frombuffer(self.bin, dtype=np.dtype(COMP[a['componentType']]).newbyteorder('<'), count=a['count'] * w, offset=off)
        return arr.reshape(a['count'], w).astype(np.float64)

    def tracks(self, clip):
        out = {}
        a = self.clips[clip]
        for ch in a['channels']:
            s = a['samplers'][ch['sampler']]
            out[(ch['target']['node'], ch['target']['path'])] = (self.accessor(s['input'])[:, 0], self.accessor(s['output']))
        return out

    def length(self, clip):
        return max(t[0][-1] for t in self.tracks(clip).values())


def quat_matrix(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def sample(track, t, is_rot):
    times, vals = track
    if t <= times[0]:
        return vals[0]
    if t >= times[-1]:
        return vals[-1]
    i = int(np.searchsorted(times, t)) - 1
    f = (t - times[i]) / (times[i + 1] - times[i])
    a, b = vals[i], vals[i + 1]
    if is_rot:
        if np.dot(a, b) < 0:
            b = -b
        q = a + (b - a) * f  # nlerp: keys are dense
        return q / np.linalg.norm(q)
    return a + (b - a) * f


def world(glb, tracks, t):
    """world 4x4 of every node at time t"""
    out = {}

    def solve(i):
        if i in out:
            return out[i]
        nd = glb.nodes[i]
        T = np.array(nd.get('translation', [0, 0, 0]), float)
        R = np.array(nd.get('rotation', [0, 0, 0, 1]), float)
        S = np.array(nd.get('scale', [1, 1, 1]), float)
        if (i, 'translation') in tracks:
            T = sample(tracks[(i, 'translation')], t, False)
        if (i, 'rotation') in tracks:
            R = sample(tracks[(i, 'rotation')], t, True)
        if (i, 'scale') in tracks:
            S = sample(tracks[(i, 'scale')], t, False)
        m = np.eye(4)
        m[:3, :3] = quat_matrix(R) * S
        m[:3, 3] = T
        if i in glb.parent:
            m = solve(glb.parent[i]) @ m
        out[i] = m
        return m

    for i in range(len(glb.nodes)):
        solve(i)
    return out


def rot(m):
    r = m[:3, :3].copy()
    for c in range(3):
        r[:, c] /= np.linalg.norm(r[:, c])
    return r


def arc(a, b):
    """shortest rotation taking direction a to direction b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


class Reference:
    def __init__(self, glb):
        w = world(glb, glb.tracks('A_TPose'), 0.0)
        pos = lambda n: w[glb.index[n]][:3, 3]
        self.rot = {}
        for part, bone in BONE.items():
            r = rot(w[glb.index[bone]])
            stem, side = bone[:-2], bone[-2:]
            if stem in STRAIGHTEN:
                a, b = STRAIGHTEN[stem]
                r = arc(pos(b + side) - pos(a + side), np.array([0.0, -1.0, 0.0])) @ r
            self.rot[part] = r
        self.pelvis = pos('pelvis').copy()
        floor = min(pos('ball_l')[1], pos('ball_r')[1], pos('foot_l')[1], pos('foot_r')[1])
        r15_hip = RIG['joints'][0][3][1] + RIG['joints'][9][3][1] - RIG['joints'][0][4][1] - RIG['floor']
        self.scale = r15_hip / (pos('thigh_l')[1] - floor)


def fk(joints, root_pos):
    """R15 part rotation + position in rig space from joint transforms"""
    cf = {'HumanoidRootPart': (np.eye(3), np.zeros(3))}
    for name, p0, p1, c0, c1 in RIG['joints']:
        pr, pp = cf[p0]
        r = pr @ joints[name]
        offset = root_pos if name == 'Root' else np.zeros(3)
        p = pp + pr @ (np.array(c0) + offset) - r @ np.array(c1)
        cf[p1] = (r, p)
    return cf


def lowest(cf, parts):
    low = 1e9
    for part in parts:
        r, p = cf[part]
        s = np.array(RIG['sizes'][part]) / 2
        low = min(low, p[1] - abs(r[1, 0]) * s[0] - abs(r[1, 1]) * s[1] - abs(r[1, 2]) * s[2])
    return low


def upright(r, amount):
    """blend rotation r toward the same facing with no lean (rotation about Y only)"""
    fwd = r @ np.array([0.0, 0.0, -1.0])
    yaw = np.arctan2(-fwd[0], -fwd[2])
    c, s_ = np.cos(yaw), np.sin(yaw)
    flat = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    # rotate r by a fraction of the rotation that takes it to flat (axis-angle of flat * r^T)
    d = flat @ r.T
    angle = np.arccos(np.clip((np.trace(d) - 1) / 2, -1, 1))
    if angle < 1e-6:
        return r
    axis = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / (2 * np.sin(angle))
    a = angle * amount
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return (np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k) @ r


def axis_rot(axis, degrees):
    a = np.radians(degrees)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]], float)
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def blend(a, b, f):
    """rotation a turned the fraction f of the way to rotation b"""
    d = b @ a.T
    angle = np.arccos(np.clip((np.trace(d) - 1) / 2, -1, 1))
    if angle < 1e-6:
        return a
    axis = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / (2 * np.sin(angle))
    return axis_rot(axis, np.degrees(angle * f)) @ a


def arm_pose(delta, pose):
    """set both arms to a pose in the chest's directions, keeping pose['Keep'] of the mocap motion"""
    chest = delta['UpperTorso']
    for side, sign in (('Left', -1), ('Right', 1)):
        upper = chest @ axis_rot([0, 0, 1], sign * pose['Out']) @ axis_rot([1, 0, 0], pose['Forward'])
        lower = upper @ axis_rot([0, 1, 0], sign * pose['In']) @ axis_rot([1, 0, 0], pose['Bend'])
        for part, target in ((side + 'UpperArm', upper), (side + 'LowerArm', lower), (side + 'Hand', lower)):
            delta[part] = blend(target, delta[part], pose['Keep'])


def arm_tuck(delta, degrees):
    """swing both whole arms in toward the body about the chest's forward axis, keeping the mocap swing"""
    chest = delta['UpperTorso']
    for side, sign in (('Left', -1), ('Right', 1)):
        turn = chest @ axis_rot([0, 0, 1], -sign * degrees) @ chest.T
        for part in (side + 'UpperArm', side + 'LowerArm', side + 'Hand'):
            delta[part] = turn @ delta[part]


def retarget(entry):
    glb = Glb(entry['Glb'])
    ref = Reference(glb)
    fps = entry.get('Fps', 30)
    keys, clock = [], 0.0
    for ci, clip in enumerate(entry['Clips']):
        tracks = glb.tracks(clip)
        start = entry.get('Start', 0) if ci == 0 else 0
        end = glb.length(clip)
        if ci == len(entry['Clips']) - 1 and entry.get('End'):
            end = entry['End']
        n = max(1, int(round((end - start) * fps)))
        for f in range(0 if ci == 0 else 1, n + 1):
            t = start + (end - start) * f / n
            w = world(glb, tracks, t)
            delta = {'HumanoidRootPart': np.eye(3)}
            for part, bone in BONE.items():
                delta[part] = FLIP @ rot(w[glb.index[bone]]) @ ref.rot[part].T @ FLIP
            for part, amount in entry.get('Upright', {}).items():
                delta[part] = upright(delta[part], amount)
            if 'ArmPose' in entry:
                arm_pose(delta, entry['ArmPose'])
            if 'ArmTuck' in entry:
                arm_tuck(delta, entry['ArmTuck'])
            joints = {name: delta[p0].T @ delta[p1] for name, p0, p1, _, _ in RIG['joints']}
            root = FLIP @ (w[glb.index['pelvis']][:3, 3] - ref.pelvis) * ref.scale
            cf = fk(joints, root)
            mode = entry.get('Ground', 'feet')
            lift = 0.0
            if mode != 'none':
                parts = ['LeftFoot', 'RightFoot'] if mode == 'feet' else list(RIG['sizes'])
                lift = RIG['floor'] - lowest(cf, parts)
            keys.append([(clock + (t - start)) / entry.get('Speed', 1), joints, root, lift])
        clock += end - start
    lifts = np.array([k[3] for k in keys])
    window = int(round(entry.get('GroundSmooth', 0) * fps))
    if window > 1:
        n = len(lifts)
        if entry.get('Loop'):
            idx = (np.arange(n)[:, None] + np.arange(-window // 2, window // 2 + 1)[None, :]) % (n - 1)
        else:
            idx = np.clip(np.arange(n)[:, None] + np.arange(-window // 2, window // 2 + 1)[None, :], 0, n - 1)
        lifts = lifts[idx].mean(axis=1)
    for k, lift in zip(keys, lifts):
        k[2][1] += lift
    if entry.get('Center'):  # keep the motion but hang the hips at their rest height (swims, floats)
        mean = np.mean([k[2] for k in keys], axis=0)
        for k in keys:
            k[2] -= mean
    return [(k[0], k[1], k[2]) for k in keys]


def cframe_xml(r, p):
    names = ['R00', 'R01', 'R02', 'R10', 'R11', 'R12', 'R20', 'R21', 'R22']
    s = ''.join('<%s>%.6f</%s>' % (n, v, n) for n, v in zip(names, r.flatten()))
    return '<CoordinateFrame name="CFrame"><X>%.5f</X><Y>%.5f</Y><Z>%.5f</Z>%s</CoordinateFrame>' % (p[0], p[1], p[2], s)


def pose_xml(part, keyjoints, root, children):
    joint = next(j for j in RIG['joints'] if j[2] == part) if part != 'HumanoidRootPart' else None
    r = keyjoints[joint[0]] if joint else np.eye(3)
    p = root if part == 'LowerTorso' else np.zeros(3)
    inner = ''.join(pose_xml(c, keyjoints, root, children) for c in children.get(part, []))
    return ('<Item class="Pose"><Properties><string name="Name">%s</string>%s<float name="Weight">%d</float>'
            '<token name="EasingStyle">0</token><token name="EasingDirection">0</token></Properties>%s</Item>'
            % (part, cframe_xml(r, p), 0 if joint is None else 1, inner))


def sequence_xml(entry, keys):
    children = {}
    for _, p0, p1, _, _ in RIG['joints']:
        children.setdefault(p0, []).append(p1)
    frames = ''.join('<Item class="Keyframe"><Properties><string name="Name">Keyframe</string><float name="Time">%.5f</float></Properties>%s</Item>'
                     % (t, pose_xml('HumanoidRootPart', j, root, children)) for t, j, root in keys)
    return ('<Item class="KeyframeSequence"><Properties><string name="Name">%s</string><bool name="Loop">%s</bool>'
            '<token name="Priority">2</token></Properties>%s</Item>' % (entry['Name'], 'true' if entry.get('Loop') else 'false', frames))


if __name__ == '__main__':
    out, spec = sys.argv[1], json.load(open(sys.argv[2]))
    body = ''
    for entry in spec:
        keys = retarget(entry)
        ys = [k[2][1] for k in keys]
        print('%s: %d keys, %.2f s, root drop %.2f..%.2f studs' % (entry['Name'], len(keys), keys[-1][0], min(ys), max(ys)))
        body += sequence_xml(entry, keys)
    open(out, 'w').write('<roblox version="4">' + body + '</roblox>')
