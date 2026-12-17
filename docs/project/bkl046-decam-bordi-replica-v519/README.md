# Replica DECam S12 su tre programmi indipendenti

Tre ricerche nell'archivio pubblico NOIRLab hanno restituito 374 righe S12. Lo screening geometrico ha esaminato 48 coppie direzionali, di cui 30 sopra le soglie. Prima di leggere i pixel sono state fissate tre coppie, ciascuna di un programma e di una notte differenti, escludendo il programma della scoperta v512. Le 12 estrazioni FITS comprendono per ciascuna delle sei pose l'immagine SCI e la relativa DQ.

Con il WCS FITS completo, l'estimatore congelato e i due fit per coppia, il rapporto tra il P95 del residuo assoluto entro 64 pixel dal bordo e il P95 al centro è risultato:

| Programma | Rapporto bordo/centro | Blocchi al bordo |
| --- | ---: | ---: |
| 2020B-0253 | 1,035–1,043 | 784 |
| 2021A-0244 | 1,080–1,082 | 731 |
| 2021A-0923 | 0,938–0,945 | 691 |

La direzione concorda nei due fit di ciascuna coppia e si inverte nel terzo programma. L'aumento al bordo osservato nella scoperta non si generalizza a tutte le coppie selezionate. Il contrasto resta un risultato su immagini InstCal e dipende anche da cielo, sorgenti, PSF e geometria. Il contributo fisico del flat rimane da isolare. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova PixInsight è stata eseguita.

[Interfaccia di ricerca NOIRLab](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html)
