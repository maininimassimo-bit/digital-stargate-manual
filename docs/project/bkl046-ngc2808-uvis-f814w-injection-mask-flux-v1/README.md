# BKL-046 — Verifica su un campo indipendente, NGC 2808

La prova riusa le quattro forme, le quattro ampiezze, la soglia di 20 ERR e le regole di riammissione fissate prima del replay. Le 118 iniezioni, 59 transitorie e 59 persistenti, sono distribuite su due detector nella posa primaria GO-11665. Il segnale persistente nella gemella è riscalato per la diversa durata delle due pose. AstroDrizzle 3.11.0 ha rigenerato le quattro maschere DQ256 sulle copie. Sono stati verificati byte per byte i risultati dell'estrazione e della misura, i FITS di partenza e le impronte delle maschere.

| Maschera | Coppie persistenti entro il 5% | Transitori con residuo | Elettroni transitori residui |
| --- | ---: | ---: | ---: |
| DQ256 prima delle iniezioni | 56/59 | 59/59 | 99,79% |
| DQ256 ricalcolata dopo le iniezioni | 47/59 | 4/59 | 1,01% |
| Ricalcolata con campione più vicino | 48/59 | 51/59 | 24,10% |
| Ricalcolata con quattro campioni | 48/59 | 49/59 | 23,70% |

Fra i transitori, AstroDrizzle esclude 55 centri su 59. Le due regole ne riammettono rispettivamente 47 e 45. Entrambe le regole recuperano la stessa coppia persistente, caso 87, forma a due pixel e ampiezza 80 ERR. La parte dell'ipotesi che prevedeva zero coppie aggiuntive non si ripete su NGC 2808. Si ripete l'aumento del flusso transitorio residuo.

Il risultato riguarda iniezioni con supporto noto su una coppia di pose in un campo distinto da Omega Centauri. Le posizioni, la distribuzione delle condizioni, la WCS e la durata delle pose differiscono. Il confronto non isola l'effetto di queste differenze. Restano da verificare fotometria con supporto ignoto e criteri scientifici della milestone. Zero chiusure.
