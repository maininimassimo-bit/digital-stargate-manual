# BKL-046 — Rendiconto residuo v283

Il confronto WFC3 su UVIS2 e l'analisi del cambio di apertura aggiornano gli assi FILTER_COLOR/2 e FILTER_COLOR/3. La risposta nominale mantiene il minore punteggio medio fra sei visite UVIS2 di GRW70, con esiti diversi in singole visite. Tre confronti della variante QE cambiano segno da 5 a 10 pixel. Il confronto non isola la causa fisica della differenza. Restano aperti 25 assi in sette famiglie e 19 criteri Owner.

Per riprodurre, passare a consolida-v283.py la cartella dei due JSON v282, il riscontro UVIS2, il riscontro della proiezione di apertura e una nuova cartella di uscita. Due esecuzioni hanno prodotto gli stessi byte. Il controllo ha respinto una fonte alterata e non ha creato la cartella di uscita.