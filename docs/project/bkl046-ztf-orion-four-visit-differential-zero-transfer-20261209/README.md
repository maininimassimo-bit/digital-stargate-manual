# Orione e Cigno | Correzione differenziale stimata dalle altre tre visite

Il banco riproduce byte per byte la calibrazione di Orione sulle 79 stelle isolate. Nelle quattro divisioni spaziali, stima lo zero nominale nella visita di destinazione e la correzione di larghezza sulle stesse stelle di stima nelle altre tre visite. Le stelle isolate di verifica e le componenti delle 15 coppie sono disgiunte dalla calibrazione. Il confronto con il Cigno usa i risultati delle 21 coppie già misurate con la stessa regola temporale.

| Campo | Larghezza | Visite migliorate rispetto allo zero comune della stessa larghezza | Visite migliorate rispetto alla larghezza nominale 1,00 | Variazione mediana fra visite rispetto alla larghezza nominale |
| --- | ---: | ---: | ---: | ---: |
| Cigno | 0,90 | 4/4 | 4/4 | −0,00775 mag |
| Orione | 0,90 | 4/4 | 1/4 | +0,00360 mag |
| Cigno | 1,10 | 2/4 | 0/4 | +0,01382 mag |
| Orione | 1,10 | 4/4 | 2/4 | +0,00061 mag |

Ogni valore per visita usa la mediana delle quattro mediane di scarto assoluto del totale delle coppie. La correzione migliora le isolate rispetto allo zero comune in 4 visite su 4 nei due campi, a entrambe le larghezze. Per le coppie, la scelta della larghezza dipende dal campo. Il confronto è descrittivo. In Orione il campione contiene una sola coppia nella fascia 2–3″, sotto la soglia già fissata di tre. Il risultato non qualifica il trasferimento tra campi o il flusso assoluto.

Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine Orion-Poisson-GLS/fonti, Orion-PSF-Stelle-Reali, M20-Coppie-PS1-Donatori-Zero-Differenziale e un nuovo output. Il protocollo fissa i rapporti Orion e Cigno usati dal programma. [Risultato Cigno](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/45ddb42cbd7c3d5b838afc3f85ca8c71685100a9) · [Copertura Orione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e994b7477ae6eb21534f566549c8809fa97e0d46)
