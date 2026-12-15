"""Draw the lesson visuals from their specs and store them in the lesson_visuals table.

    python -m tools.visuals.build lessons.json specs/ out_dir/ [--upload]

With --upload the finished visuals go straight to the database through the server_save_lesson_visuals
function (import token in FV_IMPORT_TOKEN); without it, dayNN.sql files are written instead.

lessons.json   the course's lessons as exported from the database: [{day, id, title, sections}, …]
specs/         dayNN.json files: {"card title": spec, …}; a spec has the template ("t"), its data,
               "note" (the line under the picture: what to notice) and optionally "alt"
out_dir/       dayNN.sql (one upsert per card, plus the day map) and a check report

The course text and the specs stay out of this public repository: they live in the database,
where only enrolled members can read them.
"""
import json
import re
import sys
from pathlib import Path

from . import render

MAP_KEY = '__map__'
UNSAFE = re.compile(r'<script|<foreignObject|\son\w+\s*=|javascript:|<iframe|<image|xlink:href|href=', re.I)

KIND_TONE = {'red flags': 'bad', 'common mistakes': 'warn', 'case study': 'info', 'science': 'info'}


def daymap_spec(lesson):
    """The route through the day, made from its cards (no hand-written spec needed)."""
    stops = []
    for s in lesson['sections']:
        if s.get('type', 'content') != 'content':
            continue
        label = (s.get('label') or 'Lesson').strip()
        stops.append({'k': label, 'h': s.get('title', ''), 'tone': KIND_TONE.get(label.lower(), 'accent')})
    checks = sum(1 for s in lesson['sections'] if s.get('type') == 'check')
    foot = f'{len(stops)} cards · {checks} knowledge check{"s" if checks != 1 else ""} · 1 assignment'
    return {'t': 'daymap', 'stops': stops, 'foot': foot,
            'alt': f'Day {lesson["day"]} route: ' + '; '.join(f'{i + 1}. {s["h"]}' for i, s in enumerate(stops)),
            'note': 'Today’s route, card by card. Knowledge checks sit between the cards; the assignment closes the day.'}


def check_svg(svg):
    if UNSAFE.search(svg):
        raise ValueError('visual contains markup that is not allowed')
    if not svg.startswith('<svg') or not svg.endswith('</svg>'):
        raise ValueError('not a single svg element')
    import xml.etree.ElementTree as ET
    ET.fromstring(svg)  # well-formed
    return svg


def q(s):
    """Dollar-quoted SQL literal."""
    s = '' if s is None else str(s)
    tag = 'fv'
    while f'${tag}$' in s:
        tag += 'x'
    return f'${tag}${s}${tag}$'


def build_rows(lesson, specs):
    """Draw every visual of one lesson. Returns (rows, report lines)."""
    titles = [s.get('title', '') for s in lesson['sections'] if s.get('type', 'content') == 'content']
    with_diagram = {s.get('title', '') for s in lesson['sections'] if s.get('type', 'content') == 'content' and s.get('diagram')}
    report = []
    rows = []
    for title, spec in specs.items():
        if title not in titles:
            report.append(f'Day {lesson["day"]}: no card titled {title!r}')
            continue
        rows.append((title, spec))
    missing = [t for t in titles if t not in specs and t not in with_diagram]
    for t in missing:
        report.append(f'Day {lesson["day"]}: card without a visual: {t!r}')
    rows.append((MAP_KEY, daymap_spec(lesson)))
    out = []
    for title, spec in rows:
        clean = {k: v for k, v in spec.items() if not k.startswith('_')}
        svg = check_svg(render(clean))
        alt = clean.get('alt') or re.search(r'aria-label="([^"]*)"', svg).group(1)
        out.append({'card_title': title, 'svg': svg, 'note': clean.get('note', ''), 'alt': alt, 'spec': clean})
    return out, report


def to_sql(lesson, rows):
    stmts = [
        'insert into public.lesson_visuals (lesson_id, card_title, svg, note, alt, spec) values '
        f'({q(lesson["id"])}::uuid, {q(r["card_title"])}, {q(r["svg"])}, {q(r["note"])}, {q(r["alt"])}, '
        f'{q(json.dumps(r["spec"], ensure_ascii=False))}::jsonb) '
        'on conflict (lesson_id, card_title) do update set svg = excluded.svg, note = excluded.note, '
        'alt = excluded.alt, spec = excluded.spec, updated_at = now();' for r in rows]
    keep = ', '.join(q(r['card_title']) for r in rows)
    stmts.append(f'delete from public.lesson_visuals where lesson_id = {q(lesson["id"])}::uuid and card_title not in ({keep});')
    return '\n'.join(stmts)


SB_URL = 'https://izdsqmghkawvdvcolajv.supabase.co'


def _anon_key():
    """The site's public (anon) key, read from config.js."""
    cfg = (Path(__file__).resolve().parents[2] / 'fitlab-v7-website' / 'config.js').read_text(encoding='utf-8')
    m = re.search(r'(sb_publishable_[\w-]+|eyJ[\w.-]+)', cfg)
    return m.group(1)


def upload(lesson, rows, token):
    """Save one lesson's visuals through server_save_lesson_visuals (needs the import token)."""
    import urllib.request
    key = _anon_key()
    body = json.dumps({'p_token': token, 'p_lesson': lesson['id'], 'p_rows': rows, 'p_replace': True}, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(f'{SB_URL}/rest/v1/rpc/server_save_lesson_visuals', data=body, method='POST',
                                 headers={'Content-Type': 'application/json', 'apikey': key, 'Authorization': f'Bearer {key}'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main(lessons_path, specs_dir, out_dir, *flags):
    import os
    lessons = {l['day']: l for l in json.loads(Path(lessons_path).read_text(encoding='utf-8'))}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    days = [int(f[6:]) for f in flags if f.startswith('--day=')]
    token = os.environ.get('FV_IMPORT_TOKEN', '') if '--upload' in flags else ''
    report = []
    for f in sorted(Path(specs_dir).glob('day*.json')):
        day = int(re.search(r'(\d+)', f.stem).group(1))
        if days and day not in days:
            continue
        rows, rep = build_rows(lessons[day], json.loads(f.read_text(encoding='utf-8')))
        report += rep
        size = sum(len(r['svg']) for r in rows) // 1024
        if token:
            res = upload(lessons[day], rows, token)
            print(f'day {day:2d}: {len(rows)} visuals, {size} KB → saved {res.get("saved")}, removed {res.get("removed")}')
        else:
            (out / f'day{day:02d}.sql').write_text(to_sql(lessons[day], rows), encoding='utf-8')
            print(f'day {day:2d}: {len(rows)} visuals, {size} KB → day{day:02d}.sql')
    (out / 'report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print('\n'.join(report) or 'every card has a visual')


if __name__ == '__main__':
    main(*sys.argv[1:])
