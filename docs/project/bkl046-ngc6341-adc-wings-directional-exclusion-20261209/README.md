# BKL-046 | Esclusione direzionale delle ali sature in NGC 6341

La prova ripete il controllo ACS F606W sui 307 candidati con bit A/D 2048 nella posa lunga da 90 s e riferimenti da 5 s e 0,5079 s. Usa lo stesso modello ePSF, il centro fisso e l'anello tra 3 e 6 pixel. Il supporto DQ zero comune è reso simmetrico scambiando ascissa e ordinata. In questo modo escludere la colonna centrale e le due adiacenti usa esattamente lo stesso numero di pixel che escludere le righe corrispondenti. Dei 307 candidati, 293 sono misurabili con tutti e tre i metodi. I 14 rifiuti rimangono nel rapporto.

| Bit 4096 nella posa lunga | Maschera | P90 assoluto, 90 s / 5 s | P90 assoluto, 90 s / 0,5079 s | P90 assoluto, 0,5079 s / 5 s | Entro il 10% da entrambi i riferimenti |
| --- | --- | ---: | ---: | ---: | ---: |
| Assente | Supporto simmetrico | 31,60% | 42,63% | 38,29% | 23/116 |
| Assente | Esclusione colonne | 18,03% | 45,57% | 62,52% | 14/116 |
| Assente | Esclusione righe | 47,17% | 66,02% | 54,90% | 11/116 |
| Presente | Supporto simmetrico | 133,39% | 101,53% | 35,26% | 20/177 |
| Presente | Esclusione colonne | 57,11% | 47,94% | 39,07% | 24/177 |
| Presente | Esclusione righe | 186,19% | 161,84% | 35,56% | 16/177 |

Con bit 4096, l'esclusione delle colonne riduce gli scarti della posa lunga rispetto a entrambi i riferimenti. Senza bit 4096, migliora solo il confronto con la posa da 5 s e l'accordo fra le due pose brevi peggiora. Il risultato mostra un effetto della direzione della maschera su questo campione. Restano aperte l'attribuzione alla carica del rivelatore, la validità assoluta dei riferimenti, la generalizzazione e il confronto con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py RADICE_H RADICE_PACCHETTI OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.