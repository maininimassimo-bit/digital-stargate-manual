# BKL-046 — Verifica della correzione a due bande su campi distinti

Il metodo v452 è stato applicato senza modifiche a NGC1365, NGC5128 e NGC300. Le 171 stelle valutabili hanno spettri Gaia XP già archiviati in v436 e sono tutte distinte da quelle di NGC2207. La risposta di SkyMapper è quella digitalizzata in v451. Da un totale di 185 spettri, 14 appartengono a NGC55, dove due CCD sono privi di stelle qualificate. La coppia di esposizioni NGC55 è quindi insufficiente per la regola dei tre CCD donatori e un CCD di verifica.

La correzione a due bande, stimata dopo aver trasferito SkyMapper nel sistema DECam, migliora g, r e g−r in 20/20 casi rispetto alle magnitudini grezze, sia contro SkyMapper trasferito sia contro Gaia XP. Il conteggio vale per entrambe le risposte DECam e per tutte le perturbazioni della traccia SkyMapper già definite. La correzione storica in sola g migliora g e g−r contro Gaia XP in 20/20 casi, con r invariata. A parità di stelle e CCD, la correzione a due bande riduce tutti e tre gli RMS contro Gaia XP anche rispetto a quella storica.

| Campo | Visite | Casi | Differenza mediana di RMS g−r rispetto alla correzione storica (mag) |
| --- | ---: | ---: | ---: |
| NGC1365 | 3 | 12 | Da −0,411 a −0,393 tra le visite |
| NGC5128 | 1 | 4 | −0,279 |
| NGC300 | 1 | 4 | −0,154 |

La tabella usa la risposta DECam di riferimento e la traccia SkyMapper centrale. I conteggi per CCD sono descrittivi e includono stelle ripetute fra le tre visite NGC1365. Il campione è distinto da NGC2207, ma i due riferimenti condividono Gaia XP e i campi erano già stati analizzati in v436. Su NGC2207 il miglioramento simultaneo della correzione a due bande rispetto alle magnitudini grezze si fermava a 18/24 contro Gaia XP. Il risultato sostiene l'uso del trasferimento di banda prima di stimare gli offset, con verifica per campo. La calibrazione assoluta, il confronto con un riferimento spettrofotometrico indipendente e la prova nativa restano aperti. Il rapporto storico v436 è stato riprodotto esattamente e la replica del nuovo risultato ha la stessa impronta. [Pubblicazione SkyMapper DR4](https://doi.org/10.1017/pasa.2024.53)

