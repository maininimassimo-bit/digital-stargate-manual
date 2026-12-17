# BKL-046 — Previsione della dispersione d'apertura senza la varianza di verifica

Il replay riusa i flat e i dark brevi di M8/M20, le quattro fasi del ricampionamento e gli stessi riquadri della verifica precedente. Per ogni parità Bayer e tipo di posa, stima la matrice di covarianza su 72 combinazioni coppia-riquadro di addestramento. Le 51 combinazioni riservate usano coppie e riquadri disgiunti. Le loro varianze empiriche servono solo per valutare le previsioni. Sono riprodotte esattamente tutte le 3.264 varianze di verifica del confronto precedente.

| Metodo | Mediana del P90 dell'errore relativo nelle 48 condizioni frazionarie |
| --- | ---: |
| Diagonale in uscita | 34,06% |
| Propagazione delle varianze d'ingresso con campioni condivisi | 18,00% |
| Propagazione della covarianza completa d'ingresso | 17,93% |

Entrambe le propagazioni migliorano il P90 rispetto alla diagonale in uscita in 48 condizioni su 48. La matrice completa migliora la propagazione con ingressi indipendenti in 27 condizioni. Nella prova precedente, condizionata alla varianza dei dati riservati, le mediane delle due propagazioni erano 14,25% e 14,15%. Togliere quell'informazione aumenta l'errore. Il vantaggio aggiuntivo della matrice completa rimane piccolo e variabile.

La prova usa una sequenza di calibrazione a un solo tempo di posa. Restano aperte la calibrazione del guadagno, la verifica su immagini scientifiche o altri sensori e la prova nativa PixInsight. Zero chiusure scientifiche.
