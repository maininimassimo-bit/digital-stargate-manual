# BKL-046 — Ricomposizione di una posa realmente satura di NGC104

Si usa la sorgente Gaia già associata nel programma ACS 17656, filtro F606W e gain 2. Il protocollo rilegge gli otto FITS della prova precedente, la mappa PAM, i centri e gli esiti congelati. Per la posa lunga da 150 s si usa come guida una delle due pose da 40 s e come riferimento l’altra, scambiandone i ruoli. Ogni posa è normalizzata al proprio tempo. Si stima la traslazione sulle ali, senza usare per la stima i pixel della scia full well. Il segnale sostituito deriva soltanto dalla guida.

Il confronto è su un supporto comune di 432 pixel su 441 per la posa FLT ammessa. Le quattro combinazioni guida/riferimento e anello di fondo riusano la stessa sorgente. Gli intervalli sono minimi e massimi osservati su queste combinazioni e non rappresentano intervalli di confidenza.

| Metodo | Errore di flusso con segno | RMS del residuo di gradiente al bordo, e⁻/s |
| --- | ---: | ---: |
| Somma diretta con scia | +2,83% – +3,61% | 283,50–286,84 |
| Raccordo netto | +3,06% – +7,20% | 141,62–154,92 |
| Coseno 1 px | +3,06% – +7,20% | 141,62–154,92 |
| Coseno 2 px | +0,54% – +3,58% | 83,88–86,56 |
| Coseno 3 px | −0,30% – +1,94% | 60,32–61,55 |

La somma diretta e i raccordi da 2 e 3 pixel restano entro il 5% in tutte le combinazioni misurabili. La sostituzione netta supera il limite con una guida. Uno degli spostamenti selezionati raggiunge il bordo della griglia di ricerca. Il risultato è quindi condizionato all’allineamento esplorato. Le versioni FLC ammettono solo 418 pixel e vengono respinte per il supporto. La seconda posa lunga resta esclusa secondo la verifica precedente.

Si tratta di una sorgente e di una sola posa lunga misurabile, con profilo puntiforme e regione di sostituzione fissata dal detector. Il risultato non fissa una larghezza generale di raccordo. Due esecuzioni hanno prodotto byte identici per il rapporto. Nessuna esecuzione PixInsight o chiusura scientifica.

- [STScI — risposta ACS oltre la saturazione](https://hst-docs.stsci.edu/acsdhb/chapter-4-acs-data-processing-considerations/4-7-generic-detector-and-camera-properties)
- [STScI — definizioni DQ CALACS](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-4-calacs-processing-steps)
