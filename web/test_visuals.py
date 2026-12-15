"""The lesson visual library (tools/visuals): every template draws a safe, well-formed, labelled SVG."""
import re
import xml.etree.ElementTree as ET

from django.test import SimpleTestCase

from tools.visuals import TEMPLATES, render
from tools.visuals.build import UNSAFE, check_svg, daymap_spec
from tools.visuals.samples import SAMPLES
from tools.visuals.svg import text_width, wrap


class VisualTemplateTests(SimpleTestCase):
    def test_every_template_has_a_sample(self):
        self.assertEqual(set(TEMPLATES), {s['t'] for s in SAMPLES})

    def test_samples_render_safe_wellformed_svg(self):
        for spec in SAMPLES:
            with self.subTest(template=spec['t']):
                svg = render(spec)
                ET.fromstring(svg)
                self.assertIsNone(UNSAFE.search(svg))
                self.assertTrue(svg.startswith('<svg') and svg.endswith('</svg>'))
                label = re.search(r'aria-label="([^"]*)"', svg).group(1)
                self.assertGreater(len(label), 3)
                view = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
                self.assertEqual(view.group(1), '360')
                self.assertGreater(int(view.group(2)), 40)

    def test_render_does_not_change_the_spec(self):
        spec = {'t': 'steps', 'items': [{'h': 'A'}, {'h': 'B'}]}
        render(spec)
        self.assertNotIn('_end', spec)

    def test_unknown_template(self):
        with self.assertRaises(ValueError):
            render({'t': 'nope'})

    def test_text_is_escaped(self):
        svg = render({'t': 'cards', 'items': [{'h': '<b>&', 's': '"quoted" <script>'}]})
        self.assertNotIn('<script>', svg)
        self.assertIn('&lt;script&gt;', svg)
        ET.fromstring(svg)

    def test_reduced_motion_is_respected(self):
        self.assertIn('prefers-reduced-motion', render(SAMPLES[0]))

    def test_wrap_keeps_lines_inside_the_width(self):
        for line in wrap('knees track over the feet? heels down? torso upright? ' * 3, 200, 12):
            self.assertLessEqual(text_width(line, 12), 200 + text_width('upright?', 12))

    def test_check_svg_rejects_scripts(self):
        with self.assertRaises(ValueError):
            check_svg('<svg><script>alert(1)</script></svg>')
        with self.assertRaises(ValueError):
            check_svg('<svg onload="x()"></svg>')

    def test_daymap_from_a_lesson(self):
        lesson = {'day': 3, 'sections': [
            {'type': 'content', 'label': 'Concept', 'title': 'One'},
            {'type': 'check', 'question': 'Q'},
            {'type': 'content', 'label': 'Red flags', 'title': 'Two'},
            {'type': 'assignment', 'title': 'A'}]}
        spec = daymap_spec(lesson)
        self.assertEqual([s['h'] for s in spec['stops']], ['One', 'Two'])
        self.assertEqual(spec['stops'][1]['tone'], 'bad')
        self.assertIn('1 knowledge check', spec['foot'])
        ET.fromstring(render(spec))
