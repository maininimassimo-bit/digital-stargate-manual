# BKL-046 · Confronto delle coordinate DQ fra WFC3 12698 e 12333

Ho fissato le tre coordinate trovate nel programma 12698, quindi ho interrogato il bit DQ 16 nelle 120 pose del programma 12333. Le due campagne non condividono pose. Il 12333 è cronologicamente precedente al programma da cui provengono le coordinate. Il confronto resta retrospettivo. [Selezione 12698](../bkl046-wfc3-grw70-12698-detector-dq-recurrence-v1/README.md) · [Protocollo](protocollo.json)

| Chip e coordinate fisiche a base zero | Pose marcate su 60 | Visite marcate su 10 | Pose marcate nel nucleo respinto |
| --- | ---: | ---: | ---: |
| UVIS1 (245, 1792) | 60 | 10 | 0 |
| UVIS1 (248, 1789) | 6 | 1 | 0 |
| UVIS2 (258, 258) | 12 | 2 | 3 |

Il primo pixel è marcato in tutte le pose che lo coprono in entrambe le campagne. Per gli altri due, la frequenza cambia da 4 visite su 6 nel 12698 a 1 e 2 su 10 nel 12333. Entro ogni visita, il flag è concorde fra le pose disponibili. Nei 48 nuclei respinti del 12333 tre pose contengono una delle tre coordinate marcate, tutte a UVIS2. La copertura nel FITS non coincide necessariamente con la sovrapposizione all’apertura della sorgente. Il risultato riguarda tre coordinate e non stima le prestazioni di una maschera globale. FILTER_COLOR/2 resta aperto. [Riscontro](riscontro.json)

