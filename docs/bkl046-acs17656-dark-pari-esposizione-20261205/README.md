# BKL-046 · NGC 104 a pari durata di posa

Tre coppie ACS F606W a 40, 150 e 400 s. Per ogni chip si confrontano le coordinate con DQ 4096 in entrambe le immagini della stessa coppia e quelle che lo mostrano in una sola. Un pixel è contato come caldo nel controllo quando il bit 16 compare in entrambi i dark con ingressi disgiunti dal riferimento originale.

| Posa | Chip | Caldi, 4096 in entrambe | Caldi, 4096 in una sola |
| --- | --- | --- | --- |
| 150 s | 1 | 14.475/15.523 | 4.013/75.960 |
| 150 s | 2 | 10.717/11.550 | 3.640/79.931 |
| 400 s | 1 | 4.333/5.735 | 7.294/213.156 |
| 400 s | 2 | 3.433/4.134 | 6.447/202.455 |

La direzione dell'associazione si ripete a pari durata. Escludendo le coordinate dove 4096 coesiste con 8192, la quota resta maggiore nelle coordinate ricorrenti e sale al 59,6–67,5% anche tra quelle con una sola occorrenza. I FITS da 40 s non presentano 4096. Le loro intestazioni dichiarano CRCORR=OMIT, mentre quelle delle pose da 150 e 400 s dichiarano CRCORR=PERFORM. Questo controllo non separa il tempo di posa dai passaggi di calibrazione e non misura la prestazione della routine fotometrica.

Il verificatore usa i sei FLT, il rapporto con i loro hash, i due dark completi e l'intestazione del riferimento originale. Verifica registrazione sul rivelatore, checksum FITS ove presenti e disgiunzione degli ingressi dei dark. Due repliche coincidono byte per byte. PixInsight non è stato avviato. [Provenienza dei dark e confronto tra visite](../bkl046-acs17656-dark-disgiunti-20261205/README.md)
