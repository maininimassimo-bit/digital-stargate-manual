# BKL-046 · Controllo MUSE con esposizioni più brevi a 30 Doradus

Sono stati scaricati e verificati sei ritagli ESO SODA. Si confrontano i medesimi 25 punti celesti attorno al pixel MUSE [224,288] con il cubo A826. In ciascuna delle due pose del campo A corrispondono a 25 spaxel distinti con dati e varianze validi. Si ripete la sottrazione lineare del continuo con le stesse finestre. [Serie di osservazioni MUSE](https://doi.org/10.1051/0004-6361/201732084) · [Servizio di ritaglio ESO](https://support.eso.org/en-GB/kb/articles/asp-cut-out-service)

| Prodotto | Integrazione | Spaxel sotto il continuo a 6568,74 Å |
| --- | ---: | ---: |
| A818 | 36,8 s | 0/25 |
| A785 | 220,6 s | 0/25 |
| A826 | 2206,6 s | 25/25 |

Il minimo centrale del cubo A826 non si riproduce nelle due pose più brevi della stessa serie. È quindi dimostrata una dipendenza dal prodotto sul campione. Restano da distinguere saturazione, riduzione, combinazione delle esposizioni e altri effetti strumentali. Quel minimo non costituisce da solo evidenza di una struttura astrofisica stabile.

Le pose più brevi C003 e C037 coprono ciascuna il 43,7% dell'anello con DATA e STAT validi fra 6540 e 6600 Å. L'unione dei sei ritagli copre tutto l'anello prima dell'incrocio con le immagini e le loro maschere. L'incrocio e la verifica della scala fra campi restano da eseguire. Nessuna prova PixInsight.

Per riprodurre usare verifica.py con cartella dei ritagli, runtime Python con Astropy e NumPy e radice dell'archivio coordinatore. I sei FITS verificati sono su H:.
