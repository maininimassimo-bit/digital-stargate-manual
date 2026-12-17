"""Read-only comparison of common session-report fields in PDF and Markdown."""
import argparse
import json
import re
import unicodedata
from pathlib import Path
from pypdf import PdfReader

FIELDS = {
    'Pose LIGHT avviate': 'Pose LIGHT avviate',
    'Pose LIGHT completate': 'Pose LIGHT completate',
    'Pose LIGHT fallite esplicitamente': 'Pose LIGHT fallite esplicitamente',
    'Integrazione LIGHT': 'Integrazione LIGHT totale',
    'Autofocus avviati': 'Autofocus avviati',
    'Dither': 'Dither richiesti',
    'Segmenti guida PHD2': 'Segmenti di guida PHD2',
    'Profili PHD2': 'Profili PHD2',
    'Campioni guida validi': 'Campioni guida validi',
    'Campioni saturi inclusi': 'Campioni saturi inclusi',
    'Campioni rifiutati': 'Campioni rifiutati',
    'Settling falliti': 'Settling falliti',
    'RMS AR': 'RMS AR',
    'RMS DEC': 'RMS DEC',
    'RMS totale': 'RMS totale',
    'Lost Star': 'Lost Star',
    'PulseGuide failures': 'PulseGuide failures',
    'SQM minimo': 'SQM minimo',
    'SQM medio': 'SQM medio',
    'SQM massimo': 'SQM massimo',
    'Campioni meteo': 'Righe meteo (finestra completa)',
    'Meteo Unsafe - finestra completa': 'Righe meteo Unsafe (finestra completa)',
}

def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC', value).strip().split())

def compare(pdf, root):
    markdown = pdf.parent / 'report-sessione.md'
    result = {'session': pdf.parent.name, 'pdf': pdf.relative_to(root).as_posix(), 'fields': [], 'findings': []}
    if not markdown.is_file():
        result['findings'].append('missing Markdown alternative')
        return result
    text = '\n'.join(page.extract_text() or '' for page in PdfReader(pdf).pages)
    md = markdown.read_text(encoding='utf-8')
    result['markdown'] = markdown.relative_to(root).as_posix()
    identity = re.search(r'^Report automatico sessione (.+)$', text, re.M)
    md_identity = re.search(r'^# Report sessione (.+)$', md, re.M)
    result['identity_match'] = bool(identity and md_identity and identity.group(1).strip() == md_identity.group(1).strip() == pdf.parent.name)
    status = re.search(r'^Stato: (.+)$', text, re.M)
    md_status = re.search(r'^\*\*Stato:\*\* `([^`]+)`', md, re.M)
    result['status_match'] = bool(status and md_status and normalize(status.group(1)) == normalize(md_status.group(1)))
    md_rows = {}
    for line in md.splitlines():
        if line.startswith('|'):
            cells = line.strip('|').split('|')
            if len(cells) == 2:
                md_rows[normalize(cells[0])] = normalize(cells[1])
    for pdf_label, md_label in FIELDS.items():
        matches = re.findall(r'^' + re.escape(pdf_label) + r' (.+)$', text, re.M)
        pdf_value = normalize(matches[0]) if len(matches) == 1 else None
        markdown_value = md_rows.get(md_label)
        row = {'field': pdf_label, 'pdf': pdf_value, 'markdown': markdown_value, 'match': pdf_value is not None and markdown_value is not None and pdf_value == markdown_value}
        result['fields'].append(row)
        if not row['match']:
            result['findings'].append(pdf_label)
    section = md.split('## Anomalie e osservazioni', 1)[-1].split('##', 1)[0]
    reasons = [normalize(line[2:]) for line in section.splitlines() if line.startswith('- ')]
    flat = normalize(text)
    result['reason_count'] = len(reasons)
    result['reason_matches'] = sum(reason in flat for reason in reasons)
    dates = re.findall(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2})?', text)
    result['scope_dates_match'] = all(date in md for date in dates)
    excluded = re.search(r'Avvii LIGHT esterni esclusi: (\d+)', flat)
    result['scope_exclusions_match'] = not excluded or f'Avvii LIGHT esterni esclusi: {excluded.group(1)}' in normalize(md)
    partial = 'Alcuni eventi PHD2 non sono attribuibili' in flat
    result['partial_event_note_match'] = not partial or 'Eventi PHD2 con attribuzione incerta' in md
    if result['reason_matches'] != result['reason_count']: result['findings'].append('anomaly notes')
    for key in ('scope_dates_match', 'scope_exclusions_match', 'partial_event_note_match'):
        if not result[key]: result['findings'].append(key)
    if not result['identity_match']: result['findings'].append('identity')
    if not result['status_match']: result['findings'].append('status')
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--strict', action='store_true', help='Fail if any comparison finding is detected')
    args = parser.parse_args()
    rows = [compare(pdf, args.root) for pdf in sorted(args.root.rglob('*.pdf'))]
    summary = {'pairs':len(rows), 'fields':sum(len(r['fields']) for r in rows), 'field_matches':sum(f['match'] for r in rows for f in r['fields']), 'identity_matches':sum(r.get('identity_match',False) for r in rows), 'status_matches':sum(r.get('status_match',False) for r in rows), 'pairs_with_findings':sum(bool(r['findings']) for r in rows)}
    args.output.write_text(json.dumps({'scope':'Common KPI, identity and status comparison; not complete equivalence, reading order or PDF/UA certification.', 'summary':summary, 'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(summary))
    for row in rows:
        if row['findings']: print(row['session'],row['findings'])
    if args.strict and (not rows or summary['pairs_with_findings']): raise SystemExit(1)

if __name__ == '__main__':
    main()
