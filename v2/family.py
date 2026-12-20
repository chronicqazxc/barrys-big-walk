"""Barry's people: a woman and a man who hug him at the start of 1-1 (and, later, at home in the last stage).
Both are drawn facing right; the game mirrors the man.  Head rows use sprite palette 3 (k black, b brown,
s skin).  Both bodies use palette 2 (k black, w white, r pastel purple).
The pictures are in data/family.json; edit them with family_editor.py."""

import json, os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'family.json')
KEY = {'.': 0, 'k': 1, 'b': 2, 's': 3, 'w': 2, 'r': 3}


def sets():
    """name -> (pixel grid, width, height) for the sprite table"""
    with open(DATA, encoding='utf-8') as f:
        art = json.load(f)
    return {name: ([[KEY[ch] for ch in r] for r in rows], len(rows[0]), len(rows)) for name, rows in art.items()}
