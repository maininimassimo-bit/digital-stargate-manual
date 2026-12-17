# BKL-046 · Ricentratura rosso e blu nel Tripletto del Leone

Per ciascuna posa e per ciascun quadrante si stima lo spostamento mediano dei centroidi rosso e blu dalle stelle degli altri tre quadranti. Si ricalcolano i flussi delle 50 stelle comuni usando gli stessi raggi di apertura e fondo su una griglia centrata in coordinate frazionarie. Il confronto include un centro verde comune, la correzione rossa applicata a entrambi i canali, la correzione distinta per canale e un controllo con correzioni scambiate. La relazione BP−RP stimata su M51 rimane fissa.

| Posa | Scarto mediano con centro verde (mag) | Scarto mediano con centri distinti (mag) | P90 del cambiamento assoluto per stella (mag) |
| --- | ---: | ---: | ---: |
| 1 | +0,0340 | +0,0365 | 0,0091 |
| 2 | +0,0237 | +0,0235 | 0,0112 |
| 3 | +0,0276 | +0,0235 | 0,0140 |

Il cambiamento mediano appaiato per stella è inferiore a 0,002 mag in valore assoluto nelle tre pose. I centri distinti non eliminano lo scarto residuo. La prova verifica una correzione comune per zona, senza adattare il centro al rumore delle singole stelle. Restano aperti gli spostamenti di ciascuna sorgente, l'eventuale differenza di forma dei profili e l'origine dello scarto tra campi. Zero avvii di PixInsight e zero chiusure scientifiche.

Per ripetere, usare `--sources`, `--packages`, `--vc` e un nuovo `--output`. Il programma verifica catalogo, RAW, decoder, centroidi, quadranti e relazione BP−RP tramite SHA-256.
