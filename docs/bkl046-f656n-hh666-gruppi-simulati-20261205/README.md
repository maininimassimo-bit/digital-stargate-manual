# BKL-046 · Tre gruppi simulati per HH666–TR16

Il modello aggiunge alla sagoma UVIS nominale il varco di 1,2″, la mappatura approssimata sui due chip e la suddivisione congelata in blocchi da 96 pixel. Ripete la rotazione ogni 0,25° con entrambi i versi dell'asse X ed entrambi gli ordini dei chip. La WCS effettiva di TR16 e i pixel della posa riservata restano da verificare. [Geometria WFC3/UVIS STScI](https://hst-docs.stsci.edu/wfc3ihb/chapter-6-uvis-imaging-with-wfc3/6-4-uvis-field-geometry)

| Posa HH666 | Criterio di abbinamento | Orientamenti con almeno 20 in tutti e tre i gruppi, su 1.440 per scenario |
| --- | --- | ---: |
| icdha9ctq | Fra chip o sullo stesso chip | 0 |
| icdha9cwq | Fra chip ammesso | 32–68 |
| icdha9cwq | Stesso chip richiesto, sommando i due chip dopo l'abbinamento | 0–1 |

La migliore combinazione a parità di chip raggiunge 20/20/21 soltanto in due delle quattro convenzioni simulate, una volta per convenzione. L'esclusione per analisi su un singolo chip rimane distinta. Il risultato restringe il controllo da fare al rilascio, senza stimare la probabilità di successo o qualificare un trasferimento fra chip. Due esecuzioni hanno prodotto rapporti byte-identici. [Riscontro di sovrapposizione prima della suddivisione](../bkl046-f656n-hh666-sovrapposizione-orientamento-20261205/riscontro.json)
