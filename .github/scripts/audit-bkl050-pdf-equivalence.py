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

# Reviewed wording in the July-October archive. Changes require a semantic review.
PDF_NOTES = (
    'Nota: l RMS PHD2 usa gli scarti grezzi RA/DEC convertiti con la scala pixel del segmento; il settling e escluso e STAR_SATURATED (ErrorCode 1) e incluso ma tracciato separatamente.',
    'Nota: i valori SQM provengono dalla proiezione canonica della sessione; n/d indica telemetria SQM non disponibile. La telemetria SQM e scientifica e non costituisce Safety Authority.',
    'Nota: lo stato meteo Unsafe dell intera finestra e informativo fino alla correlazione con sequenza attiva e cupola aperta.',
)
MARKDOWN_NOTES = (
    '- Le esposizioni tecniche non sono conteggiate come pose LIGHT fallite.',
    '- I segmenti PHD2 indicano avvii/arresti della guida e non sono automaticamente anomalie.',
    '- L RMS PHD2 usa RARawDistance e DECRawDistance, convertiti in arcsec con la scala pixel dichiarata in ciascun segmento.',
    '- I campioni PHD2 durante il settling sono esclusi; ErrorCode 0 e STAR_SATURATED (1) sono inclusi nel calcolo RMS e i saturi restano tracciati separatamente.',
    '- I valori SQM minimo, medio e massimo provengono dalla proiezione canonica della sessione; `n/d` indica che la sessione non dispone di telemetria SQM storicizzata.',
    '- La telemetria SQM e scientifica e non costituisce Safety Authority.',
    '- Lo stato meteo Unsafe della finestra completa e informativo; la correlazione con sequenza attiva e cupola aperta sara introdotta nella versione successiva.',
)

def method_checks(text, md):
    flat = normalize(text)
    section = md.split('## Note metodologiche')
    notes = re.search(r'Nota: .*?(?= Alcuni eventi PHD2| Attribuzione temporale|$)', flat)
    return {
        'pdf_method_notes': flat.count('Nota:') == len(PDF_NOTES)
                            and bool(notes and notes.group() == ' '.join(PDF_NOTES)),
        'markdown_method_notes': len(section) == 2 and
            normalize(section[1].split('##', 1)[0]) == ' '.join(MARKDOWN_NOTES),
    }


def profile_value(text, expected):
    # A repeated table heading is valid only at an actual PDF page boundary.
    body = re.sub(r'\n?\fKPI Valore\n', '\n', text)
    if any(len(re.findall('^' + label + ' ', body, re.M)) != 1
           for label in ('Profili PHD2', 'Campioni guida validi')):
        return None
    blocks = re.findall(r'^Profili PHD2[ \t]+(.+?)\nCampioni guida validi ', body, re.M | re.S)
    if len(blocks) != 1 or not expected:
        return None
    lines = [normalize(line) for line in blocks[0].splitlines()]
    if not all(lines):
        return None
    # A wrap can break a word or replace a space. Preserve all intra-line spaces.
    pattern = r' ?'.join(re.escape(line) for line in lines)
    match = re.fullmatch(pattern, expected)
    return match.group() if match else None


def matches_acquisition_manifest(relative, manifest, expected):
    digest = hashlib.sha256(manifest).hexdigest()
    if relative.as_posix() != '2026/08/2026-08-31_2026-09-01':
        return digest == expected
    # AP-014: verify the original bytes even after Analytics refresh. Reverse this
    # exact envelope and require the complete original byte digest.
    if digest != '6fb820563f9d41076f91a6136582adb24d2522759642d72f32b3ef5d6142c6d0':
        return False
    prefix, block = manifest.split(b'  "historical_derivatives": [\n', 1)
    declaration = block.split(b'      "declaration": ', 1)[1].split(b'\n', 1)[0]
    files = b'  "files": [\n'
    original = prefix + files + b'    ' + declaration + b',\n' + block.split(files, 1)[1]
    historical = hashlib.sha256(original).hexdigest()
    return (historical == 'fd50fd530535b7fe8c1218588572ac1d9c5649c0971500b1d0b877b836349052'
            and expected in (historical, digest))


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
            and matches_acquisition_manifest(relative, manifest, scope['manifest_sha256'])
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
    pages = [page.extract_text() or '' for page in PdfReader(pdf).pages]
    text = '\n'.join(pages)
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
        if pdf_label == 'Profili PHD2':
            pdf_value = profile_value('\f'.join(pages), markdown_value)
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
    checks.update(method_checks(text, md))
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
    summary['method_note_pairs'] = sum(r.get('pdf_method_notes', False) and
                                       r.get('markdown_method_notes', False) for r in rows)
    summary['missing_pdf'] = missing
    args.output.write_text(json.dumps({'scope':'Common KPI, identity, status and reviewed method notes; not complete equivalence, reading order or PDF/UA certification.', 'summary':summary, 'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(summary))
    for row in rows:
        if row['findings']: print(row['session'],row['findings'])
    if args.strict and (not rows or missing or summary['pairs_with_findings']): raise SystemExit(1)

if __name__ == '__main__':
    main()
