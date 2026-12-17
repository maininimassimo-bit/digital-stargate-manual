# BKL-046 · Legame del testimone di origine e DQ con la cattura Orione

Il modulo collega i record attivo, acquisito e originale a un frame R4 ricevuto dal chiamante. Il testimone deve riferirsi alla medesima prenotazione, al medesimo PID, alla medesima ora di creazione e alla stessa sessione Windows del processo PixInsight osservato per handle. La prenotazione MARS trattenuta viene respinta. I byte dei due riscontri numerici vengono passati al valutatore geometria e DQ già usato per N11B. [Lettura del ritaglio di scala 1](../bkl046-orion-f658n-cattura-crop-20261204/README.md)

La proiezione usa il centro a scala 1 ricavato dal modello univoco. Richiede direzione matriciale qualificata e maschera riferita al rivelatore. Produce per entrambi i confronti di fase la lista degli indirizzi logici e dei corrispondenti indirizzi fisici nel ritaglio 33 × 33. Lega ogni lista alle impronte dell'XDRZ e del ritaglio atteso.

In due repliche, i centri di prova [16,15] e [18,17] spostano coerentemente tutti i 782 indirizzi fisici, lasciando identici i riferimenti logici. Il collaudo respinge nove casi, fra cui prenotazione MARS, frame o acquisizione alterati, sessione diversa, variazione di una unità FILETIME, indirizzamento DQ sul riferimento e replica presentata come nativa. [Rapporto](collaudo.json)

Il modulo elabora riscontri forniti dal chiamante e non avvia processi. Restano da collegare il launcher e la cattura sul processo ammesso, custodire i file originali e misurare il testimone nella sessione PixInsight effettiva.
