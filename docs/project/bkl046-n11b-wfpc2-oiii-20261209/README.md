# BKL‑046 · Confronto delle mappe WFPC2 F656N e F502N su N11B

Sono state acquisite da MAST le due pose F502N `u3me0103r` e `u3me0104r` della visita 6698. Gli header confermano due esposizioni da 600 s. Sul supporto comune alle quattro pose WFPC2, 77 aperture del reticolo e il centro scientifico soddisfano la soglia di copertura. La correlazione di rango tra le intensità delle due passabande sulle aperture comuni è 0,706–0,812. [Identificazione delle pose e contesto scientifico](https://iopscience.iop.org/article/10.1086/368141/pdf#page=8)

| Termine aggiunto al piano | RMS medio F660N nei 32 confronti appaiati |
|---|---:|
| Nessuno | 0,119–0,170 |
| Intensità F656N, centrata su Hα | 0,041–0,074 |
| Intensità F502N, centrata su [O III] | 0,105–0,191 |
| Entrambe | 0,045–0,068 |

F656N supera F502N in tutti i confronti F660N. Aggiungere F502N a F656N migliora 12 confronti su 32. In F658N l'aggiunta non dà un vantaggio sistematico rispetto al piano. Le unità dell'RMS sono frazioni della mediana ACS visita 01 nelle aperture comuni di ciascuna durata di addestramento. [Controllo precedente con le sole pose F656N](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/7da935ba723e8333639c5695418da121e8b8c8fd)

Il risultato distingue le due morfologie di banda al netto del piano spaziale, sulle stesse aperture. I filtri comprendono anche contributi diversi dalle righe dominanti. Il fit non costituisce una misura di abbondanza, un flusso assoluto o una determinazione dell'origine dello scarto.

I FITS F502N esatti sono nelle due copie dell'archivio riportate in `fonti-archiviate.json`. Il verificatore rilegge le impronte delle quattro pose WFPC2 e delle misure ACS, oltre al protocollo.
