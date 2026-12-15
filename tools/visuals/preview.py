"""Write an HTML sheet of visuals styled with the site's own CSS, to look at in a browser.

    python -m tools.visuals.preview out.html            (the template samples)
    python -m tools.visuals.preview out.html specs.json (a list of {"title", "spec"} or specs)
"""
import json
import sys
from pathlib import Path

from . import render
from .samples import SAMPLES

SITE = Path(__file__).resolve().parents[2] / 'fitlab-v7-website'


def sheet(items, theme=''):
    css = (SITE / 'assets' / 'styles.css').read_text(encoding='utf-8')
    cards = []
    for it in items:
        spec = it.get('spec', it)
        title = it.get('title', spec.get('t'))
        note = spec.get('note', '')
        try:
            svg = render(spec)
        except Exception as e:  # show the error in place
            svg = f'<pre style="color:red">{type(e).__name__}: {e}</pre>'
        cards.append(f'<div class="lcard" style="margin:0 0 18px"><div class="lab"><span class="eyebrow">{title}</span></div>'
                     f'<figure class="media vis" style="margin:4px 0 8px">{svg}</figure>'
                     f'{f"<p class=help>{note}</p>" if note else ""}</div>')
    return (f'<!doctype html><html lang="en"{f" data-theme={theme}" if theme else ""}><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}'
            '.vis svg{display:block;width:100%;height:auto;max-width:540px;margin:0 auto;padding:10px 4px}'
            '.lcard .media.vis{--danger:#ff6b6b;--warn:#ffc53d;--info:#5ce1e6;--acc2:#7dd3fc}'
            '@media (max-width:560px){.lcard{padding:20px}.lcard .media.vis{margin-left:-8px;margin-right:-8px}}</style></head>'
            f'<body><div class="wrap"><div class="lesson-shell" style="max-width:720px;margin:0 auto;padding:16px">{"".join(cards)}</div></div></body></html>')


if __name__ == '__main__':
    out = Path(sys.argv[1])
    items = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else SAMPLES
    out.write_text(sheet(items, sys.argv[3] if len(sys.argv) > 3 else ''), encoding='utf-8')
    print(f'wrote {out} ({len(items)} visuals)')
