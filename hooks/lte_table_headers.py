"""Label reviewed Markdown tables without changing the historical LTE records."""
import re

# First column heading to accessible name, per document. No positional matching.
LABELS = {
    'index': {
        'Campo': 'Dati dello studio LTE',
        'Documento': 'Documentazione e allegati LTE',
        'Rilevazione': 'Misure radio iniziali',
        'eNodeB': 'Posizioni stimate delle stazioni radio',
        'Candidato geografico': 'Siti candidati per la verifica sul campo',
        'Banda': 'Perdite di propagazione e raggi di Fresnel',
        'Punto candidato': 'Risultati delle simulazioni sul terreno',
        'Prodotto': 'Confronto delle antenne LTE',
        'Indicatore': 'Obiettivi del collaudo LTE',
    },
    'Audit-router-2026-12-17': {
        'Controllo': 'Rinnovo HTTPS e revisione del router',
        'Verifica': 'Esiti delle verifiche B2-A',
        'Ora locale': 'Cronologia degli interventi B1',
        'Regole nel file eventi': 'Regole di notifica ed eventi SIM',
        'ID': 'Piano originario del pacchetto B',
        'Parametro in SIM Management': 'Modifiche ai parametri di gestione SIM',
        'Rilevazione': 'Cronologia delle misure Dual SIM',
        'Punto': 'Posizioni stimate e distanze dalla cupola',
        'Parametro': 'Hardware e firmware del router',
        'Area': 'Configurazione rilevata e valutazione',
        'Priorità': 'Proposte per approvazione',
    },
    'B2B1': {
        'Verifica': 'Continuità e copie di sicurezza',
        'Data': 'Commutazioni ed eventi registrati',
        'SIM e fascia': 'Misure radio per SIM e fascia',
    },
    'Cbis': {
        'eNodeB': 'Campioni radio per stazione',
        'eNodeB / ECI di riferimento': 'Geolocalizzazione delle celle',
        'Ora CET': 'Cronologia dei controlli e del ripristino',
    },
    'E05': {
        'Scenario calcolato': 'Tempi del watchdog prima del comando di riavvio',
    },
    'FA': {
        'Ora': 'Verifiche di connettività dal router tramite RMS',
        'Evento': 'Condizioni proposte di apertura e rientro degli avvisi',
        'eNodeB': 'Campioni e qualità del segnale per stazione LTE',
    },
    'FB': {
        'Ora': 'Continuità dei servizi Starlink, RMS e OpenVPN',
        'Resolver e tipo': 'Tempi di risposta delle interrogazioni DNS',
    },
    'TerA': {
        'Ora': 'Misure di connettività sulla WAN cablata',
        'Segnale proposto': 'Segnali per recupero e monitoraggio',
    },
    'TerB': {
        'Ora': 'Cronologia della verifica SMS del 19 dicembre 2026',
        'Riscontro': 'Diagnosi dei consumi e della soglia SIM2',
        'Ordine nel registro persistente': 'Ricostruzione degli eventi di avvio',
        'Evento': 'Avvisi SMS abilitati per evento',
    },
    'Visita-Manciano': {'Ora e azione': 'Verifiche durante la visita a Manciano'},
    'WANplex': {
        'Domanda': 'Decisione proposta per WANplex',
        'Ora CET': 'Misure radio considerate per WANplex',
        'Modello e fonte': 'Confronto dei router',
        'Scenario su 30 giorni': 'Consumi mensili per scenario',
        'Offerta hardware': 'Budget incrementale per offerta',
        'Guasto': 'Rischi e contromisure WANplex',
        'Indicatore': 'Criteri di accettazione del progetto pilota',
    },
}

PREFIX = 'operations/lte-manciano-2026-12-17/'
TABLE = re.compile(r'<table>\s*<thead>\s*<tr>(.*?)</tr>\s*</thead>\s*<tbody>(.*?)</tbody>\s*</table>', re.S)
CELL = re.compile(r'<td([^>]*)>(.*?)</td>', re.S)


def on_page_content(html, *, page, **kwargs):
    source = page.file.src_uri
    if not source.startswith(PREFIX) or not source.endswith('.md'):
        return html
    labels = LABELS.get(source[len(PREFIX):-3])
    if not labels:
        return html

    def annotate(match):
        header, body = match.groups()
        headings = re.findall(r'<th[^>]*>(.*?)</th>', header, re.S)
        if (source == PREFIX + 'TerB.md' and len(headings) == 4
                and re.fullmatch(r'Backup delle [0-9]{2}\.[0-9]{2}\.[0-9]{2} CET', headings[0])
                and headings[1:] == ['Totale osservato', 'Giorni con righe', 'Limite configurato']):
            label = 'Monitoraggio dei consumi e dei limiti per ciclo SIM'
        elif headings and headings[0] in labels:
            label = labels[headings[0]]
        else:
            return match.group()
        key = 1 if headings[0] == 'Priorità' else 0
        if key and headings[1:2] != ['Azione proposta']:
            return match.group()
        header = re.sub(r'<th(?=[ >])', '<th scope="col"', header)

        def mark_row(row):
            cells = list(CELL.finditer(row[0]))
            if len(cells) != len(headings):
                raise ValueError(f'Unexpected table structure in {source}')
            cell = cells[key]
            return (row[0][:cell.start()] + '<th scope="row"' + cell[1] + '>'
                    + cell[2] + '</th>' + row[0][cell.end():])

        body = re.sub(r'<tr>.*?</tr>', mark_row, body, flags=re.S)
        return (f'<table aria-label="{label}" data-lte-records="true"><thead><tr>{header}</tr></thead>'
                f'<tbody>{body}</tbody></table>')

    return TABLE.sub(annotate, html)
