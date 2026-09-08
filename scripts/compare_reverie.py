"""Compare reference and generated audio with the same descriptive features.

Reference files are acquired separately from the documented artist uploads.
Nothing from this audit is loaded by the composition engine.
"""
import hashlib
import json
from pathlib import Path
from scripts.reference_features import features

SOURCES = [
    ('New Home', '.local/references/new-home.webm', 'https://www.youtube.com/watch?v=_IBj20ojJnU'),
    ('Evening Sky', '.local/references/evening-sky.webm', 'https://www.youtube.com/watch?v=Svb7flfdDHg'),
    ('Reverie 4/4, seed 2102', 'renders/reverie/4-4/piece-2102.wav', None),
    ('Reverie 3/4, seed 2102', 'renders/reverie/3-4/piece-2102.wav', None),
    ('Reverie 12/8, seed 2102', 'renders/reverie/12-8/piece-2102.wav', None),
]


def main():
    rows = []
    for title, file, url in SOURCES:
        p = Path(file)
        rows.append(dict(title=title, path=file, source_url=url,
                         sha256=hashlib.sha256(p.read_bytes()).hexdigest(), measurements=features(p)))
    result = dict(scope='Full recordings and full generated pieces. Generated files include an eight-second release tail. '
                        'Onset density and active RMS spread are descriptive proxies, not a perceptual similarity score. '
                        'Onset interval variation includes written rhythm and must not be labelled measured rubato.',
                  sources=rows)
    Path('docs/audit/reverie-reference-comparison.json').write_text(json.dumps(result, indent=2))
    for r in rows:
        m=r['measurements']
        print(r['title'],round(m['onsets_per_second'],2),round(m['rms_dynamic_spread_db'],2),flush=True)


if __name__ == '__main__': main()
