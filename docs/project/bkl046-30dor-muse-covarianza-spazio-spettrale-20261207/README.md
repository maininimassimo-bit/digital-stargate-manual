# BKL-046 · Modello spazio-spettrale MUSE verificato fuori finestra

Nelle sei aperture di 30 Doradus si stima una matrice spaziale e una correlazione AR(1) della somma di apertura nella stessa finestra di addestramento. L'altra finestra fuori riga serve per verificare la previsione senza riadattamento. La covarianza separabile si ottiene dal prodotto elemento per elemento del modello spettrale con la matrice proiettata dal peso STAT. Prima di calcolare l'RMS previsto si applica al modello la stessa rimozione affine del continuo usata nei dati.

| Apertura | Errore assoluto mediano, solo covarianza spaziale | Con componente spettrale |
|---|---:|---:|
| 1×1 | 11,66% | 10,61% |
| 3×3 | 15,83% | 16,48% |
| 5×5 | 23,69% | 23,33% |

Su 5×5 il modello separabile migliora sei confronti su dodici. Gli errori individuali restano tra −53,4% e +101,7%. L'aggiunta del termine spettrale non rende trasferibile il modello fra le finestre. Le finestre possono includere righe deboli o residui, e una covarianza separabile è solo una delle ipotesi possibili. I momenti gaussiani nel rapporto sono diagnostici, non intervalli di confidenza calibrati o fattori da applicare ai fit delle righe.

Si riproduce esattamente il controllo spaziale precedente. Riproduzione con `python -I -S -B verifica.py <radice-fonti> <radice-FITS-H> <rapporto>`. Le due repliche danno SHA-256 27e2ca78dd212e31375d7df4896d3d576ce6a8705f90d8ccd0beeaab0f287db9.