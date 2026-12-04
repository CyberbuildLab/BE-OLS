"""Rebuild data/evaluator_catalogue.json for the BE-OLS Ontology Evaluator (evaluate.html).

Runs the characterisation notebook's functions over data/source to get each
catalogue ontology's namespace aliases, then writes them with the published
scores to data/evaluator_catalogue.json.

Usage (from the repo root):  python scripts/build_evaluator.py
Requires: rdflib, pandas, openpyxl, requests
"""
import io, json, re, contextlib, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'data' / 'source'
OUT = ROOT / 'data' / 'evaluator_catalogue.json'
NB = sorted(SRC.glob('ontology_characterisation_v*.ipynb'))[-1]

# Load the notebook's imports (cell 1) and function definitions (cell 3).
nb = json.load(open(NB, encoding='utf-8'))
code = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
ns = {}
exec(code[1].replace('from tkinter import filedialog\n', ''), ns)
exec(code[3], ns)
with contextlib.redirect_stdout(io.StringIO()):
    ontos = ns['process_ontologies'](str(SRC / 'ontologies_source.xlsx'), str(SRC / 'Ontologies_TTL'), cache_path=None)
xp = ns['build_extended_uri_prefix_mapping'](ontos)

# rdflib names blank nodes like n3f2...b12; they are not namespaces.
BLANK_NODE = re.compile(r'^n[0-9a-f]{32}b\d+$')
xp = {k: v for k, v in xp.items() if not BLANK_NODE.match(k)}

pub = {o['Prefix']: o for o in json.load(open(ROOT / 'data' / 'Ontologies_forRepo.json', encoding='utf-8'))}
key = ns['canonical_match_key']
out = []
for o in ontos:
    p = o['prefix_manual']
    j = pub.get(p, {})
    out.append({
        'p': p,
        't': o['title_final'],
        'u': o['uri'],
        'k': sorted({key(u) for u in o['alias_uris_final'] if u and not BLANK_NODE.match(key(u))}),
        's': [j.get('Alignment Score'), j.get('Accessibility Score'), j.get('Quality Score'), j.get('Governance Score')],
        'lb': o.get('linked_by_aeco_auto') or [],
    })

cat = {'generated': datetime.date.today().isoformat(), 'source': 'CyberbuildLab/BE-OLS', 'ontologies': out, 'xp': xp}
OUT.write_text(json.dumps(cat, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
print(f'{OUT.relative_to(ROOT)} written: {len(out)} ontologies, {OUT.stat().st_size // 1024} KB')
