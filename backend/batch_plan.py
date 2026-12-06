"""Coordinate provider prompts for multi-song batches behind the scenes."""
import itertools
import os
import re

TEMPO = re.compile(r'\b(\d{2,3})(?:\s*[-–]\s*(\d{2,3}))?\s*bpm\b', re.I)
KEY = re.compile(r'\b([A-G](?:[#♯b♭])?)\s+(major|minor)\b', re.I)
METER = re.compile(r'\b([2-9]/(?:4|8))\b')
APPROACHES = (
    'clear featured melody with space around it',
    'rhythm-led arrangement with a restrained melody',
    'sparse arrangement with alternating instrumental phrases',
    'countermelody-led arrangement with a steady backing',
    'short call-and-response between instruments from the brief',
)
TEXTURES = (
    'warm close sound',
    'bright and crisp sound',
    'soft and spacious sound',
    'raw room sound with a clear pulse',
)
VARIATIONS = tuple(itertools.product(TEXTURES, APPROACHES))


def plan_batch(brief, count):
    tempo = TEMPO.search(brief)
    key = KEY.search(brief)
    meter = METER.search(brief)
    tempo_label = '100 BPM'
    if tempo:
        beats = [int(value) for value in tempo.groups() if value]
        if all(40 <= value <= 240 for value in beats):
            # A common target within the requested range gives the provider a
            # clearer instruction than repeating the range for every song.
            tempo_label = f'{int(sum(beats) / len(beats) + 0.5)} BPM'
    tonal_center = f'{key[1].capitalize()} {key[2].lower()}' if key else 'A minor'
    time_signature = meter[1] if meter else '4/4'
    settings = dict(tempo=tempo_label, key=tonal_center, meter=time_signature,
                    phrase='four-bar phrases if the duration allows',
                    motif='short tonic-led motif that returns at phrase openings',
                    groove='steady pulse with a clearly marked first beat')
    shared = (f"Use {tempo_label}, {tonal_center} and {time_signature}, with a {settings['groove']}. "
              f"Use {settings['phrase']} and a {settings['motif']}. "
              "The explicit musical directions in the brief take priority.")
    prompts = [f"{brief}\n\nShared musical guidance: {shared} "
               f"Variation: {approach}; {texture}. Keep the shared tempo and tonal centre."
               for texture, approach in VARIATIONS[:count]]
    return dict(version='coordinated-1', settings=settings, provider_prompts=prompts)


def active_plan(brief, count):
    if count > 1 and os.environ.get('JAMJAR_COORDINATED_BATCH') != '0':
        return plan_batch(brief, count)
    return dict(version='independent', provider_prompts=[brief] * count)
