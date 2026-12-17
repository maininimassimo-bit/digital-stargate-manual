# BKL-046 — Trasferimento dei contrasti congiunti da UVIS1 a UVIS2

La graduatoria di partenza usa quattro visite UVIS1 di GD153 e GRW+70°5824. La verifica riservata usa sei visite UVIS2 di GRW+70°5824. Tutti gli esiti si basano sui residui gia corretti per l'epoca. A ciascuna visita corrisponde lo stesso peso. Si misurano due contrasti ortonormali derivati dai tre colori e si verifica che il terzo colore chiuda la relazione lineare entro la tolleranza del protocollo.

| Apertura | Nominale | Solo filtro 002 | Solo QE 002 | Entrambe 002 | Visite vinte dal nominale |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5 px | 19,77 | 34,33 | 23,58 | 30,99 | 3 su 6 |
| 10 px | 10,96 | 22,84 | 22,02 | 21,57 | 5 su 6 |

Valori medi congiunti in mmag su UVIS2. La risposta nominale selezionata su UVIS1 mantiene il punteggio medio minore su UVIS2. A 5 pixel la variante QE 002 vince tre visite singole. A 10 pixel la variante con entrambe le perturbazioni vince una visita. Il controllo inverso sulle sole visite GRW70 seleziona il nominale su UVIS2 e lo applica alle due visite UVIS1.

Si riporta anche la coppia UVIS1/UVIS2 ibbsc5/ibbsc0 gia identificata nel confronto delle epoche, distante 4,08 giorni. Il punteggio nominale passa da 20,89 a 19,98 mmag a 5 pixel e da 19,50 a 6,44 mmag a 10 pixel. Visite e posizioni di osservazione diverse impediscono di attribuire questi scarti al solo chip. Il campione riservato copre un solo standard. Restano aperte la generalizzazione, la calibrazione fisica e la verifica nativa.

Per riprodurre, passare a misura.py il protocollo, il rapporto congiunto UVIS1, il rapporto di correzione per epoca GRW70 e il percorso di uscita. I tre ingressi sono vincolati per SHA-256. Le due esecuzioni hanno prodotto gli stessi byte. [Rapporto UVIS1](../bkl046-wfc3-uvis1-joint-color-20261207/riscontro.json) · [Rapporto per epoca](../bkl046-wfc3-grw70-epoch-throughput-v1/riscontro.json)
