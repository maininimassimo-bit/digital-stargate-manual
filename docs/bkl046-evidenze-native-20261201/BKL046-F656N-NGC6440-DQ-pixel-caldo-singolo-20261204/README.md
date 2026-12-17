# BKL-046 · Maschere reali con un singolo pixel caldo in NGC 6440

Su DSG-Shared sono state riprodotte le 84 coppie fra sette visite di NGC 6440 e i controlli DQ precedenti. Gli ingressi sono le stesse mappe UVIS2 e le stesse posizioni Gaia proiettate. La replica verifica una per una le impronte delle mappe, gli stessi gruppi di stelle e tutti i conteggi della selezione precedente con DQ uguale a zero.

Per ciascuna posa, la variante ammette nel disco geometrico al massimo un pixel marcato esclusivamente con il flag UVIS 16. Il pixel viene considerato da escludere in un eventuale fit. Un flag combinato, un altro flag o più pixel marcati nella stessa posa fanno respingere il ritaglio. La prova vede solo DQ e posizioni e conserva la soglia di 20 sorgenti in ciascuno dei tre gruppi. [Flag di qualità STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

| Raggio attorno alla posizione proiettata | Criterio DQ | Coppie alla soglia | Migliori conteggi |
| --- | --- | ---: | --- |
| 3 pixel | Tutti puliti | 30/84 | 34 / 28 / 28 |
| 3 pixel | Un solo pixel caldo per posa | 36/84 | 67 / 65 / 61 |
| 5,6 pixel | Tutti puliti | 0/84 | 3 / 3 / 2 |
| 5,6 pixel | Un solo pixel caldo per posa | 0/84 | 5 / 6 / 6 |

La coppia icaj14btq / icaj15mlq guida il confronto a 3 pixel. Incrociata con il rapporto congelato della coorte integrale (SHA-256 fe5f4c6eebd3df62e889c00c949b158daebfd53c725fce1064e5cf5914dda767), offre 10 / 15 / 7 ritagli integri dopo il controllo completo delle maschere, prima dei tagli numerici del profilo. Le dieci stelle disponibili per lo zero point restano sotto la soglia di 20. L'aumento di supporto è confinato alla verifica geometrica di apertura. Il controllo più ampio resta insufficiente anche ammettendo un pixel caldo per posa. Per una verifica fotometrica servono la stima del fondo e del centro dai soli pixel utilizzabili, un controllo appaiato sulle pose riservate e una misura degli intervalli sui blocchi congelati. I due rapporti coincidono byte per byte. Zero misure di flusso su queste coppie in questa prova, zero esecuzioni native e zero chiusure scientifiche.
