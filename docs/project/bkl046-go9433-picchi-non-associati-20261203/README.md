# BKL-046 · Riscontro dei picchi non associati nelle pose GO-9433

La verifica riproduce i 66 casi del filtro sulle pose lunghe e traccia tutti i 25 picchi che superano il filtro senza coincidere con il compagno atteso. Le posizioni sono riportate sulle pose corte tramite WCS e registrazione. Nella seconda visita si usa la posizione indipendentemente misurata della primaria per ancorare la trasformazione locale. Il confronto richiede un picco conforme allo stesso filtro entro un pixel. [Rapporto delle pose lunghe](../bkl046-go9433-coppie-saturazione-fisica-20261203/README.md)

| Riscontro | Occorrenze |
| --- | ---: |
| Picco confermato nella posa corta della stessa visita | 19/25 |
| Picco confermato in entrambe le pose corte | 15/25 |
| Ripetuto in un’altra posa lunga della stessa visita | 22/25 |
| Senza conferma nelle pose corte, ma ripetuto in una lunga | 4/25 |
| Senza conferma nelle pose corte né ripetizione nelle lunghe | 2/25 |

L’unico picco non associato segnalato nei 15 casi con primaria satura è confermato nella posa corta della stessa visita. Quindi un conteggio grezzo dei picchi non associati non misura i falsi sdoppiamenti. Una posizione ripetuta può ancora dipendere da un artefatto stabile. L’assenza di riscontro nelle pose corte è condizionata alla loro sensibilità e al filtro, e lascia due occorrenze senza riscontro in questo banco. I conteggi sono per occorrenza e più esposizioni condividono la stessa coppia e la stessa posa corta.

L’analisi rilegge FITS, registrazioni e rapporti padre fissati per impronta. Le due esecuzioni hanno prodotto lo stesso JSON. Passare a verifica.py la radice dell’archivio coordinatore, questa directory e il percorso dei pacchetti Astropy e NumPy. Restano aperti il tasso di falsi sdoppiamenti con controlli negativi indipendenti e la prova PixInsight.