"""Read-only comparison of common session-report fields in PDF and Markdown."""
import argparse
import hashlib
from datetime import datetime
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

def scope_checks(text, md, metrics, manifest, relative):
    """Check both representations independently, not just shared substrings."""
    nina = metrics['nina']
    scope = nina['acquisition_scope']
    start, end = scope['start_local'], scope['end_local']
    zone, method = scope['timezone_id'], scope['method_version']
    excluded = scope['excluded_light_starts']
    source = json.loads(manifest.decode('utf-8-sig'))
    pdf, markdown = normalize(text), normalize(md)
    technical = nina['light_started'] == 0 and nina['light_completed'] == 0
    partial = metrics['phd2']['event_attribution']['state'] == 'PARTIAL'
    def once(value, phrase):
        return value.count(phrase) == 1

    def wall(value):
        return datetime.fromisoformat(value).replace(tzinfo=None)

    return {
        'manifest_match': (
            metrics['session_id'] == source['session_id'] == relative.name
            and scope['manifest_path'] == f'data/sessions/{relative.as_posix()}/manifest.json'
            and hashlib.sha256(manifest).hexdigest() == scope['manifest_sha256']
            and source['timezone_id'] == zone
            and wall(start) == wall(source['start_local']) and wall(end) == wall(source['end_local'])
            and wall(start) < wall(end)
        ),
        'scope_method_match': (
            once(pdf, f'Metodo {method}. Finestra manifest:')
            and once(markdown, f"Metodo: `{method}`; manifest: `{scope['manifest_path']}`.")
        ),
        'scope_dates_match': (
            once(pdf, 'Finestra manifest:') and once(markdown, 'Finestra dichiarata:')
            and once(pdf, f'Finestra manifest: {start} - {end} ({zone}). Avvio incluso, fine esclusa;')
            and once(markdown, f'Finestra dichiarata: {start} → {end} ({zone}); inizio incluso, fine esclusa.')
            and scope['interval'] == 'START_INCLUSIVE_END_EXCLUSIVE'
        ),
        'scope_exclusions_match': all(
            once(value, 'Avvii LIGHT esterni esclusi:') and once(value, f'Avvii LIGHT esterni esclusi: {excluded}.')
            for value in (pdf, markdown)
        ),
        'retention_wording_match': once(pdf, 'RAW conservati.') and once(markdown, 'Log originali conservati.'),
        'partial_event_note_match': (
            pdf.count('Alcuni eventi PHD2 non sono attribuibili') == int(partial)
            and markdown.count('Eventi PHD2 con attribuzione incerta') == int(partial)
        ),
        'technical_note_match': all(
            value.count('Pacchetto tecnico senza nuove acquisizioni LIGHT') == int(technical)
            for value in (pdf, markdown)
        ),
    }


def compare(pdf, root, sessions=Path("data/sessions")):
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
    relative = pdf.parent.relative_to(root)
    folder = sessions / relative
    metrics = json.loads((folder / 'normalized/session-metrics.json').read_text(encoding='utf-8-sig'))
    checks = scope_checks(text, md, metrics, (folder / 'manifest.json').read_bytes(), relative)
    checks['reasons_match_source'] = reasons == [normalize(reason) for reason in metrics['severity_reasons']]
    checks['status_matches_source'] = bool(status and normalize(status.group(1)) == metrics['severity'])
    result.update(checks)
    result['findings'].extend(key for key, ok in checks.items() if not ok)
    if result['reason_matches'] != result['reason_count']: result['findings'].append('anomaly notes')
    if not result['identity_match']: result['findings'].append('identity')
    if not result['status_match']: result['findings'].append('status')
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--strict', action='store_true', help='Fail if any comparison finding is detected')
    parser.add_argument('--sessions', type=Path, default=Path('data/sessions'))
    args = parser.parse_args()
    missing = [p.relative_to(args.root).as_posix() for p in sorted(args.root.rglob('report-sessione.md'))
               if not (p.parent / f'Report_Sessione_{p.parent.name}.pdf').is_file()]
    rows = [compare(pdf, args.root, args.sessions) for pdf in sorted(args.root.rglob('*.pdf'))]
    summary = {'pairs':len(rows), 'fields':sum(len(r['fields']) for r in rows), 'field_matches':sum(f['match'] for r in rows for f in r['fields']), 'identity_matches':sum(r.get('identity_match',False) for r in rows), 'status_matches':sum(r.get('status_match',False) for r in rows), 'pairs_with_findings':sum(bool(r['findings']) for r in rows)}
    summary['missing_pdf'] = missing
    args.output.write_text(json.dumps({'scope':'Common KPI, identity and status comparison; not complete equivalence, reading order or PDF/UA certification.', 'summary':summary, 'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(summary))
    for row in rows:
        if row['findings']: print(row['session'],row['findings'])
    if args.strict and (not rows or missing or summary['pairs_with_findings']): raise SystemExit(1)

if __name__ == '__main__':
    main()
