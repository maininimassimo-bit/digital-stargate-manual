# BKL-046 — Dipendenza dall'apertura nel confronto delle risposte WFC3

Per due standard, dieci visite fisiche e dodici terne di esposizioni, il rapporto applica lo stesso confronto fra 5 e 10 pixel. Il differenziale tra modello perturbato e nominale è costante al cambiare del raggio. Si verifica questa identità su ogni terna e variante prima di aggregare.

Sia r il vettore dei due contrasti ortonormali del residuo nominale e d lo scarto di quello perturbato rispetto al nominale. Il vantaggio quadratico della risposta nominale è ||r+d||²−||r||². Il suo cambiamento con il raggio è esattamente 2(r10−r5)·d. Il rapporto conserva il termine di proiezione calcolato direttamente e il confronto con la differenza osservata. Si calcola la media aritmetica delle repliche di esposizione entro visita e si pesano ugualmente le visite entro ciascuna combinazione standard e chip.

| Visita GRW70 | Chip | QE 002 meno nominale a 5 px | A 10 px | Variazione di apertura |
| --- | --- | ---: | ---: | ---: |
| ibbsy1 | UVIS1 | −140,79 | +42,93 | +183,72 |
| ibbsd5 | UVIS2 | −54,47 | +303,91 | +358,37 |
| ibbsz1 | UVIS2 | −50,86 | +436,49 | +487,34 |

I valori sono in mmag². Sono tutte le inversioni del segno fra nominale e singola variante nel campione. La proiezione del cambiamento osservato con l'apertura spiega algebricamente le inversioni anche con la perturbazione spettrale fissata. La misura non separa il contributo di PSF cromatica, stima del fondo e risposta di rivelatore. La conclusione riguarda il contrasto appaiato di queste pose e rimane aperta la verifica su altri standard e in ambiente nativo.

Per riprodurre, passare a misura.py i rapporti di correzione per epoca nell'ordine GD153 e GRW70 e il percorso di uscita. I rapporti d'ingresso sono verificati per SHA-256. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto GD153](../bkl046-wfc3-gd153-epoch-compare-uvis1-v1/riscontro.json) · [Rapporto GRW70](../bkl046-wfc3-grw70-epoch-throughput-v1/riscontro.json)
