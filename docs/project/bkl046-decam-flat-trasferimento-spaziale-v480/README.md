# BKL-046 — Trasferimento spaziale dei master flat DECam S12

Il controllo usa quattro master flat r archiviati con identità del rivelatore e impronte verificate. Sulle regioni centrali di S12, ogni coppia ordinata allena un solo fattore scalare su metà delle regioni e valuta l'altra metà. Il piano confronta il flat scalato con una previsione spazialmente costante, sulle stesse regioni e con gli stessi pixel utilizzabili per ogni confronto.

| Lato del blocco (pixel) | Intervallo P95 dell'errore fra flat 2023 | Confronti in cui il flat riduce il P95 |
| --- | ---: | ---: |
| 16 | 0,0612–0,0619% | 12/12 |
| 64 | 0,0161–0,0204% | 12/12 |
| 256 | 0,0045–0,0132% | 12/12 |

Questi P95 riguardano il trasferimento relativo fra master flat sulle regioni centrali. Le stesse tre mappe ricompaiono in tutte le combinazioni del 2023 e gli header citano gli stessi due insiemi di calibrazione a monte. L'appartenenza dei singoli ingressi grezzi alle combinazioni resta da dimostrare. Le acquisizioni non sono state trattate come tre misure indipendenti di una sensibilità assoluta.

Il flat M83 del 2014 riproduce il risultato di integrità già archiviato. Le due copie e i DATASUM coincidono con v308, mentre i CHECKSUM combinati non sono validi. Il confronto con il 2014 resta diagnostico e separato dal primario. Il suo P95 è fra circa 0,25% e 0,28% sulle tre scale. Nessun flat è stato riapplicato alle immagini scientifiche.

La replica è identica. L'asse DIFFUSE_BACKGROUND/2 rimane aperto, in particolare per la calibrazione indipendente, il controllo dei livelli d'illuminazione e la misura nativa.
