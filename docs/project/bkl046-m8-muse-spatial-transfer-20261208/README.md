# M8 · Trasferimento spaziale della scala tra cubi MUSE

Si usano i riquadri appaiati per posizione del rapporto sulle sovrapposizioni. Ogni prova stima la trasformazione da un lato della coordinata mediana e la verifica sul lato opposto. Si escludono i riquadri centrali e quelli di addestramento adiacenti a un riquadro di verifica. Restano 8 verifiche con supporto sufficiente su 24 previste, quattro per ciascuna delle due sovrapposizioni più estese. La terza mantiene tutti gli otto rifiuti.

L'errore è l'RMS sui riquadri esclusi, divisa per l'RMS del segnale di destinazione sugli stessi riquadri. I guadagni non positivi vengono rifiutati. Le frecce confrontano le mediane delle prove appaiate.

| Coppia di prodotti | Guadagno positivo, misura NB659 estesa | Guadagno positivo, sole righe NB659 | Costante additiva, misura NB659 estesa |
| --- | ---: | ---: | ---: |
| 1 settembre → 30 agosto 2023 | 0,861 → 1,678, 0/4 migliori | 0,861 → 1,831, 0/4 migliori | 0,861 → 1,471, 1/4 migliori |
| 1 settembre → 31 agosto 2023 | 1,402 → 0,859, 4/4 migliori | 1,403 → 0,922, 4/4 migliori | 1,402 → 1,814, 0/4 migliori |

Per la banda estesa, la stima con intercetta e guadagno ammette una prova nella prima sovrapposizione e due nella seconda. I risultati positivi in questi tre casi hanno supporto limitato. Tutti i blocchi mantengono le misure con segno e i rifiuti. Le fasi e le divisioni della griglia riutilizzano gli stessi dati.

Il guadagno stimato su una parte del cielo migliora il trasferimento solo in una delle due sovrapposizioni valutabili. In entrambe la correzione additiva peggiora la mediana. Il disaccordo resta rilevante per la calibrazione del diffuso. PSF, riduzione e risposta effettiva restano da qualificare.

Eseguire verifica.py con il rapporto fissato delle sovrapposizioni e un nuovo output. Due esecuzioni hanno prodotto byte identici. [Rapporto delle sovrapposizioni](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/ee3f70cd4cdb69009647767cbeddef5338ce3131/docs/project/bkl046-m8-muse-common-sky-20261208/riscontro-finale.json)
