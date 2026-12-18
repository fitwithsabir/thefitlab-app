"""The visual templates. Each takes a spec (dict) and returns an animated SVG string.

Teaching principles built into every template (Mayer's multimedia principles):
- one idea per picture, words placed next to what they describe (spatial contiguity)
- parts appear in the order the card explains them (segmenting, signalling)
- a spotlight then walks through the parts again, so the eye rehearses the sequence
- no decoration that doesn't carry meaning (coherence)
"""
import math

from .svg import (BUILD, PAD, W, Svg, anim, arrow_head, esc, fit_size, fmt, lines, mono_width, rect,
                  smooth_path, spotlight_css, text, text_width, tone, wrap)
from . import figures

PALETTE = ['var(--lime,#c8ff2e)', 'var(--info,#5ce1e6)', 'var(--warn,#ffc53d)', 'var(--acc2,#7aa7ff)',
           'var(--danger,#ff5a5f)', 'var(--ash,#a3ad9f)', 'var(--moss,#7fc400)']
OPS = {'+', '−', '-', '×', '÷', '=', '→', '≈', 'vs', '+/−'}


def _txt(item, key='h'):
    if isinstance(item, str):
        return item if key == 'h' else ''
    return item.get(key, '') or ''


def _eyebrow(svg, spec, y):
    """Optional small title line(s) at the top. Returns the next y."""
    t = spec.get('title')
    if not t:
        return y
    rows = wrap(t, W - 2 * PAD, 10.5, max_lines=3, mono=True)
    body, h = lines(PAD, y + 11, rows, 10.5, 14, 'a mono cap', weight=700)
    svg.add(f'<g {anim("fi", 0)}>{body}</g>')
    return y + h + 10


def _foot(svg, spec, y):
    """Optional closing line under the picture (a rule, a takeaway). Returns the new height."""
    f = spec.get('foot')
    if not f:
        return y
    rows = wrap(f, W - 2 * PAD - 8, 12.5, bold=True)
    body, h = lines(W / 2, y + 16, rows, 12.5, cls='a', anchor='middle', weight=700)
    svg.add(f'<g {anim("fi", spec.get("_end", 1.5))}>{body}</g>')
    return y + h + 14


# ---------------------------------------------------------------------------------------------
def steps(spec):
    """A sequence: numbered steps joined by arrows. dir: 'v' (default for 4+), 'h' (up to 3)."""
    items = spec['items']
    n = len(items)
    short = all(len(_txt(i)) <= 16 and len(_txt(i, 's')) <= 46 for i in items)
    horizontal = spec.get('dir') == 'h' or (spec.get('dir', 'auto') == 'auto' and n <= 3 and short)
    svg = Svg('steps', '')
    y = _eyebrow(svg, spec, 10)
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 1.6 + .6
    if horizontal:
        gap = 22
        bw = (W - 2 * PAD - gap * (n - 1)) / n
        cells = []
        for it in items:
            hl = wrap(_txt(it), bw - 20, 14, True)
            sl = wrap(_txt(it, 's'), bw - 20, 12)
            cells.append((hl, sl))
        bh = max(28 + len(h) * 18 + (len(s) * 15.5 + 6 if s[0] else 0) for h, s in cells) + 12
        for i, (it, (hl, sl)) in enumerate(zip(items, cells)):
            x = PAD + i * (bw + gap)
            d = i * BUILD * 1.6
            col = tone(it.get('tone') if isinstance(it, dict) else None)[0]
            g = rect(x, y, bw, bh, 12)
            g += f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(bw)}" height="{fmt(bh)}" rx="12" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
            g += text(x + 12, y + 20, f'{i + 1:02d}', 10.5, 'mono', weight=700, extra=f' fill="{col}"')
            body, hh = lines(x + 12, y + 42, hl, 14, 18, 't', weight=700)
            g += body
            if sl[0]:
                b2, _ = lines(x + 12, y + 42 + hh + 2, sl, 12, 15.5, 'm')
                g += b2
            svg.add(f'<g {anim("fi", d)}>{g}</g>')
            if i < n - 1:
                ax = x + bw + 4
                svg.add(f'<path d="M{fmt(ax)} {fmt(y + bh / 2)} h{gap - 12}" pathLength="1" {anim("lnA dr", d + .25)}/>')
                svg.add(f'<g {anim("fi", d + .7)}>' + arrow_head(ax + gap - 6, y + bh / 2, 0, 7, 'ahA') + '</g>')
        y += bh + 12
    else:
        x0 = PAD + 15
        tx = PAD + 40
        tw = W - PAD - tx - 6
        rows = []
        for it in items:
            tag = _txt(it, 'tag') if isinstance(it, dict) else ''
            tagw = text_width(tag, 10.5, True) + 16 if tag else 0
            hl = wrap(_txt(it), tw - (tagw + 6 if tag else 0), 14, True)
            sl = wrap(_txt(it, 's'), tw, 12.5) if _txt(it, 's') else []
            h = 8 + len(hl) * 18 + (len(sl) * 16 + 3 if sl else 0) + 8
            rows.append((tag, tagw, hl, sl, max(h, 40)))
        ys = []
        cy = y
        for r in rows:
            ys.append(cy)
            cy += r[4] + 8
        # connector behind the badges
        if n > 1:
            svg.add(f'<path d="M{x0} {fmt(ys[0] + 20)} V{fmt(ys[-1] + 20)}" pathLength="1" {anim("lnS dr", .1, "animation-duration:" + fmt(n * BUILD * 1.6) + "s")}/>')
        for i, (it, (tag, tagw, hl, sl, h)) in enumerate(zip(items, rows)):
            d = i * BUILD * 1.6
            ty = ys[i]
            col = tone(it.get('tone') if isinstance(it, dict) else None)
            g = f'<rect x="{PAD}" y="{fmt(ty)}" width="{W - 2 * PAD}" height="{fmt(h)}" rx="12" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
            g += f'<circle cx="{x0}" cy="{fmt(ty + 20)}" r="12" fill="var(--panel,#0e110d)" stroke="{col[0]}" stroke-width="1.5"/>'
            g += text(x0, ty + 24, i + 1, 11, 'mono', 'middle', 700, f' fill="{col[0]}"')
            body, hh = lines(tx, ty + 24, hl, 14, 18, 't', weight=700)
            g += body
            if sl:
                b2, _ = lines(tx, ty + 24 + hh + 1, sl, 12.5, 16, 'm')
                g += b2
            if tag:
                g += rect(W - PAD - 8 - tagw, ty + 10, tagw, 20, 10, 'field')
                g += text(W - PAD - 8 - tagw / 2, ty + 24, tag, 10.5, 'a mono', 'middle', 700)
            svg.add(f'<g {anim("fi", d)}>{g}</g>')
        y = cy
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 8
    svg.label = spec.get('alt') or 'Steps: ' + '; '.join(f'{i + 1}. {_txt(it)}' for i, it in enumerate(items))
    return svg.render()


# ---------------------------------------------------------------------------------------------
def cycle(spec):
    """A loop: stages around a circle with arrows, a dot travelling round, a spotlight."""
    items = spec['items']
    n = len(items)
    svg = Svg('cycle', '')
    top = _eyebrow(svg, spec, 6)
    R = 104 if n <= 5 else 116
    pill_w = 118 if n <= 6 else 104
    pills = [wrap(_txt(it), pill_w - 16, 12.5, True, 2) for it in items]
    ph = 30 if all(len(p) == 1 for p in pills) else 44
    cx, cy = W / 2, top + R + ph / 2 + 6
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 1.5 + .8
    # ring + travelling dot
    ring = f'M{fmt(cx)} {fmt(cy - R)} A{R} {R} 0 1 1 {fmt(cx)} {fmt(cy + R)} A{R} {R} 0 1 1 {fmt(cx)} {fmt(cy - R)}'
    svg.add(f'<path d="{ring}" pathLength="1" {anim("lnS dr", 0, "animation-duration:1.4s")}/>')
    for i in range(n):
        a0 = math.radians(-90 + i * 360 / n)
        a1 = math.radians(-90 + (i + 1) * 360 / n)
        mid = (a0 + a1) / 2
        ax, ay = cx + R * math.cos(mid), cy + R * math.sin(mid)
        svg.add(f'<g {anim("fi", i * BUILD * 1.5 + .4)}>' + arrow_head(ax, ay, math.degrees(mid) + 90, 7, 'ahA') + '</g>')
    svg.add(f'<circle r="5" fill="var(--lime,#c8ff2e)" opacity=".9"><animateMotion dur="{max(6, n * 1.7):.1f}s" '
            f'begin="{build_end:.1f}s" repeatCount="indefinite" path="{ring}"/></circle>')
    for i, it in enumerate(items):
        a = math.radians(-90 + i * 360 / n)
        px, py = cx + R * math.cos(a), cy + R * math.sin(a)
        d = i * BUILD * 1.5
        g = rect(px - pill_w / 2, py - ph / 2, pill_w, ph, ph / 2 if ph == 30 else 14, 'box')
        g += f'<rect x="{fmt(px - pill_w / 2)}" y="{fmt(py - ph / 2)}" width="{pill_w}" height="{ph}" rx="{ph / 2 if ph == 30 else 14}" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
        ls = pills[i]
        body, _ = lines(px, py + 4.5 - (len(ls) - 1) * 7.5, ls, 12.5, 15, 't', 'middle', 700)
        g += body
        svg.add(f'<g {anim("pop", d)}>{g}</g>')
    c = spec.get('center')
    if c:
        cl = c if isinstance(c, list) else [c]
        size = 15 if len(cl) == 1 else 13
        body, hh = lines(cx, cy + 5 - (len(cl) - 1) * size * .65, cl, size, size * 1.3, 'a', 'middle', 800)
        svg.add(f'<g {anim("fi", build_end - .3)}>{body}</g>')
    y = cy + R + ph / 2 + 12
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 6
    svg.label = spec.get('alt') or 'A repeating cycle: ' + ' → '.join(_txt(i) for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def compare(spec):
    """Two (or three) columns side by side; optional row labels on the left."""
    cols = [spec['a'], spec['b']] + ([spec['c']] if spec.get('c') else [])
    nc = len(cols)
    rows = spec.get('rows', [])
    labelled = bool(rows) and all(len(r) == nc + 1 for r in rows)
    lw = 86 if labelled else 0
    gap = 10
    cw = (W - 2 * PAD - lw - gap * (nc - 1) - (8 if labelled else 0)) / nc
    x0 = PAD + lw + (8 if labelled else 0)
    svg = Svg('compare', '')
    y = _eyebrow(svg, spec, 8)
    # headers
    hh = 0
    heads = []
    for k, c in enumerate(cols):
        has_icon = c.get('tone', 'bad' if k == 0 and nc == 2 else 'good' if nc == 2 else '') in ('bad', 'good', 'warn')
        hl = wrap(c['h'], cw - (44 if has_icon else 26), 13.5, True, 3)
        sl = wrap(c.get('s', ''), cw - 22, 11.5, False, 3) if c.get('s') else []
        heads.append((hl, sl))
        hh = max(hh, 16 + len(hl) * 17 + (len(sl) * 14.5 + 2 if sl else 0) + 6)
    for k, (c, (hl, sl)) in enumerate(zip(cols, heads)):
        x = x0 + k * (cw + gap)
        col = tone(c.get('tone', 'neutral' if nc > 2 else ('bad' if k == 0 else 'good')))[0]
        icon = {'bad': '✗', 'good': '✓', 'warn': '!'}.get(c.get('tone', 'bad' if k == 0 and nc == 2 else 'good' if nc == 2 else ''), '')
        g = f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(cw)}" height="{fmt(hh)}" rx="12" fill="{col}" fill-opacity=".1" stroke="{col}" stroke-width="1.5"/>'
        body, bh = lines(x + 12, y + 23, hl, 13.5, 17, 't', weight=800)
        g += body
        if sl:
            b2, _ = lines(x + 12, y + 24 + bh, sl, 11.5, 14.5, 'm')
            g += b2
        if icon:
            g += text(x + cw - 12, y + 24, icon, 15, '', 'end', 800, f' fill="{col}"')
        svg.add(f'<g {anim("fi", k * .35)}>{g}</g>')
    y += hh + 8
    n = len(rows)
    hl_css, period = spotlight_css(max(n, 1))
    svg.style(hl_css)
    build_end = .8 + n * BUILD * 2 + .4
    for i, r in enumerate(rows):
        cells = r[1:] if labelled else r
        cl = [wrap(c, cw - 16, 12.5, False) if c else [''] for c in cells]
        ll = wrap(r[0], lw - 4, 11, True) if labelled else []
        rh = max(max(len(c) for c in cl) * 16, len(ll) * 14) + 16
        d = .8 + i * BUILD * 2
        g = f'<rect x="{PAD}" y="{fmt(y - 2)}" width="{W - 2 * PAD}" height="{fmt(rh + 4)}" rx="10" class="glow hl{max(n, 1)}" style="--d:{build_end + i * period / max(n, 1):.2f}s"/>'
        if labelled:
            b, _ = lines(PAD + 4, y + 18, ll, 11, 14, 'm cap', weight=700)
            g += b
        for k, c in enumerate(cl):
            x = x0 + k * (cw + gap)
            b, _ = lines(x + 10, y + 19, c, 12.5, 16, 't')
            g += f'<g {anim("fi", d + k * .25)}>{b}</g>'
        if i < n - 1:
            g += f'<line x1="{PAD}" y1="{fmt(y + rh + 2)}" x2="{W - PAD}" y2="{fmt(y + rh + 2)}" stroke="var(--line,#1d221b)"/>'
        svg.add(f'<g>{g}</g>')
        y += rh + 4
    spec['_end'] = build_end
    y = _foot(svg, spec, y + 4)
    svg.h = y + 6
    svg.label = spec.get('alt') or ' versus '.join(c['h'] for c in cols)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def dodont(spec):
    """Do / avoid: two lists with ticks and crosses."""
    heads = spec.get('h', ['Do', 'Avoid'])
    groups = [(heads[0], spec.get('do', []), 'good', '✓'), (heads[1], spec.get('dont', []), 'bad', '✗')]
    svg = Svg('dodont', '')
    y = _eyebrow(svg, spec, 8)
    k = 0
    total = sum(len(g[1]) for g in groups)
    for gi, (h, items, tn, icon) in enumerate(groups):
        if not items:
            continue
        col = tone(tn)[0]
        svg.add(f'<g {anim("fi", k * BUILD)}>' + text(PAD, y + 13, h, 11, 'mono cap', weight=800, extra=f' fill="{col}"') + '</g>')
        y += 22
        for it in items:
            rows = wrap(it, W - 2 * PAD - 40, 13)
            rh = len(rows) * 17 + 14
            d = (k + 1) * BUILD * 1.3
            g = f'<rect x="{PAD}" y="{fmt(y)}" width="{W - 2 * PAD}" height="{fmt(rh)}" rx="10" fill="{col}" fill-opacity=".07" stroke="{col}" stroke-opacity=".35"/>'
            g += f'<circle cx="{PAD + 16}" cy="{fmt(y + 17)}" r="9" fill="{col}"/>'
            g += text(PAD + 16, y + 21.5, icon, 11.5, 'k', 'middle', 900)
            b, _ = lines(PAD + 34, y + 21.5, rows, 13, 17, 't')
            g += b
            svg.add(f'<g {anim("fi", d)}>{g}</g>')
            y += rh + 6
            k += 1
        y += 8
    spec['_end'] = total * BUILD * 1.3 + .8
    y = _foot(svg, spec, y - 6)
    svg.h = y + 6
    svg.label = spec.get('alt') or f'{heads[0]}: ' + '; '.join(spec.get('do', [])) + f'. {heads[1]}: ' + '; '.join(spec.get('dont', []))
    return svg.render()


# ---------------------------------------------------------------------------------------------
def ladder(spec):
    """A progression ladder, easiest at the bottom; a marker climbs rung by rung."""
    rungs = spec['rungs']
    n = len(rungs)
    axis = spec.get('axis', ['Easier', 'Harder'])
    svg = Svg('ladder', '')
    y = _eyebrow(svg, spec, 8)
    x = PAD + 34
    w = W - PAD - x
    rh, gap = 38, 7
    if any(_txt(r, 's') for r in rungs):
        rh = 46
    top = y + 18
    hgt = n * rh + (n - 1) * gap
    # axis arrow
    svg.add(f'<path d="M{PAD + 10} {fmt(top + hgt)} V{fmt(top + 6)}" pathLength="1" {anim("lnA dr", 0, "animation-duration:" + fmt(n * .5) + "s")}/>')
    svg.add(f'<g {anim("fi", n * .5)}>' + arrow_head(PAD + 10, top + 2, -90, 8, 'ahA') + '</g>')
    svg.add(text(PAD + 4, top + hgt + 18, axis[0], 10, 'm mono cap', weight=700))
    svg.add(f'<g {anim("fi", n * .5)}>' + text(W - PAD, top - 7, axis[1] + ' ↑', 10, 'a mono cap', 'end', 700) + '</g>')
    # rungs: index 0 at the bottom
    pos = []
    for i, r in enumerate(rungs):
        ry = top + (n - 1 - i) * (rh + gap)
        pos.append(ry)
        d = i * BUILD * 1.4
        g = rect(x, ry, w, rh, 10, 'box')
        hs = fit_size(_txt(r), w - 60, 13.5, True, 11)
        g += text(x + 14, ry + (rh / 2 + 5 if not _txt(r, 's') else 19), _txt(r), hs, 't', weight=700)
        if _txt(r, 's'):
            g += text(x + 14, ry + 35, _txt(r, 's'), fit_size(_txt(r, 's'), w - 60, 11.5, False, 9.5), 'm')
        g += text(x + w - 12, ry + rh / 2 + 4, f'{i + 1}', 11, 'm mono', 'end', 700)
        svg.add(f'<g {anim("fi", d)}>{g}</g>')
    # climbing marker: a glowing outline that steps up the ladder
    build_end = n * BUILD * 1.4 + .4
    step = 2.0
    dur = n * step + 1.5
    kf = []
    for i in range(n):
        p0 = i * step / dur * 100
        p1 = (i * step + step * .8) / dur * 100
        dy = pos[i] - pos[0]
        kf.append(f'{p0:.1f}%{{transform:translateY({fmt(dy)}px)}}{p1:.1f}%{{transform:translateY({fmt(dy)}px)}}')
    kf.append(f'100%{{transform:translateY({fmt(pos[-1] - pos[0])}px)}}')
    svg.style(f'@keyframes fvClimb{n}{{{"".join(kf)}}}.fv .climb{n}{{animation:fvClimb{n} {dur:.1f}s cubic-bezier(.5,0,.3,1) {build_end:.1f}s infinite both}}')
    svg.add(f'<g class="climb{n}"><rect x="{x}" y="{fmt(pos[0])}" width="{fmt(w)}" height="{rh}" rx="10" class="glow"/>'
            f'<circle cx="{PAD + 10}" cy="{fmt(pos[0] + rh / 2)}" r="5" fill="var(--lime,#c8ff2e)"/></g>')
    y = top + hgt + 26
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or f'Progression from {axis[0].lower()} to {axis[1].lower()}: ' + ' → '.join(_txt(r) for r in rungs)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def pyramid(spec):
    """Layers from the base up; the base is built first."""
    levels = spec['levels']
    n = len(levels)
    svg = Svg('pyramid', '')
    y = _eyebrow(svg, spec, 8)
    lh = 44 if any(_txt(l, 's') for l in levels) else 38
    gap = 5
    hgt = n * lh + (n - 1) * gap
    base_w, top_w = W - 2 * PAD, 120
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 1.5 + .5
    for i, lv in enumerate(levels):  # 0 = base
        ly = y + (n - 1 - i) * (lh + gap)
        wb = base_w - (base_w - top_w) * (i / n)
        wt = base_w - (base_w - top_w) * ((i + 1) / n)
        cx = W / 2
        pts = f'{fmt(cx - wb / 2)},{fmt(ly + lh)} {fmt(cx + wb / 2)},{fmt(ly + lh)} {fmt(cx + wt / 2)},{fmt(ly)} {fmt(cx - wt / 2)},{fmt(ly)}'
        col = PALETTE[0]
        op = .1 + .07 * i
        d = i * BUILD * 1.5
        g = f'<polygon points="{pts}" fill="{col}" fill-opacity="{op:.2f}" stroke="{col}" stroke-opacity=".55"/>'
        g += f'<polygon points="{pts}" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
        hs = fit_size(_txt(lv), wt - 10, 13.5, True, 10)
        g += text(cx, ly + (lh / 2 + 5 if not _txt(lv, 's') else 19), _txt(lv), hs, 't', 'middle', 800)
        if _txt(lv, 's'):
            g += text(cx, ly + 35, _txt(lv, 's'), fit_size(_txt(lv, 's'), wt - 6, 11, False, 8.5), 'm', 'middle')
        svg.add(f'<g {anim("fi", d)}>{g}</g>')
    y += hgt + 10
    if spec.get('base_label') or spec.get('top_label'):
        svg.add(text(PAD, y + 8, spec.get('base_label', ''), 10, 'm mono cap', weight=700))
        svg.add(text(W - PAD, y + 8, spec.get('top_label', ''), 10, 'm mono cap', 'end', 700))
        y += 16
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 6
    svg.label = spec.get('alt') or 'Pyramid from the base up: ' + ', '.join(_txt(l) for l in levels)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def bars(spec):
    """Horizontal bars that grow to their values. v may be a number or a [low, high] range."""
    items = spec['items']
    n = len(items)
    svg = Svg('bars', '')
    y = _eyebrow(svg, spec, 8)
    mx = spec.get('max') or max((i['v'][1] if isinstance(i['v'], list) else i['v']) for i in items) or 1
    bw = W - 2 * PAD
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 1.6 + .9
    for i, it in enumerate(items):
        d = i * BUILD * 1.6
        v = it['v']
        lo, hi = (v if isinstance(v, list) else [0, v])
        col = tone(it.get('tone'))[0] if it.get('tone') else PALETTE[i % len(PALETTE)] if spec.get('colors') else tone('accent')[0]
        val = it.get('vt') or (f'{fmt(lo)}–{fmt(hi)}' if isinstance(v, list) else fmt(hi)) + (f' {it["u"]}' if it.get('u') else '')
        lab = wrap(it['l'], bw - text_width(val, 12.5, True) - 16, 13, True, 2)
        lh = len(lab) * 16
        g = f'<rect x="{PAD - 6}" y="{fmt(y - 4)}" width="{bw + 12}" height="{fmt(lh + 34)}" rx="10" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
        b, _ = lines(PAD, y + 12, lab, 13, 16, 't', weight=700)
        g += b
        g += text(W - PAD, y + 12, val, 12.5, 'a mono', 'end', 700)
        by = y + lh + 4
        g += rect(PAD, by, bw, 12, 6, 'field')
        x1 = PAD + bw * lo / mx
        x2 = PAD + bw * hi / mx
        bar = f'<rect x="{fmt(x1)}" y="{fmt(by)}" width="{fmt(max(x2 - x1, 3))}" height="12" rx="6" fill="{col}" {anim("gx", d + .2)}/>'
        svg.add(f'<g {anim("fi", d)}>{g}</g>{bar}')
        if it.get('note'):
            svg.add(f'<g {anim("fi", d + .5)}>' + text(PAD, by + 26, it['note'], 11, 'm') + '</g>')
            y += 14
        y += lh + 30
    if spec.get('axis'):
        svg.add(text(PAD, y + 6, spec['axis'][0], 10, 'm mono cap', weight=700))
        svg.add(text(W - PAD, y + 6, spec['axis'][1], 10, 'm mono cap', 'end', 700))
        y += 14
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 6
    svg.label = spec.get('alt') or '; '.join(f'{i["l"]}: {i.get("vt") or i["v"]}{(" " + i["u"]) if i.get("u") else ""}' for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def donut(spec):
    """Parts of a whole: a ring drawn segment by segment, with a legend."""
    items = spec['items']
    n = len(items)
    total = sum(i['v'] for i in items)
    svg = Svg('donut', '')
    y = _eyebrow(svg, spec, 8)
    r, sw = 66, 24
    cx, cy = PAD + r + sw / 2, y + r + sw / 2 + 4
    a = -90.0
    for i, it in enumerate(items):
        frac = it['v'] / total
        a2 = a + frac * 360
        col = tone(it['tone'])[0] if it.get('tone') else PALETTE[i % len(PALETTE)]
        g1, g2 = math.radians(a + .8), math.radians(a2 - .8)
        x1, y1 = cx + r * math.cos(g1), cy + r * math.sin(g1)
        x2, y2 = cx + r * math.cos(g2), cy + r * math.sin(g2)
        large = 1 if (a2 - a) > 180 else 0
        d = i * BUILD * 2
        svg.add(f'<path d="M{fmt(x1)} {fmt(y1)} A{r} {r} 0 {large} 1 {fmt(x2)} {fmt(y2)}" pathLength="1" fill="none" '
                f'stroke="{col}" stroke-width="{sw}" {anim("dr", d, "animation-duration:" + fmt(max(.5, frac * 2.2)) + "s")}/>')
        a = a2
    c = spec.get('center')
    if c:
        cl = c if isinstance(c, list) else [c]
        body, _ = lines(cx, cy + 5 - (len(cl) - 1) * 8, cl, 14 if len(cl) == 1 else 12.5, 16, 't', 'middle', 800)
        svg.add(f'<g {anim("fi", n * BUILD * 2)}>{body}</g>')
    # legend
    lx = cx + r + sw / 2 + 18
    lwid = W - PAD - lx
    ly = y + 6
    leg = []
    for it in items:
        lab = wrap(it['l'], lwid - 22, 12.5, True, 2)
        sub = wrap(it.get('s', ''), lwid - 22, 11, False, 2) if it.get('s') else []
        leg.append((lab, sub, len(lab) * 15.5 + len(sub) * 13.5 + 10))
    tot_h = sum(h for _, _, h in leg)
    ly = max(ly, cy - tot_h / 2)
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 2 + .8
    for i, (it, (lab, sub, h)) in enumerate(zip(items, leg)):
        col = tone(it['tone'])[0] if it.get('tone') else PALETTE[i % len(PALETTE)]
        pct = it.get('vt') or f'{round(it["v"] / total * 100)}%'
        g = f'<rect x="{fmt(lx - 6)}" y="{fmt(ly - 3)}" width="{fmt(lwid + 6)}" height="{fmt(h)}" rx="8" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
        g += f'<rect x="{fmt(lx)}" y="{fmt(ly + 3)}" width="12" height="12" rx="3" fill="{col}"/>'
        b, bh = lines(lx + 20, ly + 13, lab, 12.5, 15.5, 't', weight=700)
        g += b
        g += text(W - PAD, ly + 13, pct, 12, 'a mono', 'end', 700)
        if sub:
            b2, _ = lines(lx + 20, ly + 13 + bh - 1, sub, 11, 13.5, 'm')
            g += b2
        svg.add(f'<g {anim("fi", i * BUILD * 2)}>{g}</g>')
        ly += h
    y = max(cy + r + sw / 2 + 10, ly + 6)
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 6
    svg.label = spec.get('alt') or 'Parts of the whole: ' + '; '.join(f'{i["l"]} {i.get("vt") or str(round(i["v"] / total * 100)) + "%"}' for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def curve(spec):
    """A chart of one to three lines drawn over time; points in 0–100 coordinates."""
    series = spec['series']
    svg = Svg('curve', '')
    y = _eyebrow(svg, spec, 8)
    H = spec.get('h', 190)
    x0, x1 = PAD + 22, W - PAD - 4
    y0, y1 = y + 8, y + H
    X = lambda v: x0 + (x1 - x0) * v / 100
    Y = lambda v: y1 - (y1 - y0) * v / 100
    for b in spec.get('bands', []):
        col = tone(b.get('tone', 'accent'))[0]
        svg.add(f'<g {anim("fi", .2)}><rect x="{fmt(x0)}" y="{fmt(Y(b["y1"]))}" width="{fmt(x1 - x0)}" height="{fmt(Y(b["y0"]) - Y(b["y1"]))}" fill="{col}" fill-opacity=".09"/>'
                + text(x1 - 6, Y(b['y1']) + 13, b['l'], 10.5, 'm mono cap', 'end', 700) + '</g>')
    for vl in spec.get('vlines', []):
        svg.add(f'<g {anim("fi", .3)}><line x1="{fmt(X(vl["x"]))}" y1="{fmt(y0)}" x2="{fmt(X(vl["x"]))}" y2="{fmt(y1)}" stroke="var(--line-2,#2b3228)" stroke-dasharray="4 4"/>'
                + text(X(vl['x']) + 4, y0 + 10, vl.get('l', ''), 10, 'm mono cap', weight=700) + '</g>')
    svg.add(f'<path d="M{fmt(x0)} {fmt(y0)} V{fmt(y1)} H{fmt(x1)}" class="ln"/>')
    ax = spec.get('x', 'TIME →')
    svg.add(text(x1, y1 + 16, ax, 10, 'm mono cap', 'end', 700))
    svg.add(f'<text x="{fmt(x0 - 9)}" y="{fmt(y0 + 4)}" class="m mono cap" font-size="10" font-weight="700" text-anchor="end" transform="rotate(-90 {fmt(x0 - 9)} {fmt(y0 + 4)})">{esc(spec.get("y", "RESULT"))}</text>')
    t = .5
    for k, s in enumerate(series):
        pts = [(X(px), Y(py)) for px, py in s['pts']]
        col = tone(s['tone'])[0] if s.get('tone') else PALETTE[k % len(PALETTE)]
        dur = s.get('dur', 1.8)
        dash = ' stroke-dasharray="1 0"' if not s.get('dashed') else ''
        path = smooth_path(pts) if not s.get('sharp') else 'M' + ' L'.join(f'{fmt(a)} {fmt(b)}' for a, b in pts)
        svg.add(f'<path d="{path}" pathLength="1" fill="none" stroke="{col}" stroke-width="{s.get("w", 2.6)}" stroke-linecap="round" stroke-linejoin="round"{dash} '
                f'{anim("dr", t, "animation-duration:" + fmt(dur) + "s")}/>')
        if s.get('dashed'):
            svg.add(f'<path d="{path}" fill="none" stroke="var(--panel,#0e110d)" stroke-width="{s.get("w", 2.6) + 1}" stroke-dasharray="5 6" {anim("fi", t + dur)}/>')
        if s.get('label'):
            at = s.get('at', len(pts) - 1)
            lx, ly = pts[at]
            anchor = 'end' if lx > W * .62 else 'start'
            dx = -6 if anchor == 'end' else 8
            dy = s.get('dy', -10)
            rows = wrap(s['label'], 150, 12, True, 2)
            b, _ = lines(lx + dx, ly + dy - (len(rows) - 1) * 14, rows, 12, 14, '', anchor, 700)
            svg.add(f'<g {anim("fi", t + dur * .8)} fill="{col}">{b}</g>')
        if s.get('trace'):
            svg.add(f'<circle r="5" fill="{col}"><animateMotion dur="{dur * 2:.1f}s" begin="{t + dur:.1f}s" repeatCount="indefinite" path="{path}"/></circle>')
        t += dur * .9
    for j, nt in enumerate(spec.get('notes', [])):
        px, py = X(nt['x']), Y(nt['y'])
        col = tone(nt.get('tone', 'accent'))[0]
        anchor = 'end' if px > W * .62 else 'start'
        dx = -9 if anchor == 'end' else 9
        rows = wrap(nt['l'], 140, 11.5, False, 3)
        b, _ = lines(px + dx, py + nt.get('dy', 4), rows, 11.5, 13.5, 't', anchor)
        svg.add(f'<g {anim("pop", t + j * .4)}><circle cx="{fmt(px)}" cy="{fmt(py)}" r="5" fill="{col}"/></g><g {anim("fi", t + j * .4 + .15)}>{b}</g>')
    y = y1 + 26
    spec['_end'] = t + .6
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or 'Chart: ' + '; '.join(s.get('label', '') for s in series)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def spectrum(spec):
    """A scale from low to high with zones; a marker moves to the zones in order."""
    zones = spec['zones']
    n = len(zones)
    svg = Svg('spectrum', '')
    y = _eyebrow(svg, spec, 8)
    ends = spec.get('ends', ['', ''])
    if n <= 4 and not spec.get('vertical'):
        bw = W - 2 * PAD
        zw = bw / n
        ty = y + 30
        svg.add(text(PAD, y + 12, ends[0], 10, 'm mono cap', weight=700))
        svg.add(text(W - PAD, y + 12, ends[1], 10, 'm mono cap', 'end', 700))
        for i, z in enumerate(zones):
            col = tone(z['tone'])[0] if z.get('tone') else 'var(--lime,#c8ff2e)'
            op = (.25 + .6 * i / max(n - 1, 1)) if not z.get('tone') else .8
            d = i * BUILD * 1.5
            x = PAD + i * zw
            g = f'<rect x="{fmt(x + 1)}" y="{fmt(ty)}" width="{fmt(zw - 2)}" height="14" rx="4" fill="{col}" fill-opacity="{op:.2f}"/>'
            hl = wrap(_txt(z, 'l'), zw - 8, 13, True, 2)
            b, bh = lines(x + zw / 2, ty + 34, hl, 13, 16, 't', 'middle', 800)
            g += b
            if z.get('s'):
                sl = wrap(z['s'], zw - 8, 11.5, False, 5)
                b2, _ = lines(x + zw / 2, ty + 34 + bh + 1, sl, 11.5, 14, 'm', 'middle')
                g += b2
            svg.add(f'<g {anim("fi", d)}>{g}</g>')
        stops = spec.get('stops', list(range(n)))
        dur = len(stops) * 1.8
        kf = ''.join(f'{(k * 1.8) / dur * 100:.1f}%,{((k * 1.8) + 1.4) / dur * 100:.1f}%{{transform:translateX({fmt(PAD + s * zw + zw / 2 - PAD)}px)}}' for k, s in enumerate(stops))
        kf += f'100%{{transform:translateX({fmt(PAD + stops[0] * zw + zw / 2 - PAD)}px)}}'
        svg.style(f'@keyframes fvMk{n}{len(stops)}{{{kf}}}.fv .mk{n}{len(stops)}{{animation:fvMk{n}{len(stops)} {dur:.1f}s cubic-bezier(.5,0,.3,1) {n * BUILD * 1.5 + .4:.1f}s infinite both}}')
        svg.add(f'<g class="mk{n}{len(stops)}">' + arrow_head(PAD, ty - 2, 90, 9, 'ahA') + '</g>')
        tall = max(len(wrap(_txt(z, 'l'), zw - 8, 13, True, 2)) * 16 + (len(wrap(z.get('s', ''), zw - 8, 11.5, False, 5)) * 14 if z.get('s') else 0) for z in zones)
        y = ty + 34 + tall + 6
    else:
        # vertical scale: low at the bottom
        rh = 36 if not any(z.get('s') for z in zones) else 44
        top = y + (14 if ends[1] else 0)
        if ends[1]:
            svg.add(text(PAD, y + 10, ends[1] + ' ↑', 10, 'a mono cap', weight=700))
        for i, z in enumerate(zones):
            ry = top + (n - 1 - i) * rh
            col = tone(z['tone'])[0] if z.get('tone') else 'var(--lime,#c8ff2e)'
            op = (.2 + .7 * i / max(n - 1, 1)) if not z.get('tone') else .85
            d = i * BUILD * 1.2
            g = f'<rect x="{PAD}" y="{fmt(ry + 2)}" width="10" height="{rh - 4}" rx="3" fill="{col}" fill-opacity="{op:.2f}"/>'
            tag = z.get('v', '')
            if tag:
                g += text(PAD + 22, ry + rh / 2 + 5, tag, 12.5, 'a mono', weight=700)
            tx = PAD + 22 + (text_width(max((zz.get('v', '') for zz in zones), key=len), 12.5, True) + 12 if any(zz.get('v') for zz in zones) else 0)
            g += text(tx, ry + (rh / 2 + 5 if not z.get('s') else 18), _txt(z, 'l'), fit_size(_txt(z, 'l'), W - PAD - tx, 13, True, 10), 't', weight=700)
            if z.get('s'):
                g += text(tx, ry + 34, z['s'], fit_size(z['s'], W - PAD - tx, 11.5, False, 9), 'm')
            svg.add(f'<g {anim("fi", d)}>{g}</g>')
        if ends[0]:
            svg.add(text(PAD, top + n * rh + 14, ends[0], 10, 'm mono cap', weight=700))
        hl_css, period = spotlight_css(n)
        svg.style(hl_css)
        be = n * BUILD * 1.2 + .5
        for i in range(n):
            ry = top + (n - 1 - i) * rh
            svg.add(f'<rect x="{PAD - 4}" y="{fmt(ry)}" width="{W - 2 * PAD + 8}" height="{rh}" rx="8" class="glow hl{n}" style="--d:{be + i * period / n:.2f}s"/>')
        y = top + n * rh + (22 if ends[0] else 8)
    spec['_end'] = n * BUILD * 1.5 + .6
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or 'Scale: ' + ' → '.join(_txt(z, 'l') for z in zones)
    return svg.render()


# ---------------------------------------------------------------------------------------------
KIND = {'work': 'var(--lime,#c8ff2e)', 'hard': 'var(--danger,#ff5a5f)', 'rest': 'var(--line-2,#2b3228)',
        'easy': 'var(--info,#5ce1e6)', 'warm': 'var(--warn,#ffc53d)', 'cool': 'var(--info,#5ce1e6)',
        'mid': 'var(--acc2,#7aa7ff)', 'off': 'var(--line,#1d221b)'}


def _legend(svg, items, y, op):
    """Colour key that wraps onto more lines when it doesn't fit. Returns the next y."""
    x = PAD
    for k, lab in items:
        w = 15 + text_width(lab, 11) + 14
        if x > PAD and x + w - 14 > W - PAD:
            x, y = PAD, y + 17
        svg.add(f'<rect x="{fmt(x)}" y="{fmt(y)}" width="10" height="10" rx="2" fill="{KIND.get(k, KIND["work"])}" fill-opacity="{op}"/>' + text(x + 15, y + 9, lab, 11, 'm'))
        x += w
    return y + 18


def timeline(spec):
    """Blocks of work and rest across time, with a play-head sweeping through. One or more rows."""
    rows = spec.get('rows') or [{'h': spec.get('h', ''), 'blocks': spec['blocks'], 'note': spec.get('note')}]
    svg = Svg('timeline', '')
    y = _eyebrow(svg, spec, 8)
    longest = max(sum(b['d'] for b in r['blocks']) for r in rows)
    bw = W - 2 * PAD
    for ri, r in enumerate(rows):
        if r.get('h'):
            svg.add(f'<g {anim("fi", ri * .5)}>' + text(PAD, y + 12, r['h'], 12.5, 't', weight=800)
                    + (text(W - PAD, y + 12, r.get('total', ''), 11, 'a mono', 'end', 700) if r.get('total') else '') + '</g>')
            y += 20
        x = PAD
        ty = y
        labels_below = []
        for bi, b in enumerate(r['blocks']):
            w = bw * b['d'] / longest
            col = KIND.get(b.get('k', 'work'), KIND['work'])
            d = ri * .5 + bi * .12
            svg.add(f'<rect x="{fmt(x + .75)}" y="{fmt(ty)}" width="{fmt(max(w - 1.5, 1.5))}" height="26" rx="5" fill="{col}" fill-opacity="{.9 if b.get("k", "work") != "rest" else 1}" {anim("gx", d)}/>')
            lab = b.get('l', '')
            if lab:
                if text_width(lab, 10.5, True) < w - 6:
                    tc = 'k' if b.get('k', 'work') in ('work', 'warm', 'easy', 'cool', 'mid') else 't'
                    svg.add(f'<g {anim("fi", d + .3)}>' + text(x + w / 2, ty + 17, lab, 10.5, tc, 'middle', 700) + '</g>')
                else:
                    labels_below.append((x + w / 2, lab, d))
            x += w
        y = ty + 26
        if 0 < len(labels_below) <= 4:  # more than that would crowd: the legend explains the colours
            for k, (lx, lab, d) in enumerate(labels_below):
                svg.add(f'<g {anim("fi", d + .3)}>' + text(min(max(lx, PAD + 20), W - PAD - 20), y + 14 + (k % 2) * 12, lab, 10, 'm', 'middle', 600) + '</g>')
            y += 14 + (12 if len(labels_below) > 1 else 0)
        if r.get('note'):
            rows_ = wrap(r['note'], bw, 11.5)
            b, hh = lines(PAD, y + 16, rows_, 11.5, 14, 'm')
            svg.add(f'<g {anim("fi", ri * .5 + .6)}>{b}</g>')
            y += hh + 4
        # play-head across this row (seconds per unit scaled so a row sweeps in ~6 s)
        tot = sum(b['d'] for b in r['blocks'])
        sweep = max(4.0, min(9.0, 6.0 * tot / longest))
        svg.add(f'<line x1="{PAD}" y1="{fmt(ty - 4)}" x2="{PAD}" y2="{fmt(ty + 30)}" stroke="var(--bone,#f2f5ee)" stroke-width="2">'
                f'<animate attributeName="x1" values="{PAD};{fmt(PAD + bw * tot / longest)}" dur="{sweep:.1f}s" begin="{1.2 + ri * .5:.1f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="x2" values="{PAD};{fmt(PAD + bw * tot / longest)}" dur="{sweep:.1f}s" begin="{1.2 + ri * .5:.1f}s" repeatCount="indefinite"/></line>')
        y += 16
    if spec.get('legend'):
        y = _legend(svg, spec['legend'], y, 1)
    spec['_end'] = 1.5
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or '; '.join((r.get('h', '') + ': ' + ', '.join(f'{b.get("l", "")} {b["d"]}' for b in r['blocks'])) for r in rows)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def hub(spec):
    """One idea in the middle; the factors around it in two columns, each joined to the centre."""
    items = spec['items']
    n = len(items)
    svg = Svg('hub', '')
    y = _eyebrow(svg, spec, 8)
    left = items[: (n + 1) // 2]
    right = items[(n + 1) // 2:]
    cw = 108
    cells = {}
    for side, group in (('l', left), ('r', right)):
        for it in group:
            hl = wrap(_txt(it), cw - 16, 12.5, True, 2)
            sl = wrap(_txt(it, 's'), cw - 16, 11, False, 3) if _txt(it, 's') else []
            cells[id(it)] = (hl, sl, 12 + len(hl) * 15 + (len(sl) * 13 + 2 if sl else 0) + 6)
    colh = lambda g: sum(cells[id(i)][2] for i in g) + 8 * (len(g) - 1)
    H = max(colh(left), colh(right) if right else 0, 110)
    cx, cy = W / 2, y + H / 2
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 1.5 + .7
    order = 0
    for side, group in (('l', left), ('r', right)):
        gy = y + (H - colh(group)) / 2 if group else y
        for it in group:
            hl, sl, h = cells[id(it)]
            x = PAD if side == 'l' else W - PAD - cw
            d = .5 + order * BUILD * 1.5
            ex = x + cw if side == 'l' else x
            g = f'<path d="M{fmt(ex)} {fmt(gy + h / 2)} L{fmt(cx + (-40 if side == "l" else 40))} {fmt(cy)}" pathLength="1" {anim("lnS dr", d)}/>'
            g2 = rect(x, gy, cw, h, 10, 'box')
            g2 += f'<rect x="{fmt(x)}" y="{fmt(gy)}" width="{cw}" height="{fmt(h)}" rx="10" class="glow hl{n}" style="--d:{build_end + order * period / n:.2f}s"/>'
            b, bh = lines(x + 9, gy + 19, hl, 12.5, 15, 't', weight=700)
            g2 += b
            if sl:
                b2, _ = lines(x + 9, gy + 19 + bh + 1, sl, 11, 13, 'm')
                g2 += b2
            svg.add(g, f'<g {anim("fi", d)}>{g2}</g>')
            gy += h + 8
            order += 1
    c = spec.get('center', '')
    cl = c if isinstance(c, list) else wrap(c, 70, 12.5, True, 3)
    cs = min(fit_size(r, 70, 13, True, 8.5) for r in cl)
    svg.add(f'<g {anim("pop", 0)}><circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="40" fill="var(--lime,#c8ff2e)" fill-opacity=".14" stroke="var(--lime,#c8ff2e)" stroke-width="1.5"/>'
            + lines(cx, cy + cs * .38 - (len(cl) - 1) * cs * .58, cl, cs, cs * 1.16, 'a', 'middle', 800)[0] + '</g>')
    y += H + 10
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or f'{" ".join(cl)}: ' + '; '.join(_txt(i) for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def cards(spec):
    """A grid of small cards (terms, categories, options) that pop in one by one."""
    items = spec['items']
    n = len(items)
    cols = spec.get('cols') or (1 if any(len(_txt(i, 's')) > 90 for i in items) else 2)
    gap = 10
    cw = (W - 2 * PAD - gap * (cols - 1)) / cols
    svg = Svg('cards', '')
    y = _eyebrow(svg, spec, 8)
    hl_css, period = spotlight_css(n)
    svg.style(hl_css)
    build_end = n * BUILD * 1.4 + .7
    for r0 in range(0, n, cols):
        row = items[r0:r0 + cols]
        laid = []
        for it in row:
            hl = wrap(_txt(it), cw - 24, 14, True, 2)
            sl = wrap(_txt(it, 's'), cw - 24, 12, False) if _txt(it, 's') else []
            laid.append((hl, sl))
        rh = max(16 + len(h) * 17.5 + (len(s) * 15 + 4 if s else 0) + 10 for h, s in laid)
        for k, (it, (hl, sl)) in enumerate(zip(row, laid)):
            i = r0 + k
            x = PAD + k * (cw + gap)
            col = tone(it.get('tone'))[0] if isinstance(it, dict) and it.get('tone') else 'var(--lime,#c8ff2e)'
            d = i * BUILD * 1.4
            g = rect(x, y, cw, rh, 12, 'box')
            g += f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(cw)}" height="{fmt(rh)}" rx="12" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
            g += f'<rect x="{fmt(x)}" y="{fmt(y + 12)}" width="3" height="{fmt(len(hl) * 17.5)}" rx="1.5" fill="{col}"/>'
            b, bh = lines(x + 12, y + 25, hl, 14, 17.5, 't', weight=800)
            g += b
            if sl:
                b2, _ = lines(x + 12, y + 25 + bh + 2, sl, 12, 15, 'm')
                g += b2
            svg.add(f'<g {anim("pop", d)}>{g}</g>')
        y += rh + gap
    spec['_end'] = build_end
    y = _foot(svg, spec, y - gap + 6)
    svg.h = y + 6
    svg.label = spec.get('alt') or '; '.join(_txt(i) + (f': {_txt(i, "s")}' if _txt(i, 's') else '') for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def checklist(spec):
    """Items that get ticked (or crossed, or flagged) one after another."""
    items = spec['items']
    mode = spec.get('mode', 'tick')
    col = {'tick': tone('good')[0], 'cross': tone('bad')[0], 'flag': tone('warn')[0], 'num': tone('accent')[0]}[mode]
    svg = Svg('checklist', '')
    y = _eyebrow(svg, spec, 8)
    tx = PAD + 34
    tw = W - PAD - tx - 6
    for i, it in enumerate(items):
        hl = wrap(_txt(it), tw, 13.5, True)
        sl = wrap(_txt(it, 's'), tw, 12) if _txt(it, 's') else []
        h = 14 + len(hl) * 17 + (len(sl) * 15 + 2 if sl else 0) + 6
        d = .3 + i * BUILD * 2
        g = rect(PAD, y, W - 2 * PAD, h, 10, 'box')
        bx, by = PAD + 9, y + 11
        g += f'<rect x="{bx}" y="{fmt(by)}" width="17" height="17" rx="5" fill="none" stroke="{col}" stroke-width="1.6"/>'
        b, bh = lines(tx, y + 25, hl, 13.5, 17, 't', weight=700)
        g += b
        if sl:
            b2, _ = lines(tx, y + 25 + bh + 1, sl, 12, 15, 'm')
            g += b2
        svg.add(f'<g {anim("fi", d)}>{g}</g>')
        mk = {'tick': f'M{bx + 4} {fmt(by + 9)} l3.5 3.5 l6 -7', 'cross': f'M{bx + 4.5} {fmt(by + 4.5)} l8 8 M{bx + 12.5} {fmt(by + 4.5)} l-8 8'}.get(mode)
        if mk:
            svg.add(f'<path d="{mk}" pathLength="1" fill="none" stroke="{col}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" {anim("dr", d + .45, "animation-duration:.4s")}/>')
        else:
            sym = '!' if mode == 'flag' else str(i + 1)
            svg.add(f'<g {anim("pop", d + .45)}>' + text(bx + 8.5, by + 13, sym, 11.5, '', 'middle', 900, f' fill="{col}"') + '</g>')
        y += h + 6
    spec['_end'] = .3 + len(items) * BUILD * 2 + .5
    y = _foot(svg, spec, y - 2)
    svg.h = y + 4
    svg.label = spec.get('alt') or '; '.join(_txt(i) for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def formula(spec):
    """Terms joined by operators, building to a result; optional worked example underneath."""
    terms = spec['terms']
    svg = Svg('formula', '')
    y = _eyebrow(svg, spec, 8)
    # measure
    laid = []
    for t in terms:
        if isinstance(t, str) and t in OPS:
            laid.append(('op', t, text_width(t, 18, True) + 10, 0))
        else:
            h, s = _txt(t), _txt(t, 's')
            w = max(text_width(h, 14, True), text_width(s, 11) if s else 0) + 22
            w = min(max(w, 62), W - 2 * PAD)
            sl = wrap(s, w - 14, 11, False, 3) if s else []
            laid.append(('box', t, w, 28 + len(sl) * 13.5 + (4 if sl else 0)))
    # flow into lines
    rows, cur, cw = [], [], 0
    for item in laid:
        if cur and cw + item[2] + 6 > W - 2 * PAD:
            rows.append(cur)
            cur, cw = [], 0
        cur.append(item)
        cw += item[2] + 6
    rows.append(cur)
    k = 0
    eq = False
    for row in rows:
        rh = max((it[3] for it in row if it[0] == 'box'), default=30)
        tw = sum(it[2] for it in row) + 6 * (len(row) - 1)
        x = (W - tw) / 2
        for kind, t, w, h in row:
            d = k * BUILD * 1.4
            if kind == 'op':
                if t == '=':
                    eq = True
                svg.add(f'<g {anim("pop", d)}>' + text(x + w / 2, y + rh / 2 + 6, t, 18, 'a', 'middle', 800) + '</g>')
            else:
                res = eq or (isinstance(t, dict) and t.get('result'))
                g = (f'<rect x="{fmt(x)}" y="{fmt(y + (rh - h) / 2)}" width="{fmt(w)}" height="{fmt(h)}" rx="10" class="{"glow" if res else "box"}"/>')
                g += text(x + w / 2, y + (rh - h) / 2 + 19, _txt(t), fit_size(_txt(t), w - 10, 14, True, 10), 'a' if res else 't', 'middle', 800)
                if _txt(t, 's'):
                    sl = wrap(_txt(t, 's'), w - 14, 11, False, 3)
                    b, _ = lines(x + w / 2, y + (rh - h) / 2 + 34, sl, 11, 13.5, 'm', 'middle')
                    g += b
                svg.add(f'<g {anim("pop", d)}>{g}</g>')
            x += w + 6
            k += 1
        y += rh + 10
    ex = spec.get('example')
    if ex:
        d0 = k * BUILD * 1.4 + .3
        if ex.get('h'):
            svg.add(f'<g {anim("fi", d0)}>' + text(PAD, y + 14, ex['h'], 10.5, 'a mono cap', weight=700) + '</g>')
            y += 22
        for j, (lab, val) in enumerate(ex['rows']):
            last = j == len(ex['rows']) - 1 and ex.get('total', True)
            g = ''
            if last:
                g += f'<line x1="{PAD}" y1="{fmt(y - 2)}" x2="{W - PAD}" y2="{fmt(y - 2)}" stroke="var(--line-2,#2b3228)"/>'
            fits = ex.get('total', True) and text_width(lab, 12.5, last) + text_width(val, 12.5, True) * 1.15 + 16 <= W - 2 * PAD
            if fits:
                g += text(PAD, y + 15, lab, 12.5, 't' if not last else 'a', weight=700 if last else None)
                g += text(W - PAD, y + 15, val, 12.5, 'a mono' if last else 't mono', 'end', 700)
                y += 22
            else:  # value on its own line under the label
                ll = wrap(lab, W - 2 * PAD, 12.5, True)
                b, bh = lines(PAD, y + 15, ll, 12.5, 15.5, 't', weight=700)
                vl = wrap(val, W - 2 * PAD - 14, 12, False)
                b2, vh = lines(PAD + 14, y + 15 + bh, vl, 12, 15, 'a')
                g += b + f'<path d="M{PAD + 3} {fmt(y + 8 + bh)} v{fmt(vh - 4)}" class="lnS"/>' + b2
                y += bh + vh + 10
            svg.add(f'<g {anim("fi", d0 + .3 + j * .35)}>{g}</g>')
        k += len(ex['rows']) + 2
    spec['_end'] = k * BUILD * 1.4 + .4
    y = _foot(svg, spec, y)
    svg.h = y + 6
    svg.label = spec.get('alt') or ' '.join(t if isinstance(t, str) else _txt(t) for t in terms)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def grid(spec):
    """A table that fills in row by row: a weekly plan, a comparison matrix, a session layout."""
    cols = spec['cols']
    rows = spec['rows']
    nc = len(cols)
    has_lab = any(r.get('h') for r in rows)
    lw = spec.get('lw', 70) if has_lab else 0
    gap = 4
    cw = (W - 2 * PAD - lw - gap * nc) / nc
    svg = Svg('grid', '')
    y = _eyebrow(svg, spec, 8)
    for k, c in enumerate(cols):
        x = PAD + lw + gap + k * (cw + gap) if has_lab else PAD + k * (cw + gap)
        svg.add(text(x + cw / 2, y + 12, c, fit_size(c, cw - 2, 10.5, True, 8), 'm mono cap', 'middle', 700))
    y += 20
    for i, r in enumerate(rows):
        cells = r['cells']
        laid = []
        for c in cells:
            lab = c if isinstance(c, str) else c.get('l', '')
            laid.append(wrap(lab, cw - 8, 11, True, 4))
        hl = wrap(r.get('h', ''), lw - 6, 11, True, 3) if has_lab else []
        rh = max(max(len(l) for l in laid) * 13.5 + 14, len(hl) * 13.5 + 10, 32)
        d = i * BUILD * 1.8
        if has_lab:
            b, _ = lines(PAD, y + rh / 2 + 4 - (len(hl) - 1) * 6.75, hl, 11, 13.5, 't', weight=800)
            svg.add(f'<g {anim("fi", d)}>{b}</g>')
        for k, (c, lab) in enumerate(zip(cells, laid)):
            x = PAD + lw + gap + k * (cw + gap) if has_lab else PAD + k * (cw + gap)
            kind = 'off' if not lab[0] else (c.get('k', 'work') if isinstance(c, dict) else spec.get('k', 'work'))
            col = KIND.get(kind, KIND['work'])
            dark = kind in ('rest', 'off')
            g = f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(cw)}" height="{fmt(rh)}" rx="7" fill="{col}" fill-opacity="{.16 if not dark else .6}" stroke="{col}" stroke-opacity=".55"/>'
            b, _ = lines(x + cw / 2, y + rh / 2 + 4 - (len(lab) - 1) * 6.75, lab, 11, 13.5, 't', 'middle', 700)
            g += b
            svg.add(f'<g {anim("pop", d + .1 + k * .06)}>{g}</g>')
        y += rh + gap
    if spec.get('legend'):
        y = _legend(svg, spec['legend'], y + 6, .8)
    spec['_end'] = len(rows) * BUILD * 1.8 + .5
    y = _foot(svg, spec, y)
    svg.h = y + 6
    svg.label = spec.get('alt') or 'Table: ' + ', '.join(cols)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def quadrant(spec):
    """A 2×2 map: two axes, four regions, items placed where they belong."""
    svg = Svg('quadrant', '')
    y = _eyebrow(svg, spec, 8)
    size = W - 2 * PAD - 26
    x0, y0 = PAD + 26, y + 4
    X = lambda v: x0 + size * v / 100
    Y = lambda v: y0 + size * .62 * (1 - v / 100)
    Hh = size * .62
    names = spec.get('q', ['', '', '', ''])
    tones = spec.get('qt', ['neutral'] * 4)
    for k, (qx, qy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        col = tone(tones[k])[0]
        svg.add(f'<g {anim("fi", k * .2)}><rect x="{fmt(x0 + qx * size / 2 + 1)}" y="{fmt(y0 + qy * Hh / 2 + 1)}" width="{fmt(size / 2 - 2)}" height="{fmt(Hh / 2 - 2)}" rx="8" fill="{col}" fill-opacity=".08"/>'
                + text(x0 + qx * size / 2 + 8, y0 + qy * Hh / 2 + 16, names[k], 10.5, 'm mono cap', weight=700) + '</g>')
    xa, ya = spec.get('x', ['low', 'high', '']), spec.get('y', ['low', 'high', ''])
    svg.add(text(x0, y0 + Hh + 14, xa[0], 10, 'm mono cap', weight=700) + text(x0 + size, y0 + Hh + 14, xa[1], 10, 'm mono cap', 'end', 700)
            + text(x0 + size / 2, y0 + Hh + 14, xa[2], 10.5, 't mono cap', 'middle', 800))
    for lab, yy, anc in ((ya[0], y0 + Hh, 'start'), (ya[1], y0, 'end')):
        svg.add(f'<text x="{fmt(x0 - 8)}" y="{fmt(yy)}" class="m mono cap" font-size="10" font-weight="700" text-anchor="{anc}" transform="rotate(-90 {fmt(x0 - 8)} {fmt(yy)})">{esc(lab)}</text>')
    if ya[2]:
        svg.add(f'<text x="{fmt(x0 - 8)}" y="{fmt(y0 + Hh / 2)}" class="t mono cap" font-size="10.5" font-weight="800" text-anchor="middle" transform="rotate(-90 {fmt(x0 - 8)} {fmt(y0 + Hh / 2)})">{esc(ya[2])}</text>')
    for i, it in enumerate(spec.get('items', [])):
        px, py = X(it['x']), Y(it['y'])
        col = tone(it.get('tone', 'accent'))[0]
        anchor = 'end' if px > x0 + size * .7 else 'start'
        dx = -9 if anchor == 'end' else 9
        rows = wrap(it['l'], 120, 11.5, True, 2)
        b, _ = lines(px + dx, py + 4 - (len(rows) - 1) * 6.5, rows, 11.5, 13, 't', anchor, 700)
        svg.add(f'<g {anim("pop", .9 + i * .45)}><circle cx="{fmt(px)}" cy="{fmt(py)}" r="6" fill="{col}"/>{b}</g>')
    y = y0 + Hh + 24
    spec['_end'] = .9 + len(spec.get('items', [])) * .45
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or 'Map of ' + ', '.join(i['l'] for i in spec.get('items', []))
    return svg.render()


# ---------------------------------------------------------------------------------------------
def decision(spec):
    """A decision path: each question either exits to an action (yes) or continues down (no)."""
    steps_ = spec['steps']
    svg = Svg('decision', '')
    y = _eyebrow(svg, spec, 8)
    qw = 178
    ox = PAD + qw + 30
    ow = W - PAD - ox
    k = 0
    for i, st in enumerate(steps_):
        ql = wrap(st['q'], qw - 22, 13, True)
        yl = wrap(st['yes'], ow - 18, 12, True)
        h = max(len(ql) * 16.5 + 20, len(yl) * 15 + 20)
        col = tone(st.get('tone', 'bad'))[0]
        d = k * BUILD * 1.6
        g = rect(PAD, y, qw, h, 12, 'box')
        b, _ = lines(PAD + 12, y + h / 2 + 5 - (len(ql) - 1) * 8.25, ql, 13, 16.5, 't', weight=700)
        g += b
        svg.add(f'<g {anim("fi", d)}>{g}</g>')
        # yes → action
        ay = y + h / 2
        svg.add(f'<path d="M{PAD + qw} {fmt(ay)} H{fmt(ox - 4)}" pathLength="1" fill="none" stroke="{col}" stroke-width="2" {anim("dr", d + .35, "animation-duration:.4s")}/>')
        svg.add(f'<g {anim("fi", d + .6)}>' + arrow_head(ox - 2, ay, 0, 7, '', f'fill="{col}"') + text(PAD + qw + 15, ay - 6, spec.get('yes_word', 'YES'), 9, 'mono', 'middle', 800, f' fill="{col}"') + '</g>')
        g = f'<rect x="{fmt(ox)}" y="{fmt(y)}" width="{fmt(ow)}" height="{fmt(h)}" rx="12" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-width="1.5"/>'
        b, _ = lines(ox + 9, y + h / 2 + 4.5 - (len(yl) - 1) * 7.5, yl, 12, 15, 't', weight=700)
        g += b
        svg.add(f'<g {anim("pop", d + .7)}>{g}</g>')
        y += h
        k += 1
        # no ↓
        last = i == len(steps_) - 1
        if not last or spec.get('end'):
            d2 = k * BUILD * 1.6
            svg.add(f'<path d="M{PAD + 40} {fmt(y)} V{fmt(y + 22)}" pathLength="1" {anim("ln dr", d2 - .2, "animation-duration:.3s")}/>')
            svg.add(f'<g {anim("fi", d2)}>' + arrow_head(PAD + 40, y + 24, 90, 7, 'ah') + text(PAD + 50, y + 16, spec.get('no_word', 'NO'), 9, 'm mono', weight=800) + '</g>')
            y += 26
    if spec.get('end'):
        el = wrap(spec['end'], W - 2 * PAD - 24, 13, True)
        h = len(el) * 16.5 + 18
        col = tone(spec.get('end_tone', 'good'))[0]
        d = k * BUILD * 1.6 + .2
        g = f'<rect x="{PAD}" y="{fmt(y)}" width="{W - 2 * PAD}" height="{fmt(h)}" rx="12" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-width="1.5"/>'
        b, _ = lines(PAD + 12, y + h / 2 + 5 - (len(el) - 1) * 8.25, el, 13, 16.5, 't', weight=700)
        svg.add(f'<g {anim("pop", d)}>{g}{b}</g>')
        y += h
        k += 1
    spec['_end'] = k * BUILD * 1.6 + .6
    y = _foot(svg, spec, y + 4)
    svg.h = y + 6
    svg.label = spec.get('alt') or ' '.join(f'{s["q"]} If yes: {s["yes"]}.' for s in steps_) + (f' Otherwise: {spec["end"]}' if spec.get('end') else '')
    return svg.render()


# ---------------------------------------------------------------------------------------------
def stat(spec):
    """One to three big numbers with what they mean."""
    items = spec['items']
    n = len(items)
    svg = Svg('stat', '')
    y = _eyebrow(svg, spec, 8)
    gap = 10
    cw = (W - 2 * PAD - gap * (n - 1)) / n
    laid = [(wrap(i['l'], cw - 20, 12.5, True, 3), wrap(i.get('s', ''), cw - 20, 11, False, 4) if i.get('s') else []) for i in items]
    h = max(64 + len(l) * 15.5 + (len(s) * 13.5 + 4 if s else 0) for l, s in laid) + 8
    for k, (it, (l, s)) in enumerate(zip(items, laid)):
        x = PAD + k * (cw + gap)
        col = tone(it.get('tone'))[0]
        d = k * .5
        g = rect(x, y, cw, h, 14, 'box')
        vs = fit_size(it['v'], cw - 20, 30, True, 16)
        g += f'<g {anim("pop", d + .2)}>' + text(x + 12, y + 42, it['v'], vs, '', weight=800, extra=f' fill="{col}"') + '</g>'
        b, bh = lines(x + 12, y + 64, l, 12.5, 15.5, 't', weight=700)
        g += b
        if s:
            b2, _ = lines(x + 12, y + 64 + bh + 2, s, 11, 13.5, 'm')
            g += b2
        svg.add(f'<g {anim("fi", d)}>{g}</g>')
    y += h + 8
    spec['_end'] = n * .5 + .5
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or '; '.join(f'{i["v"]}: {i["l"]}' for i in items)
    return svg.render()


# ---------------------------------------------------------------------------------------------
def figure(spec):
    """Animated stick figures performing movements (see figures.py for the poses)."""
    return figures.render(spec)


# ---------------------------------------------------------------------------------------------
def daymap(spec):
    """The day at a glance: every part of the lesson in order, lighting up as a route."""
    stops = spec['stops']  # [{'k': kind label, 'h': title}]
    n = len(stops)
    svg = Svg('daymap', '')
    y = _eyebrow(svg, spec, 8)
    cols = 2
    gap = 12
    cw = (W - 2 * PAD - gap) / cols
    laid = [(wrap(s['h'], cw - 38, 11.5, True, 3)) for s in stops]
    rh = max(len(l) for l in laid) * 14 + 26
    rows = math.ceil(n / cols)
    hl_css, period = spotlight_css(n, 1.2)
    svg.style(hl_css)
    build_end = n * .16 + .6
    centers = []
    for i, (st, hl) in enumerate(zip(stops, laid)):
        r, c = divmod(i, cols)
        x = PAD + c * (cw + gap)
        yy = y + r * (rh + gap)
        centers.append((x + 14, yy + rh / 2))
        d = i * .16
        col = tone(st.get('tone'))[0]
        g = rect(x, yy, cw, rh, 10, 'box')
        g += f'<rect x="{fmt(x)}" y="{fmt(yy)}" width="{fmt(cw)}" height="{fmt(rh)}" rx="10" class="glow hl{n}" style="--d:{build_end + i * period / n:.2f}s"/>'
        g += f'<circle cx="{fmt(x + 14)}" cy="{fmt(yy + rh / 2)}" r="9" fill="var(--panel,#0e110d)" stroke="{col}" stroke-width="1.4"/>'
        g += text(x + 14, yy + rh / 2 + 3.5, i + 1, 9.5, 'mono', 'middle', 700, f' fill="{col}"')
        g += text(x + 30, yy + 14, wrap(st.get('k', ''), cw - 36, 8.5, max_lines=1, mono=True)[0], 8.5, 'mono cap', weight=700, extra=f' fill="{col}"')
        b, _ = lines(x + 30, yy + 28, hl, 11.5, 14, 't', weight=700)
        g += b
        svg.add(f'<g {anim("fi", d)}>{g}</g>')
    y += rows * (rh + gap) - gap + 8
    spec['_end'] = build_end
    y = _foot(svg, spec, y)
    svg.h = y + 4
    svg.label = spec.get('alt') or 'Today in order: ' + '; '.join(f'{i + 1}. {s["h"]}' for i, s in enumerate(stops))
    return svg.render()


TEMPLATES = {
    'steps': steps, 'cycle': cycle, 'compare': compare, 'dodont': dodont, 'ladder': ladder,
    'pyramid': pyramid, 'bars': bars, 'donut': donut, 'curve': curve, 'spectrum': spectrum,
    'timeline': timeline, 'hub': hub, 'cards': cards, 'checklist': checklist, 'formula': formula,
    'grid': grid, 'quadrant': quadrant, 'decision': decision, 'stat': stat, 'figure': figure,
    'daymap': daymap,
}


def render(spec):
    """Draw one visual. spec['t'] names the template; the rest is that template's data."""
    t = spec.get('t')
    if t not in TEMPLATES:
        raise ValueError(f'unknown visual template: {t!r}')
    return TEMPLATES[t](dict(spec))
