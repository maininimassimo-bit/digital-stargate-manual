"""Associate session-report table labels with their values in rendered HTML."""
import re

RAW_REVIEW_SESSIONS = {
    '2026-07-14_2026-07-15',
    '2026-07-15_2026-07-16',
    '2026-07-16_2026-07-17',
}
RAW_NOTE = (
    '<div role="note" data-session-raw-review>'
    '<strong>Verifica dei file originali.</strong> '
    'I log di questa sessione sono conservati. Alcune impronte dei file RAW '
    'non coincidono con quelle del manifest. Le differenze sono compatibili '
    'con una conversione dei terminatori di riga. '
    '<a tabindex="0" href="../../../../../project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/'
    '#q3-raw-01-sessioni-di-luglio">Consulta la verifica dei file RAW</a>.'
    '</div>'
)

KPI_TABLE = re.compile(
    r'(<table>\s*<thead>\s*<tr>\s*)<th>KPI</th>(\s*)'
    r'<th style="text-align: right;">Valore</th>'
    r'(\s*</tr>\s*</thead>\s*<tbody>)(.*?)(</tbody>\s*</table>)',
    re.DOTALL,
)
ROW_LABEL = re.compile(r'(<tr>\s*)<td>(.*?)</td>', re.DOTALL)
INDEX_TABLE = re.compile(
    r'(<table>\s*<thead>\s*<tr>\s*<th>Sessione</th>.*?</thead>\s*<tbody>)'
    r'(.*?)(</tbody>\s*</table>)',
    re.DOTALL,
)
INDEX_ROW = re.compile(r'<tr>\s*<td><code>(\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2})</code></td>.*?</tr>', re.DOTALL)


def add_kpi_headers(match):
    body = ROW_LABEL.sub(r'\1<th scope="row">\2</th>', match.group(4))
    return (
        match.group(1) + '<th scope="col">KPI</th>' + match.group(2)
        + '<th scope="col" style="text-align: right;">Valore</th>'
        + match.group(3) + body + match.group(5)
    )


def add_index_row(match):
    session = match.group(1)
    row = match.group(0).replace(
        f'<td><code>{session}</code></td>', f'<th scope="row"><code>{session}</code></th>', 1
    )
    row = re.sub(r'<a href="([^"]+)">Apri</a>', rf'<a tabindex="0" href="\1" aria-label="Apri report HTML sessione {session}">Apri</a>', row, count=1)
    return re.sub(r'<a href="([^"]+)">PDF</a>', rf'<a tabindex="0" href="\1" aria-label="PDF sessione {session}">PDF</a>', row, count=1)


def add_index_headers(match):
    header = match.group(1).replace('>Markdown</th>', '>HTML</th>').replace('<th>', '<th scope="col">')
    header = header.replace('<table>', '<table aria-label="Report delle sessioni" data-session-index>')
    table = header + INDEX_ROW.sub(add_index_row, match.group(2)) + match.group(3)
    return ('<div data-static-scroll role="region" tabindex="0" '
            'aria-label="Scorrimento orizzontale dei report con le frecce sinistra e destra">'
            + table + '</div>')


def on_page_content(html, *, page, **kwargs):
    source = page.file.src_uri
    if source == 'session-reports/index.md':
        note = (
            '<p data-session-format-note><strong>Come leggere i report.</strong> '
            'Scegli Apri nella colonna HTML per consultare le tabelle con un lettore di schermo. '
            'I PDF storici possono essere privi di struttura accessibile.</p>'
            '<p>Le diciture «RAW conservati» e «Log originali conservati» indicano la conservazione '
            'dei file. Per le sessioni iniziate il 14, 15 e 16 luglio 2026 la verifica delle impronte '
            'ha rilevato differenze compatibili con una conversione dei terminatori di riga. '
            '<a tabindex="0" href="../project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/">'
            'Consulta la verifica dei file di luglio</a>.</p>'
        )
        return INDEX_TABLE.sub(lambda m: note + add_index_headers(m), html, count=1)
    if source.startswith('session-reports/') and source.endswith('/report-sessione.md'):
        session = source.split('/')[-2]
        if session in RAW_REVIEW_SESSIONS and 'data-session-raw-review' not in html:
            html = html.replace('</h1>', '</h1>' + RAW_NOTE, 1)
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}', session):
            return KPI_TABLE.sub(
                lambda m: add_kpi_headers(m).replace(
                    '<table>', f'<table aria-label="KPI della sessione {session}">', 1
                ), html, count=1
            )
        return KPI_TABLE.sub(add_kpi_headers, html, count=1)
    return html
