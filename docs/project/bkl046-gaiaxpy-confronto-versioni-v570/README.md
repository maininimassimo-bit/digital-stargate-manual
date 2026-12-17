# BKL-046 — confronto della covarianza sintetica fra release GaiaXPy

Il controllo usa gli stessi coefficienti artificiali, due bande e tre campioni per banda del caso storico v569. Legge le wheel PyPI fissate di GaiaXPy 2.1.2, 2.1.5 e 2.2.0. I tre moduli esaminati corrispondono byte per byte ai rispettivi tag Git. Si eseguono i metodi dei sorgenti selezionati su ingressi artificiali, senza installare GaiaXPy. Per 2.2.0 si segue il percorso aggiornato di generazione e fusione a due bande. [Release GaiaXPy 2.2.0](https://pypi.org/project/GaiaXPy/2.2.0/)

| Versione | Asimmetria massima | Scarto massimo fra diagonale ed errori al quadrato | Covarianza coerente con la propagazione condizionale |
| --- | ---: | ---: | --- |
| Commit storico | 3,0928428426 | 3,9700282222 | No |
| 2.1.2 | 3,0928428426 | 3,9700282222 | No |
| 2.1.5 | 3,0928428426 | 3,9700282222 | No |
| 2.2.0 | 0 | 8,88 × 10⁻¹⁶ | Sì |

In 2.2.0 il massimo scarto dell’intera matrice dal riferimento condizionale è 4,44 × 10⁻¹⁶. Questo caso verifica una correzione del percorso sintetico a due bande e conserva l’ipotesi di covarianza incrociata BP–RP nulla. Restano da verificare il punto di ingresso del pacchetto, il formato esportato, i dati reali, il monobanda e l’eventuale applicabilità a PixInsight.

Per ripetere usare Python 3.12 con NumPy 2.3.5. Indicare con `--historical-dir` il dossier v569 scaricato. Usare `--mode capture` per scaricare wheel e sorgenti nei percorsi fissati e `--mode replay` per rileggerli localmente. Entrambe le modalità hanno prodotto lo stesso JSON.
