"""Animated teaching visuals for The Fit Lab Academy lessons.

Each lesson card gets one picture that moves in step with what the card teaches. A visual is
described by a small spec (a dict: which template, which words, which numbers) and drawn here as
a self-contained, animated SVG that takes its colours and fonts from the site's theme.

    from tools.visuals import render
    svg = render({'t': 'steps', 'items': [{'h': 'Assess'}, {'h': 'Plan'}, {'h': 'Coach'}]})

The specs for the course itself are kept in the database (table lesson_visuals, readable only by
enrolled members), not in this public repository; build.py turns them into SVG.
"""
from .templates import render, TEMPLATES  # noqa: F401
