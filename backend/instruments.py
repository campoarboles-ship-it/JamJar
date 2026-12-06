"""Small, deterministic vocabulary. Mentions are search hints, never detections."""
import re

VOCABULARY = {
    'bagpipes': r'bagpipes?',
    'saxophone': r'(?:tenor |alto |soprano |baritone )?(?:saxophones?|sax)',
    'trumpet': r'(?:muted )?trumpets?', 'trombone': r'trombones?',
    'flute': r'(?:concert |breathy )?flutes?', 'clarinet': r'clarinets?',
    'violin': r'violins?', 'viola': r'violas?', 'cello': r'cellos?',
    'strings': r'(?:orchestral )?strings',
    'synthesizer': r'(?:ambient |analog |analogue )?(?:synthesizers?|synthesisers?|synths?)',
    'organ': r'(?:hammond )?organs?', 'percussion': r'percussion|congas?|bongos?|tambourines?',
    'ukulele': r'ukuleles?', 'harmonica': r'harmonicas?', 'harp': r'harps?',
    'accordion': r'accordions?', 'guitar': r'(?:(?:acoustic|electric|fingerpicked) )?guitars?',
    'piano': r'(?:(?:soft|electric) )?pianos?', 'drums': r'(?:brushed )?drums?|drum kit',
    'bass': r'(?:(?:upright|electric|warm) )?bass(?: guitar)?',
    'vocals': r'vocals?|singing|singer',
}


def mentions(text):
    text = re.sub(r'\bbase guitar\b', 'bass guitar', text, flags=re.I)
    matches = []
    for instrument, pattern in VOCABULARY.items():
        for match in re.finditer(r'\b(?:' + pattern + r')\b', text.lower()):
            if instrument == 'guitar' and re.search(r'\bbass\s+$',text[:match.start()],re.I):
                continue
            # Suppress simple negative clauses, including “no drums, bass or vocals”.
            clause = re.split(r'[.!;\n]', text[:match.start()].lower())[-1]
            negative = re.search(r'\b(no|without|exclude|excluding|not)\b([^.!;]*)$', clause)
            if negative and not re.search(r'\b(but|with|plus|love|keep|like)\b', negative.group(2)):
                continue
            phrase = match.group()
            if instrument == 'synthesizer': phrase = re.sub(r'synths?\b', 'synthesizer', phrase)
            if instrument == 'saxophone': phrase = re.sub(r'sax\b', 'saxophone', phrase)
            matches.append((match.start(), instrument, phrase))
    return sorted(matches)


def candidates(prompt, annotation, meaningful):
    result, seen = [], set(meaningful)
    for evidence, text in [('generation_prompt', prompt), ('annotation', annotation)]:
        for _, instrument, phrase in mentions(text or ''):
            if instrument in seen: continue
            seen.add(instrument)
            result.append(dict(instrument=instrument, prompt=phrase, evidence=evidence))
    return result
