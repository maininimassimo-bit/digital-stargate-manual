# BKL-046 — Sensibilità al riferimento DELVE a singola epoca

Il controllo FILTER_COLOR/4 usa le quattro notti NGC2207 v473 e i medesimi oggetti qualificati. Il catalogo restituisce la magnitudine PSF della migliore posa per banda e la magnitudine PSF media pesata in colonne distinte. Sono state rilette le migliori pose e verificate le identità v474 per tutti i 294 oggetti. Gli identificativi di riferimento in entrambe le bande sono disgiunti dalle otto pose da valutare. La ricognizione TAP della release ha restituito nove tabelle pubblicate e nessuna tabella di tracciamento delle singole epoche della media. [Schema DELVE DR2](https://datalab.noirlab.edu/data-explorer?showTable=delve_dr2.objects) · [Articolo e tabella delle colonne](https://arxiv.org/abs/2203.16565v1)

Il codice ha riprodotto esattamente il risultato v473 con le medie pesate. Tutti i 294 oggetti superano anche i tagli della fotometria della migliore posa. In entrambe le valutazioni ogni confronto usa gli stessi oggetti sul CCD escluso e la stessa scelta ottenuta prima del punteggio. Il riferimento DELVE resta escluso dalla stima e dalla selezione.

| Variante SkyMapper DR4 | Media pesata DELVE | Migliore posa DELVE |
| --- | ---: | ---: |
| Centrale | 7/16 | 10/16 |
| +2, +2 | 6/16 | 6/16 |
| +2, −2 | 6/16 | 7/16 |
| −2, +2 | 12/16 | 13/16 |
| −2, −2 | 13/16 | 14/16 |

Il criterio v473 resta insoddisfatto con entrambi i riferimenti. Con la migliore posa non c'è riuso delle pose valutate, mentre restano comuni il telescopio, parte della calibrazione e la coorte stellare. Il controllo riguarda la sensibilità del punteggio sullo stesso esperimento e non costituisce una nuova prova prospettica o una qualifica automatica.

Richieste e risposte, codice e repliche identiche sono custoditi sullo storage fisico. GitHub conserva il protocollo, lo script e i risultati aggregati con le impronte delle risposte.
