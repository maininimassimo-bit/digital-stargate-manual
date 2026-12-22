"""Label reviewed Markdown tables without changing the LTE, dashboard and incident records."""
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
    'HA': {
        'SIM': 'Campioni e valori mediani del segnale per SIM',
        'Voce': 'Proposte H-B e prove di accettazione',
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

INCIDENTS = {
    'operations/incidents/index.md': {
        ('Data', 'Incidente', 'Stato', 'Azione prevista'): ('Registro degli incidenti', 1),
    },
    'operations/incidents/INC-20261222-EAGLE3.md': {
        ('Ora locale CET', 'DHCP', 'Prima risposta TCP 3389', 'Ultima risposta TCP 3389', 'Esito'):
            ('Cronologia delle prove di rete EAGLE3', 0),
        ('Riscontro da cercare', 'Decisione'): ('Riscontri e decisioni per EAGLE3', 0),
        ('Campo', 'Valore'): ('Scheda operativa EAGLE3', 0),
    },
}

PREFIX = 'operations/lte-manciano-2026-12-17/'
TABLE = re.compile(r'<table>\s*<thead>\s*<tr>(.*?)</tr>\s*</thead>\s*<tbody>(.*?)</tbody>\s*</table>', re.S)
CELL = re.compile(r'<td([^>]*)>(.*?)</td>', re.S)


def on_page_content(html, *, page, **kwargs):
    source = page.file.src_uri
    # Keep the original document links in native order on WebKit as well.
    if source in {PREFIX + name + '.md' for name in ('audit-v11', 'profili', 'relazione-v10', 'riepilogo-v10')}:
        html = html.replace('<a href="', '<a tabindex="0" href="')
    dashboard = source == 'analytics/dashboard.md'
    incident = INCIDENTS.get(source)
    if incident:
        labels = incident
    elif dashboard:
        labels = {
            '#': 'Ore di integrazione per target',
            'Configurazione': 'Prestazioni per configurazione',
            'Sessione': 'Ultime sessioni osservative',
        }
    elif source.startswith(PREFIX) and source.endswith('.md'):
        labels = LABELS.get(source[len(PREFIX):-3])
    else:
        return html
    if not labels:
        return html

    def annotate(match):
        header, body = match.groups()
        headings = re.findall(r'<th[^>]*>(.*?)</th>', header, re.S)
        if incident:
            if tuple(headings) not in incident:
                return match.group()
            label, key = incident[tuple(headings)]
        elif (source == PREFIX + 'TerB.md' and len(headings) == 4
                and re.fullmatch(r'Backup delle [0-9]{2}\.[0-9]{2}\.[0-9]{2} CET', headings[0])
                and headings[1:] == ['Totale osservato', 'Giorni con righe', 'Limite configurato']):
            label = 'Monitoraggio dei consumi e dei limiti per ciclo SIM'
        elif headings and headings[0] in labels:
            label = labels[headings[0]]
        else:
            return match.group()
        if not incident:
            key = 1 if headings[0] in ('Priorità', '#') else 0
        if dashboard and headings[1:2] != [{'#': 'Target', 'Configurazione': 'Telescopio',
                                            'Sessione': 'Configurazione'}[headings[0]]]:
            return match.group()
        if headings[0] == 'Priorità' and headings[1:2] != ['Azione proposta']:
            return match.group()
        header = re.sub(r'<th(?=[ >])', '<th scope="col"', header)

        # A row header to the right of a priority or rank needs explicit associations.
        prefix = 'dsg-incident' if incident else ('dsg-target' if dashboard else 'dsg-action')
        if key:
            columns = iter(range(len(headings)))
            header = re.sub(r'<th scope="col"', lambda _: f'<th scope="col" id="{prefix}-col-{next(columns)}"', header)
        row_number = 0

        def mark_row(row):
            nonlocal row_number
            cells = list(CELL.finditer(row[0]))
            if (dashboard and len(cells) == 1
                    and cells[0][1] == f' colspan="{len(headings)}" class="dsg-empty-cell"'):
                return row[0]
            if len(cells) != len(headings):
                raise ValueError(f'Unexpected table structure in {source}')
            if key:
                row_id = f'{prefix}-row-{row_number}'
                row_number += 1
                indices = iter(range(len(cells)))

                def associate(match):
                    i = next(indices)
                    if i == key:
                        return f'<th scope="row" id="{row_id}"{match[1]}>{match[2]}</th>'
                    return f'<td headers="{prefix}-col-{i} {row_id}"{match[1]}>{match[2]}</td>'

                return CELL.sub(associate, row[0])
            cell = cells[key]
            return (row[0][:cell.start()] + '<th scope="row"' + cell[1] + '>'
                    + cell[2] + '</th>' + row[0][cell.end():])

        body = re.sub(r'<tr>.*?</tr>', mark_row, body, flags=re.S)
        if source == PREFIX + 'index.md' and headings == ['Documento', 'File']:
            body = re.sub(r'<a href="([^"]+)">', r'<a tabindex="0" href="\1">', body)
        marker = 'data-executive-records' if dashboard else 'data-lte-records'
        if incident:
            marker = 'data-incident-records'
        table = (f'<table aria-label="{label}" {marker}="true"><thead><tr>{header}</tr></thead>'
                f'<tbody>{body}</tbody></table>')

        if dashboard or (incident and len(headings) < 4):
            return table
        return (f'<div data-static-scroll role="group" tabindex="0" '
                f'aria-label="{label}. Scorri con le frecce sinistra e destra">{table}</div>')

    return TABLE.sub(annotate, html)
