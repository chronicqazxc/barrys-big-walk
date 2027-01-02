# data/maps.json, the one list of maps: every tool that needs map ids, order, theme, music or rooms reads it here.
import json, os

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'maps.json'), encoding='utf-8') as f:
    MAPS = json.load(f)['maps']
IDS = [m['id'] for m in MAPS]                                          # position = map id in the game
THEMES = list(dict.fromkeys(m['theme'] for m in MAPS))              # one background bank each, in this order
STAGES = sorted((m for m in MAPS if 'level' in m), key=lambda m: m['level'])

assert len(set(IDS)) == len(IDS), 'maps.json: duplicate id'
assert [m['level'] for m in STAGES] == list(range(len(STAGES))), 'maps.json: levels must be 0, 1, 2, ...'
for m in MAPS:
    assert ('level' in m) != ('room_of' in m), 'maps.json: %s needs exactly one of level / room_of' % m['id']
    assert 'room_of' not in m or m['room_of'] in [s['id'] for s in STAGES], 'maps.json: %s: unknown stage' % m['id']
