"""Drawing primitives: text measuring and wrapping, shapes, and the animation vocabulary.

Every visual is 360 units wide (it scales to the card), uses the site's theme colours through CSS
variables (so it matches all five themes, light and dark), and animates with CSS only:

    fi   fade and rise in            dr   draw a line or outline (needs pathLength="1")
    gx   grow from the left          gy   grow from the bottom      pop  scale in
    hl   spotlight that walks through the items in order, again and again

Each animated element sets its start time with style="--d:1.2s". People who ask their device for
reduced motion get the finished picture without movement.
"""
import html
import math

W = 360            # every visual is 360 units wide (scales to the card)
PAD = 14           # outer margin
BUILD = 0.32       # seconds between items appearing
FONT = 'var(--body,system-ui,-apple-system,Segoe UI,sans-serif)'
MONO = 'var(--mono,ui-monospace,monospace)'

# tone → (stroke/text colour, fill colour) in theme variables
TONES = {
    'accent': ('var(--lime,#c8ff2e)', 'var(--lime,#c8ff2e)'),
    'good': ('var(--lime,#c8ff2e)', 'var(--lime,#c8ff2e)'),
    'bad': ('var(--danger,#ff5a5f)', 'var(--danger,#ff5a5f)'),
    'warn': ('var(--warn,#ffc53d)', 'var(--warn,#ffc53d)'),
    'info': ('var(--info,#5ce1e6)', 'var(--info,#5ce1e6)'),
    'muted': ('var(--ash,#a3ad9f)', 'var(--ash,#a3ad9f)'),
    'neutral': ('var(--line-2,#2b3228)', 'var(--panel-2,#151913)'),
}


def tone(name):
    return TONES.get(name or 'accent', TONES['accent'])


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(n):
    """Numbers in SVG attributes: short and stable."""
    if isinstance(n, int):
        return str(n)
    s = f'{n:.1f}'
    return s[:-2] if s.endswith('.0') else s


# ---- text ---------------------------------------------------------------------------------------
_NARROW = set("il.,:;|!'`ÍÌíì")
_SEMI = set('fjrt()[]{}/-"')
_WIDE = set('mwMW@%')


def text_width(s, size, bold=False):
    """Approximate rendered width of a line of text (Manrope, Geist and similar sans fonts)."""
    w = 0.0
    for ch in str(s):
        if ch in _NARROW:
            w += .27
        elif ch in _SEMI:
            w += .36
        elif ch == ' ':
            w += .26
        elif ch in _WIDE:
            w += .84
        elif ch.isupper() or ch.isdigit() or ch in '→←↑↓×÷=+✓✗–—':
            w += .63
        elif ord(ch) > 0x2000:
            w += .9
        else:
            w += .53
    # calibrated against Manrope, Geist, Bricolage Grotesque and Roboto, plus 8% so text never overflows
    return w * size * (1.07 if bold else 1.0) * 1.08


def mono_width(s, size, caps=True):
    """Width of monospace text (JetBrains Mono, Geist Mono, DM Mono), with the letter-spacing we use."""
    return len(str(s)) * size * (.62 + (.14 if caps else .08))


def wrap(s, width, size, bold=False, max_lines=None, mono=False):
    """Split text into lines that fit `width`. Words longer than a line are kept whole."""
    measure = (lambda t: mono_width(t, size)) if mono else (lambda t: text_width(t, size, bold))
    words = []
    for w in str(s).split():
        if measure(w) > width and '-' in w.strip('-'):  # break long hyphenated words after their hyphens
            parts = w.split('-')
            words += [x + '-' for x in parts[:-1]] + [parts[-1]]
        else:
            words.append(w)
    lines, cur = [], ''
    for w in words:
        trial = f'{cur}{w}' if cur.endswith('-') and not cur.endswith(' -') else f'{cur} {w}'.strip()
        if not cur or measure(trial) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and measure(last + '…') > width:
            last = last[:-1]
        lines[-1] = last.rstrip() + '…'
    return lines or ['']


def fit_size(s, width, size, bold=False, min_size=10):
    """Largest font size (down to min_size) at which one line of text fits."""
    while size > min_size and text_width(s, size, bold) > width:
        size -= .5
    return size


def text(x, y, s, size=13, cls='t', anchor='start', weight=None, extra=''):
    w = f' font-weight="{weight}"' if weight else ''
    return (f'<text x="{fmt(x)}" y="{fmt(y)}" class="{cls}" font-size="{fmt(size)}" '
            f'text-anchor="{anchor}"{w}{extra}>{esc(s)}</text>')


def lines(x, y, rows, size=13, lh=None, cls='t', anchor='start', weight=None):
    """Several lines of text starting at baseline y. Returns (svg, height used)."""
    lh = lh or round(size * 1.28, 1)
    out = ''.join(text(x, y + i * lh, r, size, cls, anchor, weight) for i, r in enumerate(rows))
    return out, lh * len(rows)


def anim(cls, delay, extra_style=''):
    """class + style attributes for an animated element."""
    st = f'--d:{delay:.2f}s'
    if extra_style:
        st += ';' + extra_style
    return f'class="{cls}" style="{st}"'


def rect(x, y, w, h, r=10, cls='box', attrs=''):
    return f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" rx="{fmt(r)}" class="{cls}" {attrs}/>'


def arrow_head(x, y, angle_deg, size=7, cls='ah', attrs=''):
    """A small filled triangle pointing in direction angle (0 = right, 90 = down)."""
    a = math.radians(angle_deg)
    p1 = (x, y)
    p2 = (x - size * math.cos(a) + size * .55 * math.sin(a), y - size * math.sin(a) - size * .55 * math.cos(a))
    p3 = (x - size * math.cos(a) - size * .55 * math.sin(a), y - size * math.sin(a) + size * .55 * math.cos(a))
    pts = ' '.join(f'{fmt(px)},{fmt(py)}' for px, py in (p1, p2, p3))
    return f'<polygon points="{pts}" class="{cls}" {attrs}/>'


def smooth_path(pts):
    """Catmull-Rom spline through points → SVG cubic path."""
    if len(pts) < 2:
        return ''
    d = f'M{fmt(pts[0][0])} {fmt(pts[0][1])}'
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f' C{fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(p2[0])} {fmt(p2[1])}'
    return d


# ---- spotlight ----------------------------------------------------------------------------------
def spotlight_css(n, slot=1.7):
    """Keyframes for a highlight that visits n items in turn (each item uses delay start + i*slot)."""
    if n < 1:
        return '', 0
    period = n * slot
    on = 100 / n
    a, b, c = on * .12, on * .82, on * .98
    kf = (f'@keyframes fvHi{n}{{0%{{opacity:0}}{a:.2f}%{{opacity:1}}{b:.2f}%{{opacity:1}}'
          f'{c:.2f}%{{opacity:0}}100%{{opacity:0}}}}'
          f'.fv .hl{n}{{opacity:0;animation:fvHi{n} {period:.2f}s linear var(--d,0s) infinite}}')
    return kf, period


BASE_CSS = (
    '.fv{font-family:%(font)s;overflow:visible}'
    '.fv text{font-family:%(font)s}'
    '.fv .t{fill:var(--bone,#f2f5ee)}'
    '.fv .m{fill:var(--ash,#a3ad9f)}'
    '.fv .a{fill:var(--lime,#c8ff2e)}'
    '.fv .k{fill:var(--on-lime,#0a1200)}'
    '.fv .bad{fill:var(--danger,#ff5a5f)}'
    '.fv .mono{font-family:%(mono)s;letter-spacing:.08em}'
    '.fv .cap{letter-spacing:.14em;text-transform:uppercase}'
    '.fv .box{fill:var(--panel-2,#151913);stroke:var(--line-2,#2b3228);stroke-width:1}'
    '.fv .field{fill:var(--field,#0a0c09);stroke:var(--line,#1d221b);stroke-width:1}'
    '.fv .ln{stroke:var(--line-2,#2b3228);stroke-width:1.5;fill:none}'
    '.fv .lnA{stroke:var(--lime,#c8ff2e);stroke-width:2;fill:none;stroke-linecap:round;stroke-linejoin:round}'
    '.fv .lnS{stroke:var(--lime,#c8ff2e);stroke-opacity:.4;stroke-width:2;fill:none;stroke-linecap:round}'
    '.fv .ah{fill:var(--line-2,#2b3228)}'
    '.fv .ahA{fill:var(--lime,#c8ff2e)}'
    '.fv .glow{fill:var(--lime,#c8ff2e);fill-opacity:.13;stroke:var(--lime,#c8ff2e);stroke-width:1.5}'
    '.fv .fi{animation:fvIn .55s cubic-bezier(.2,.8,.2,1) var(--d,0s) both}'
    '.fv .dr{stroke-dasharray:1;animation:fvDr 1s cubic-bezier(.4,0,.2,1) var(--d,0s) both}'
    '.fv .gx{transform-box:fill-box;transform-origin:0 50%%;animation:fvGx .9s cubic-bezier(.2,.8,.2,1) var(--d,0s) both}'
    '.fv .gy{transform-box:fill-box;transform-origin:50%% 100%%;animation:fvGy .9s cubic-bezier(.2,.8,.2,1) var(--d,0s) both}'
    '.fv .pop{transform-box:fill-box;transform-origin:50%% 50%%;animation:fvPop .5s cubic-bezier(.3,1.4,.5,1) var(--d,0s) both}'
    '.fv .blink{animation:fvBlink 1.6s ease-in-out var(--d,0s) infinite}'
    '@keyframes fvIn{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}'
    '@keyframes fvDr{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}'
    '@keyframes fvGx{from{transform:scaleX(0)}to{transform:none}}'
    '@keyframes fvGy{from{transform:scaleY(0)}to{transform:none}}'
    '@keyframes fvPop{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:none}}'
    '@keyframes fvBlink{0%%,100%%{opacity:.35}50%%{opacity:1}}'
    '@media (prefers-reduced-motion:reduce){.fv *{animation:none!important}}'
) % {'font': FONT, 'mono': MONO}


class Svg:
    """Collects the pieces of one visual and writes the finished <svg>."""

    def __init__(self, kind, label, height=240):
        self.kind = kind
        self.label = label
        self.h = height
        self.parts = []
        self.css = []

    def add(self, *parts):
        self.parts.extend(p for p in parts if p)
        return self

    def style(self, css):
        if css and css not in self.css:
            self.css.append(css)

    def render(self):
        h = math.ceil(self.h)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" class="fv fv-{self.kind}" '
                f'role="img" aria-label="{esc(self.label)}"><style>{BASE_CSS}{"".join(self.css)}</style>'
                f'{"".join(self.parts)}</svg>')
