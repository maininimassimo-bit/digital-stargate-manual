# BKL-046 — Sensibilità del residuo DECam al guadagno ai bordi

Ho perturbato in memoria i primi 64 pixel dai bordi delle due pose bersaglio v512. Le variazioni digitali hanno segno positivo o negativo e sono uniformi oppure alternate in blocchi da 16 pixel. Ho ripetuto l'analisi con il criterio di supporto, la maschera DQ e le due metà di addestramento già fissate. Il residuo centrale e il supporto sono rimasti identici in tutti i confronti.

| Modulo del guadagno iniettato | Variazione relativa del P95 al bordo | Contrasti |
| --- | ---: | ---: |
| 0,06% | da −2,87% a +2,32% | 16 |
| 0,12% | da −3,23% a +5,74% | 16 |
| 0,50% | da +9,74% a +43,02% | 16 |

Alle due ampiezze più piccole il P95 può aumentare o diminuire. Un residuo di guadagno di questa scala può quindi restare indistinguibile dal residuo già presente, per le forme e i dati qui provati. Il controllo allo 0,50% aumenta il P95 in tutti i contrasti. I contrasti riusano due coppie, gli stessi pixel e due fit. Il test non stima una soglia di rilevabilità generale né l'ampiezza del flat fisico.

I FITS originali sono stati riletti con gli SHA-256 v512. La replica è identica e l'asse DIFFUSE_BACKGROUND/2 rimane aperto. Nessuna elaborazione PixInsight.