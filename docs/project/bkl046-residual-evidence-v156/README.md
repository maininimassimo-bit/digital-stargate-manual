# BKL-046 — Misure IGAPS sui bordi scoperti di IC 1805

Ho riapplicato i WCS e le mappe di confidenza del dossier IGAPS agli 81 punti di ciascuna delle 192 celle fissate. Ogni punto richiede confidenza almeno 80 su tutti i 121 pixel del campione in entrambi i filtri e in entrambe le viste. Una cella richiede almeno 40 punti comuni. Tra gli 83 abbinamenti non vuoti, il protocollo ha selezionato quattro coppie senza riusare esposizioni, dando priorità alla riduzione del deficit ai bordi. La selezione geometrica è stata salvata prima di acquisire le intensità. La combinazione di tutti gli 83 abbinamenti offre al massimo 13 celle al bordo sinistro prima dei controlli sulle intensità. [Archivio IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/) · [Controllo precedente v155](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4e1aa26abdb31d587a2825f2f294770d0b5c0234)

| Viste selezionate | Celle previste | Celle misurate | Celle al bordo sinistro nella coppia |
| --- | ---: | ---: | ---: |
| 0879/0879o, dicembre 2007 | 17 | 17 | 0 |
| 0824/0824o, novembre 2003 | 10 | 10 | 2 |
| 0840, agosto 2013 e ottobre 2014 | 6 | 6 | 6 |
| 0877/0877o, novembre 2003 | 1 | 1 | 1 |

I **44 fotogrammi** pubblici coincidono con i prefissi FITS fissati prima del download. Dopo le esclusioni Gaia e i controlli di saturazione e confidenza, tutte le 34 celle aggiuntive previste risultano misurate. Insieme a v155 la copertura è **89/192 celle**, con 9 a sinistra, 14 a destra, 16 in alto e 17 in basso. Mancano almeno tre celle al bordo sinistro anche prima della scelta delle regioni luminose da escludere. Due osservazioni a un anno di distanza restano un confronto sullo stesso campo.

I valori H-alfa normalizzati registrati usano supporto comune anche in r. Il rapporto verifica disponibilità e copertura delle intensità. Non qualifica un flusso H-alfa assoluto o una correzione del continuo tra epoche. I due replay ripetono selezione e misure a partire dagli ingressi fissati. Le immagini complete e i rapporti sono nei due archivi H/K. DIFFUSE_BACKGROUND/1 e DIFFUSE_BACKGROUND/3 restano aperti.
