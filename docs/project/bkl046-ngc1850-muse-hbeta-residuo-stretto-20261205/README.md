# NGC 1850, residuo stretto H-beta dopo il profilo stellare empirico

Il confronto usa i quattro controlli HST con tutte le misure di profilo utilizzabili in entrambe le visite temporali MUSE. Si stima il profilo di assorbimento dalle ali esterne a 4,25 A dal centro H-beta. Il fit nelle ali determina livello, pendenza, scala e traslazione del profilo empirico dei controlli. Solo dopo si misura nel nucleo una componente gaussiana stretta a tre larghezze e tre posizioni, con e senza un termine costante. Ciascun controllo e escluso dal proprio modello.

| Visita | Metodo | Modelli con residuo positivo | Intervallo residuo in A equivalenti |
| --- | --- | ---: | ---: |
| 2019 | Apertura di 617 | 0/72 | -0,949 a -0,295 |
| 2019 | 617 con separazione delle vicine | 0/432 | -0,828 a -0,096 |
| 2021 | Apertura di 617 | 0/72 | -0,714 a -0,245 |
| 2021 | 617 con separazione delle vicine | 0/432 | -0,641 a -0,223 |
| 2019 | Controlli individuali esclusi dal proprio modello | 130/288 | -0,688 a +0,676 |
| 2021 | Controlli individuali esclusi dal proprio modello | 137/288 | -0,665 a +0,783 |

Il nucleo di 617 resta sotto il profilo stimato dalle ali. I controlli mostrano anche residui positivi e negativi in assenza di una classificazione del loro nucleo. Le migliaia di configurazioni non sono osservazioni indipendenti. Il risultato riguarda i modelli provati e non stima un limite fisico per emissione eventualmente riempita o alterata da assorbimento, contaminazione, risoluzione e struttura del fondo.

Le due esecuzioni del rapporto compatto hanno SHA-256 d5098e943f0c309b37a997550f141985b6b40c296a2ba44ed56cfd29591820c7 e contenuto identico alle repliche in formato leggibile archiviate su H. [Misura MUSE per apertura](../bkl046-ngc1850-muse-hbeta-profili-617-20261205/README.md) ? [Separazione delle vicine](../bkl046-ngc1850-muse-hbeta-separazione-hst-20261205/README.md)

    python -B residuo.py DIRECTORY_PIANO RAPPORTO_APERTURE RAPPORTO_SEPARAZIONE nuovo-riscontro.json
