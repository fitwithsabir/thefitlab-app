"""Animated stick figures (side view, facing right) built from joint angles.

A pose is a set of angles; the skeleton keeps its segment lengths in every pose, so movements look
natural. A movement is a sequence of poses the figure loops through (SVG SMIL animation, which runs
in every current browser). Angles, in degrees:
    torso, neck   from straight up; positive leans toward the way the figure faces
    l1, l2        (thigh, shin) of the near and far leg, from straight down; positive = forward
    a1, a2        (upper arm, forearm), same convention
    f1, f2        foot angle from pointing forward (0) to pointing down (90)
    lift          height off the floor (jumps)
"""
import math

from .svg import BUILD, PAD, W, Svg, anim, esc, fit_size, fmt, lines, text, tone, wrap

L = {'torso': 50, 'neck': 14, 'head': 9, 'thigh': 42, 'shin': 40, 'foot': 13, 'upper': 27, 'fore': 25}

POSES = {
    'stand': dict(torso=0, l1=(0, 0), a1=(4, 2)),
    'stand_arms_fwd': dict(torso=0, l1=(0, 0), a1=(10, 10)),
    'squat': dict(torso=34, l1=(82, -27), a1=(86, 86)),
    'goblet_top': dict(torso=0, l1=(0, 0), a1=(18, 160)),
    'goblet_bottom': dict(torso=30, l1=(82, -27), a1=(48, 170)),
    'box_squat': dict(torso=30, l1=(84, -12), a1=(84, 84)),
    'hinge_top': dict(torso=0, l1=(0, 0), a1=(0, 0)),
    'hinge': dict(torso=74, l1=(14, -6), a1=(0, 0)),
    'pushup_top': dict(torso=77, l1=(-77, -77), a1=(0, 0), f1=105),
    'pushup_bottom': dict(torso=88, l1=(-88, -88), a1=(-52, 18), f1=100),
    'plank': dict(torso=84, l1=(-84, -84), a1=(0, 90), f1=100),
    'plank_b': dict(torso=83, l1=(-83, -83), a1=(0, 90), f1=100),
    'row_start': dict(torso=62, l1=(16, -8), a1=(0, 0)),
    'row_end': dict(torso=62, l1=(16, -8), a1=(-62, -8)),
    'press_start': dict(torso=0, l1=(0, 0), a1=(16, 176)),
    'press_end': dict(torso=0, l1=(0, 0), a1=(178, 180)),
    'lunge_top': dict(torso=0, l1=(18, -4), l2=(-18, -20), f2=35, a1=(0, 0)),
    'lunge_bottom': dict(torso=4, l1=(78, -6), l2=(-14, -82), f2=95, a1=(0, 0)),
    'walk_a': dict(torso=4, l1=(22, 6), l2=(-20, -34), f2=30, a1=(-6, -6), a2=(6, 6)),
    'walk_b': dict(torso=4, l1=(-20, -34), f1=30, l2=(22, 6), a1=(6, 6), a2=(-6, -6)),
    'jump_load': dict(torso=34, l1=(66, -32), a1=(-48, -36)),
    'jump_air': dict(torso=4, l1=(-4, -8), f1=50, a1=(170, 175), lift=24),
    'run_a': dict(torso=14, l1=(72, -16), l2=(-34, -78), f2=40, a1=(-48, 30), a2=(58, 150), lift=6),
    'run_b': dict(torso=14, l1=(-34, -78), f1=40, l2=(72, -16), a1=(58, 150), a2=(-48, 30), lift=6),
    'reach_up': dict(torso=0, l1=(0, 0), a1=(178, 180)),
}

# movement name → (pose sequence, options)
MOVES = {
    'stand': (['stand', 'stand_arms_fwd'], {}),
    'squat': (['stand_arms_fwd', 'squat'], {'mark': 'hip'}),
    'goblet_squat': (['goblet_top', 'goblet_bottom'], {'prop': 'kb', 'mark': 'hip'}),
    'box_squat': (['stand_arms_fwd', 'box_squat'], {'prop': 'box', 'mark': 'hip'}),
    'hinge': (['hinge_top', 'hinge'], {'mark': 'hip'}),
    'rdl': (['hinge_top', 'hinge'], {'prop': 'db', 'mark': 'hip'}),
    'pushup': (['pushup_top', 'pushup_bottom'], {'anchor': 'toe'}),
    'plank': (['plank', 'plank_b'], {'anchor': 'toe', 'hold': .1}),
    'row': (['row_start', 'row_end'], {'prop': 'db'}),
    'press': (['press_start', 'press_end'], {'prop': 'db'}),
    'lunge': (['lunge_top', 'lunge_bottom'], {'mark': 'knee'}),
    'carry': (['walk_a', 'walk_b'], {'prop': 'kb', 'hold': 0, 'anchor': 'hip', 'dur': 1.6}),
    'walk': (['walk_a', 'walk_b'], {'hold': 0, 'anchor': 'hip', 'dur': 1.6}),
    'jump': (['jump_load', 'jump_air'], {'hold': .15, 'dur': 2.4}),
    'sprint': (['run_a', 'run_b'], {'hold': 0, 'anchor': 'hip', 'dur': .9}),
    'reach': (['stand', 'reach_up'], {}),
}


def _v_down(a, length):
    r = math.radians(a)
    return length * math.sin(r), length * math.cos(r)


def _v_up(a, length):
    r = math.radians(a)
    return length * math.sin(r), -length * math.cos(r)


def solve(p):
    """Joint positions for a pose, hip at (0, 0), y downward."""
    pt = {'hip': (0.0, 0.0)}
    t = p.get('torso', 0)
    dx, dy = _v_up(t, L['torso'])
    pt['sh'] = (dx, dy)
    nx, ny = _v_up(p.get('neck', t), L['neck'] + L['head'])
    pt['head'] = (pt['sh'][0] + nx, pt['sh'][1] + ny)
    for side, leg, foot in (('1', 'l1', 'f1'), ('2', 'l2', 'f2')):
        th, sh = p.get(leg, p.get('l1', (0, 0)))
        f = p.get(foot, p.get('f1', 0) if side == '2' and leg not in p else 0)
        kx, ky = _v_down(th, L['thigh'])
        pt['knee' + side] = (kx, ky)
        ax, ay = _v_down(sh, L['shin'])
        pt['ankle' + side] = (kx + ax, ky + ay)
        r = math.radians(f)
        pt['toe' + side] = (pt['ankle' + side][0] + L['foot'] * math.cos(r), pt['ankle' + side][1] + L['foot'] * math.sin(r))
    for side, arm in (('1', 'a1'), ('2', 'a2')):
        u, fo = p.get(arm, p.get('a1', (0, 0)))
        ex, ey = _v_down(u, L['upper'])
        pt['elbow' + side] = (pt['sh'][0] + ex, pt['sh'][1] + ey)
        hx, hy = _v_down(fo, L['fore'])
        pt['hand' + side] = (pt['elbow' + side][0] + hx, pt['elbow' + side][1] + hy)
    return pt


def _ground(pt, lift=0.0):
    """Shift so the lowest point touches y = 0 (the floor), raised by lift."""
    low = max(y for k, (x, y) in pt.items() if k != 'head')
    head_low = pt['head'][1] + L['head']
    low = max(low, head_low)
    return {k: (x, y - low - lift) for k, (x, y) in pt.items()}


def _paths(pt):
    f = lambda k: f'{fmt(round(pt[k][0], 1))} {fmt(round(pt[k][1], 1))}'
    return {
        'body': f'M{f("sh")} L{f("hip")} L{f("knee1")} L{f("ankle1")} L{f("toe1")}',
        'leg2': f'M{f("hip")} L{f("knee2")} L{f("ankle2")} L{f("toe2")}',
        'arm1': f'M{f("sh")} L{f("elbow1")} L{f("hand1")}',
        'arm2': f'M{f("sh")} L{f("elbow2")} L{f("hand2")}',
    }


def _sequence(seq, opts):
    """Solve and ground every pose; keep the anchor joint at the same x."""
    anchor = opts.get('anchor', 'ankle1')
    if anchor in ('ankle', 'toe', 'hand', 'knee'):
        anchor += '1'
    out = []
    for name in seq:
        p = POSES[name]
        pt = _ground(solve(p), p.get('lift', 0))
        ax = pt[anchor][0]
        out.append({k: (x - ax, y) for k, (x, y) in pt.items()})
    return out


def _bbox(poses):
    xs = [x for p in poses for x, _ in p.values()]
    ys = [y for p in poses for _, y in p.values()]
    ys += [p['head'][1] - L['head'] for p in poses]
    return min(xs) - 8, min(ys) - 4, max(xs) + 10, max(ys)


def _values(vals, hold):
    """values/keyTimes/keySplines for looping through poses (returning to the first)."""
    k = len(vals)
    v, kt = [], []
    for j in range(k):
        v += [vals[j], vals[j]]
        kt += [j / k, j / k + hold / k]
    v.append(vals[0])
    kt.append(1)
    # drop zero-length holds
    if hold == 0:
        v = vals + [vals[0]]
        kt = [j / k for j in range(k)] + [1]
    ks = ';'.join(['0.45 0 0.25 1'] * (len(v) - 1))
    return ';'.join(v), ';'.join(f'{t:.3f}' for t in kt), ks


def render(spec):
    figs = spec['figs']
    n = len(figs)
    cols = spec.get('cols') or (n if n <= 3 else 2)
    rows = math.ceil(n / cols)
    cw = W / cols
    ch = spec.get('ch') or (150 if cols >= 3 else 168 if cols == 2 else 190)
    svg = Svg('figure', '')
    y = 8
    if spec.get('title'):
        rows_ = wrap(spec['title'], W - 2 * PAD, 10.5, max_lines=3, mono=True)
        b, h = lines(PAD, y + 11, rows_, 10.5, 14, 'a mono cap', weight=700)
        svg.add(f'<g {anim("fi", 0)}>{b}</g>')
        y += h + 10
    svg.style('.fv .bd{fill:none;stroke:var(--bone,#f2f5ee);stroke-width:5.5;stroke-linecap:round;stroke-linejoin:round}'
              '.fv .bd2{fill:none;stroke:var(--ash,#a3ad9f);stroke-opacity:.55;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}'
              '.fv .flr{stroke:var(--line-2,#2b3228);stroke-width:1.5}')
    labels_h = 0
    laid = []
    for fg in figs:
        sub = wrap(fg.get('sub', ''), cw - 16, 11, False, 3) if fg.get('sub') else []
        laid.append(sub)
        labels_h = max(labels_h, 20 + len(sub) * 13.5)
    for i, fg in enumerate(figs):
        r, c = divmod(i, cols)
        cx0 = c * cw
        top = y + r * (ch + labels_h + 18) + (14 if any(f.get('cue') for f in figs) else 0)
        move = fg.get('move', 'stand')
        if isinstance(move, list):
            seq, opts = move, {}
        else:
            seq, opts = MOVES[move]
        opts = {**opts, **{k: fg[k] for k in ('prop', 'mark', 'anchor', 'hold', 'dur') if k in fg}}
        poses = _sequence(seq, opts)
        x0, y0, x1, y1 = _bbox(poses)
        bw, bh = x1 - x0, y1 - y0
        sc = min(1.3 if cols == 1 else 1.0, (cw - 24) / bw, (ch - 10) / bh) * fg.get('scale', 1)
        floor_y = top + ch
        tx = cx0 + cw / 2 - (x0 + bw / 2) * sc
        hold = opts.get('hold', .32)
        dur = opts.get('dur', fg.get('dur', 3.6))
        delay = i * .35 + .3
        paths = [_paths(p) for p in poses]
        g = f'<line x1="{fmt(cx0 + 10)}" y1="{fmt(floor_y)}" x2="{fmt(cx0 + cw - 10)}" y2="{fmt(floor_y)}" class="flr"/>'
        g += f'<g transform="translate({fmt(tx)} {fmt(floor_y)}) scale({fmt(round(sc, 3))})">'
        prop = opts.get('prop')
        if prop == 'box':
            b = poses[1]
            hy = b['hip'][1]
            g += f'<rect x="{fmt(b["hip"][0] - 34)}" y="{fmt(hy + 10)}" width="40" height="{fmt(-hy - 10)}" rx="4" fill="var(--panel-2,#151913)" stroke="var(--line-2,#2b3228)"/>'

        def an(attr, key):
            vals, kt, ks = _values([pp[key] for pp in paths], hold)
            return (f'<animate attributeName="{attr}" dur="{dur}s" begin="{delay:.2f}s" repeatCount="indefinite" '
                    f'calcMode="spline" values="{vals}" keyTimes="{kt}" keySplines="{ks}"/>')

        def an_xy(key, comp):
            vals = [fmt(round(pp[key][comp], 1)) for pp in poses]
            v, kt, ks = _values(vals, hold)
            return (f'<animate attributeName="{"cx" if comp == 0 else "cy"}" dur="{dur}s" begin="{delay:.2f}s" repeatCount="indefinite" '
                    f'calcMode="spline" values="{v}" keyTimes="{kt}" keySplines="{ks}"/>')

        p0 = paths[0]
        g += f'<path d="{p0["leg2"]}" class="bd2">{an("d", "leg2")}</path>'
        g += f'<path d="{p0["arm2"]}" class="bd2">{an("d", "arm2")}</path>'
        g += f'<path d="{p0["body"]}" class="bd">{an("d", "body")}</path>'
        g += f'<path d="{p0["arm1"]}" class="bd" style="stroke-width:4.5">{an("d", "arm1")}</path>'
        h0 = poses[0]['head']
        g += f'<circle cx="{fmt(round(h0[0], 1))}" cy="{fmt(round(h0[1], 1))}" r="{L["head"]}" fill="var(--bone,#f2f5ee)">{an_xy("head", 0)}{an_xy("head", 1)}</circle>'
        if prop in ('kb', 'db'):
            hd = poses[0]['hand1']
            r_ = 7 if prop == 'kb' else 5.5
            g += f'<circle cx="{fmt(round(hd[0], 1))}" cy="{fmt(round(hd[1], 1))}" r="{r_}" fill="var(--ash,#a3ad9f)" stroke="var(--bone,#f2f5ee)" stroke-width="1.5">{an_xy("hand1", 0)}{an_xy("hand1", 1)}</circle>'
        mk = opts.get('mark')
        if mk:
            key = {'hip': 'hip', 'knee': 'knee1', 'shoulder': 'sh', 'hand': 'hand1', 'ankle': 'ankle1'}[mk]
            m0 = poses[0][key]
            g += f'<circle cx="{fmt(round(m0[0], 1))}" cy="{fmt(round(m0[1], 1))}" r="5" fill="var(--lime,#c8ff2e)" stroke="var(--panel,#0e110d)" stroke-width="1.5">{an_xy(key, 0)}{an_xy(key, 1)}</circle>'
        g += '</g>'
        if fg.get('cue'):
            g += text(cx0 + cw / 2, top - 4, fg['cue'], 10.5, 'm mono cap', 'middle', 700)
        lab = fg.get('label', '')
        g += text(cx0 + cw / 2, floor_y + 20, lab, fit_size(lab, cw - 12, 13.5, True, 10), 'a cap', 'middle', 800)
        if laid[i]:
            b, _ = lines(cx0 + cw / 2, floor_y + 35, laid[i], 11, 13.5, 'm', 'middle')
            g += b
        svg.add(f'<g {anim("fi", i * .35)}>{g}</g>')
    y = y + rows * (ch + labels_h + 18) + (14 if any(f.get('cue') for f in figs) else 0)
    if spec.get('foot'):
        rows_ = wrap(spec['foot'], W - 2 * PAD - 8, 12.5, True)
        b, h = lines(W / 2, y + 10, rows_, 12.5, cls='a', anchor='middle', weight=700)
        svg.add(f'<g {anim("fi", n * .35 + .8)}>{b}</g>')
        y += h + 8
    svg.h = y + 2
    svg.label = spec.get('alt') or 'Animated figures: ' + '; '.join(f'{f.get("label", "")} {f.get("sub", "")}'.strip() for f in figs)
    return svg.render()
