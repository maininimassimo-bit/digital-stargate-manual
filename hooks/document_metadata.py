"""Build descriptive metadata from visible document headings, never body text."""
import html
import json
from pathlib import Path
import re

FOLDERS = ('architecture/', 'project/', 'chapters/', 'developer/', 'operations/',
           'releases/', 'session-reports/', 'ui/')

# Keep generated reports and retired views untouched on disk.
EDITORIAL = {
    'project/bkl046-conoscenza-decam-mgc-20261210/BKL051-API-Probe-Chiusura-Nativa.md': (
        'Esito della prova nativa API di BKL-051 su DSG-Shared con PixInsight 1.9.6 build 1719, verifica dei callback e rifiuto della vista contraffatta.'),
    'operations/incidents/index.md': (
        'Registro degli incidenti di Digital StarGate con data, stato documentato, azioni previste e collegamenti alle schede di diagnosi.'),
    'operations/lte-manciano-2026-12-17/audit-v11.md': (
        'Audit del router RUT955 a Manciano del 17 dicembre 2026. Trascrizione della prova Dual SIM e della configurazione finale di commutazione automatica.'),
    'operations/lte-manciano-2026-12-17/relazione-v10.md': (
        'Relazione tecnica LTE di Manciano del 17 dicembre 2026. Analisi delle misure radio, della trasmissione in uplink e della continuità del controllo remoto.'),
    'operations/lte-manciano-2026-12-17/riepilogo-v10.md': (
        'Riepilogo tecnico del 17 dicembre 2026 per la rete 4G di Manciano. Decisione preliminare su antenna MIMO, cavi, supporto e puntamento.'),
    'pixinsight-pilot-check/index.md': (
        'Pagina riservata alla verifica di accesso del pilota PixInsight P4. '
        'La prova non carica fotografie e non avvia elaborazioni.'),
    'pixinsight-pilot-p6-check/index.md': (
        'Resoconto del collaudo isolato P6 del pilota PixInsight, con riferimenti al dossier '
        'di accettazione e ai limiti della prova conclusa.'),
    'operations/lte-manciano-2026-12-17/index.md': (
        'Consulta lo studio della connettività LTE a Manciano, le misure radio e i riferimenti all’audit del router e alla prova con due SIM.'),
    'analytics/configuration-summary.md': (
        'Consulta le configurazioni dello storico osservativo di Digital StarGate e identifica telescopio e strumentazione associati alle sessioni.'),
    'analytics/dashboard.md': (
        'Confronta indicatori aggregati, andamento mensile, oggetti osservati e configurazioni nella dashboard delle sessioni scientifiche di Digital StarGate.'),
    'analytics/dashboard-integrated.md': (
        'Scopri come lo storico consolidato alimenta la dashboard e accedi alle viste operative di Analytics e alla validazione delle sessioni.'),
    'analytics/history-validation.md': (
        'Esamina lo schema dello storico, il numero di sessioni controllate, gli errori e gli avvisi emersi dalla validazione dei dati.'),
    'appendices/dati-da-validare.md': (
        'Consulta l’elenco dei dati da confermare per il manuale, dai dispositivi e dalle alimentazioni alle versioni software e firmware.'),
    'appendices/registro-revisioni.md': (
        'Ripercorri le revisioni del manuale Digital StarGate per versione, data, contenuto aggiornato e stato della revisione.'),
    'repository-analytics/index.md': (
        'La vista Repository Analytics è stata ritirata. Trova i collegamenti al catalogo documentale, alla roadmap e ai registri di progetto.'),
    'repository-intelligence/index.md': (
        'La vista Repository Intelligence è stata ritirata. Consulta le fonti aggiornate per le decisioni, il backlog e la ricerca per dominio.'),
    'scientific-platform/intelligence.md': (
        'Esplora la ricostruzione storica della pipeline scientifica di Digital StarGate, le fasi di gestione dei dati e le evidenze disponibili.'),
    'bkl042-advisory/index.md': (
        'Esamina fonti e limiti delle raccomandazioni simulate dell’Observatory Assistant. La dimostrazione usa dati sintetici e non esegue azioni.'),
    'scientific-photo-upload/index.md': (
        'Aggiungi una foto e il relativo flusso di elaborazione da sessioni importate o storiche. Verifica l’anteprima prima di pubblicarla.'),
}

LIMIT = 170
SKIP = {'purpose', 'scope', 'objective', 'scopo', 'obiettivo', 'status', 'stato',
        'introduction', 'introduzione', 'summary', 'indice', 'overview', 'sintesi'}
UNSUITABLE = re.compile(
    r'[«»<>@"{}\\|]|://|www\.|(?:^|\s)/(?!\s)|\b[0-9a-f]{12,}\b|'
    r'\b(?:\d{1,3}\.){3}\d{1,3}\b|[\x00-\x1f\u202a-\u202e\u2066-\u2069]', re.I)


def archive_entries(pairs):
    entries = {}
    for source, text in pairs:
        if (source in entries or source in EDITORIAL or not source.startswith(('architecture/', 'project/'))
                or not source.endswith('.md') or '..' in source.split('/')):
            raise ValueError(f'Unexpected archive path: {source}')
        if not isinstance(text, str) or not text.strip() or len(text) > LIMIT or UNSUITABLE.search(text):
            raise ValueError(f'Invalid archive description: {source}')
        entries[source] = text
    return entries


ARCHIVE = json.loads(Path(__file__).with_name('archive_descriptions.json').read_text(encoding='utf-8'),
                     object_pairs_hook=archive_entries)


def clean(text, *, numbered=False, chapter=False):
    # TOC titles may contain inline markup. Reject it instead of copying HTML.
    text = html.unescape(text)
    if UNSUITABLE.search(text):
        return ''
    if numbered:
        text = re.sub(r'^\s*\d{1,2}(?:\.\d+)*[.)]\s+', '', text)
        if chapter:
            text = re.sub(r'^\s*\d{1,2}(?:\.\d+)+\s+', '', text)
    return ' '.join(text.split()).strip(' .:')


def summary(title, topics):
    quoted = [f'«{topic}»' for topic in topics]
    sections = ', '.join(quoted[:-1]) + ' e ' + quoted[-1] if len(quoted) > 1 else quoted[0]
    return f'{title}. Il documento include {sections}.'


def description(toc, *, chapter=False):
    roots = list(toc)
    if len(roots) != 1 or roots[0].level != 1:
        return None
    title = clean(roots[0].title)
    if not 10 <= len(title) <= 115:
        return None
    topics = []
    for item in roots[0].children:
        if item.level != 2:
            continue
        topic = clean(item.title, numbered=True, chapter=chapter)
        if not 5 <= len(topic) <= 70 or topic.casefold() in SKIP:
            continue
        if topic.casefold() in title.casefold() or topic in topics:
            continue
        candidate = summary(title, topics + [topic])
        if len(candidate) <= LIMIT:
            topics.append(topic)
        if len(topics) == 3:
            break
    if len(topics) < 2:
        return None
    return summary(title, topics)


# Only rewrite published anchors. Preserve the archived Markdown and scientific evidence.
_ZTF_API = 'https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html'
_ZTF_DR6 = 'https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr06/src/dr06.html'
_AAVSO_GUIDE = (
    'https://archive.aavso.org/index.php/how-report-new-variable-star-discoveries',
    'https://archive.aavso.org/how-report-new-variable-star-discoveries/',
)
_IAU_EPOCH = 'project/BKL-051-S1-EPOCH-MODEL-2026-10-08.md'
_PUBLISHED_LINKS = {
    _IAU_EPOCH: ('https://iauarchive.eso.org/public/themes/measuring/',
                 'https://syrte.obspm.fr/IAU_resolutions/Res_IAU2012_B2.pdf'),
    'project/BKL-051-S1-FEASIBILITY-AND-CONTRACT-2026-10-07.md': _AAVSO_GUIDE,
    'project/BKL-051-SCIENTIFIC-TRANSIENT-CANDIDATES-2026-10-07.md': _AAVSO_GUIDE,
    **{f'project/bkl046-ztf-m20-{name}-20261208/README.md': (_ZTF_API + '#cutouts', _ZTF_API)
       for name in ('complete-frozen-cohort', 'final-dark-control', 'frozen-recovery')},
    'project/bkl046-ztf-m20-gaussian-seeing-sensitivity-20261208/README.md':
        (_ZTF_DR6 + '#caveats', _ZTF_DR6 + '#10'),
    'project/bkl046-ztf-m20-irsa-center-psf-20261208/README.md':
        (_ZTF_DR6 + '#fileproducts', _ZTF_DR6 + '#8'),
}


def on_page_content(html, *, page, **kwargs):
    correction = _PUBLISHED_LINKS.get(page.file.src_uri)
    if correction:
        original, target = correction
        if page.file.src_uri == _IAU_EPOCH:
            html = html.replace(f'<a href="{original}">', f'<a href="{target}">IAU B2 (2012, PDF, 105 KiB) - ')
        else:
            html = html.replace(f'<a href="{original}"', f'<a href="{target}"')
    if 'description' not in page.meta:
        source = page.file.src_uri
        text = EDITORIAL.get(source) or ARCHIVE.get(source)
        if text is None and source.startswith(FOLDERS):
            text = description(page.toc, chapter=source.startswith('chapters/'))
        if text:
            page.meta['description'] = text
    return html


# These files bypass the Markdown renderer. Add metadata only to the build copy.
LTE_DEMO = 'operations/lte-manciano-2026-12-17/FA-demo.html'
STANDALONE = {
    LTE_DEMO: (
        'Dimostrazione offline della rete di Manciano con dati sintetici. Filtra le misure LTE per SIM e fascia oraria senza collegarti alla rete operativa.'),
    'analytics/dashboard.html': (
        'Dashboard storica di Digital StarGate con andamento mensile, oggetti osservati, '
        'distribuzione dei filtri e prestazioni per configurazione.'),
    'operations/lte-manciano-2026-12-17/Mappa-BTS-Manciano.html': (
        'Mappa interattiva delle stazioni radio base candidate per lo studio della '
        'connettività LTE dell’osservatorio di Manciano.'),
}
NOT_FOUND = 'Pagina non trovata. Torna alla pagina principale di Digital StarGate o cerca il documento nel portale.'


def standalone_tag(text):
    return ('<meta name="description" content="' + html.escape(text) + '">\n').encode('utf-8')


def on_files(files, **kwargs):
    for path, text in STANDALONE.items():
        file = files.get_file_from_path(path)
        if file is None:
            continue
        data = file.content_bytes
        head, end, rest = data.partition(b'</head>')
        # The offline demo omits both head tags. Insert before the title, never at EOF.
        if not end and path == LTE_DEMO and data.count(b'<title>') == data.count(b'</title>') == 1:
            head, end, rest = data.partition(b'<title>')
        if not end or re.search(rb'''<meta\b[^>]*\bname\s*=\s*["']?description\b''', data if path == LTE_DEMO else head, re.I):
            continue
        if end == b'<title>' or head.count(b'</title>') == 1:
            file.content_bytes = head + standalone_tag(text) + end + rest
    return files


def on_post_template(output, *, template_name, config, **kwargs):
    if template_name != '404.html' or not config.site_description:
        return output
    default = f'<meta name="description" content="{html.escape(config.site_description)}">'
    return output.replace(default, f'<meta name="description" content="{html.escape(NOT_FOUND)}">', 1)
