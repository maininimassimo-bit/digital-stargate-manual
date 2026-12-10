# BKL-046 — Unione fra apertura A8 trasferita e scia lunga

I picchi misurati su A8 si proiettano tra 0,30 e 0,52 pixel dalle rispettive componenti sature. L'unione della scia e dell'apertura di cinque pixel aggiunge da 24 a 28 pixel per regione, tutti a DQ zero. Il codice riproduce anche la somma precedente usando i pixel e i fianchi originali delle scie.

| Regione | Carica nell'unione / riferimento A8 ×340 |
|---|---:|
| 1071 | 89,7% |
| 1079 | 90,2% |
| 284 | 86,9% |
| 1152 | 94,7% |

Il denominatore assume una scala lineare per il tempo. I conteggi con il fondo interpolato sono presenti nel rapporto come controllo di sensibilità. Il confronto non include ancora una dilatazione della scia o il modello della carica al di fuori della maschera. Rimangono da qualificare la contaminazione e la linearità per il regime luminoso delle sorgenti. Le copie fisiche H e K producono lo stesso risultato.
