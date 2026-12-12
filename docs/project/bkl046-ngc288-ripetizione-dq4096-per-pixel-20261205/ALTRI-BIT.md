# NGC 288 · Ricorrenza del bit 4096 e degli altri flag DQ

Per ciascun chip sono stati aggregati i bit DQ delle quattro pose FLT di ogni visita. Fra le coordinate che ricorrono in entrambe le visite nella stessa categoria di maschera, il conteggio distingue quelle che conservano almeno un altro bit identico e quelle già marcate dal bit 16. STScI identifica il bit 16 con gli hot pixel. [Definizioni DQ di ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)

| Categoria | Coordinate ricorrenti | Stesso altro bit nelle due visite | Bit 16 nelle due visite |
| --- | ---: | ---: | ---: |
| Segnalate da entrambe le maschere | 7830 | 3012 | 2541 |
| Solo FLT | 916 | 871 | 771 |
| Solo replay FLC | 1760 | 1680 | 1662 |

I valori per chip e per bit sono nel rapporto. Lo stesso altro bit compare in circa il 95% dei disaccordi ricorrenti. Il risultato rende prioritaria la verifica con dark indipendenti delle coordinate già marcate dal bit 16. La co-occorrenza deriva dalle marcature dei FITS storici. Restano da misurare la causa del singolo flag e la risposta della procedura nativa PixInsight.
