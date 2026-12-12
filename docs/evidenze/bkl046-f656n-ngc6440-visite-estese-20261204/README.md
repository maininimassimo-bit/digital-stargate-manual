# BKL-046 — Verifica F656N su quattro visite riservate di NGC 6440

Dal censimento HST sono state risolte le 30 esposizioni FLC F656N in 15 visite del programma 13410. Il confronto geometrico ha ordinato 414 coppie che includevano almeno una nuova esposizione. Prima di aprire i pixel è stata fissata la selezione di due coppie, escludendo tutte le visite già usate in v710. Le quattro nuove pose, di 934 s ciascuna, sono state verificate per dimensione, SHA-256 e corrispondenza con i prefissi FITS. [Programma HST 13410](https://www.stsci.edu/hst-program-info/program/?program=13410) · [Archivio MAST HST](https://archive.stsci.edu/missions-and-data/hst)

| Visite | Sorgenti comuni proiettate | Sorgenti fotometriche comuni | Stamp per zero point / profilo / verifica |
| --- | ---: | ---: | ---: |
| 22 e 23 maggio 2014 | 440 | 98 | 19 / 11 / 15 |
| 9 e 10 settembre 2014 | 434 | 85 | 17 / 14 / 13 |

In entrambe le coppie i gruppi restano sotto il minimo di 20 già prima del filtro di addestramento. Gli intervalli congelati a 30 Doradus restano da verificare su un campione indipendente con supporto sufficiente. Il confronto mostra che il numero di sorgenti proiettate nel chip è insufficiente come unico criterio di selezione. I conteggi dopo maschere e stamp devono entrare nella verifica di fattibilità.

I FITS, la risposta MAST, i prefissi e gli script sono conservati su H:. Due repliche del calcolo fotometrico hanno prodotto lo stesso JSON. Nessuna prova PixInsight è stata eseguita.
