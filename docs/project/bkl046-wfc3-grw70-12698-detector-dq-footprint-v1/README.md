# BKL-046 · Copertura dei pixel caldi ricorrenti nel programma WFC3 12698

Ho esteso la verifica delle tre coordinate ricorrenti dei nuclei respinti a tutti i 72 FLC del programma 12698. Per ogni posa ho controllato chip e geometria prima di interrogare il flag DQ 16. Ciascuna coordinata è coperta da 36 pose di sei visite. Ho ritrovato tutte le occorrenze registrate nei nuclei respinti. [Protocollo](protocollo.json) · [Riscontro](riscontro.json)

| Chip e coordinate fisiche a base zero | Pose con DQ 16 su 36 | Visite con DQ 16 su 6 |
| --- | ---: | ---: |
| UVIS1 (245, 1792) | 36 | 6 |
| UVIS1 (248, 1789) | 24 | 4 |
| UVIS2 (258, 258) | 24 | 4 |

Nelle pose che coprono la coordinata, lo stato del flag è concorde fra tutte le bande e i dither della stessa visita. Una coordinata resta marcata in tutte le visite osservate. Le altre due cambiano stato fra visite, quindi la ricorrenza non basta per trattarle come una maschera fissa. Il controllo è retrospettivo e riguarda tre coordinate selezionate fra i rifiuti. FILTER_COLOR/2 resta aperto.

