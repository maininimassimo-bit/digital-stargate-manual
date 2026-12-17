# BKL-046 · S308 · F656N · supporto DQ

Il protocollo congelato confronta le 20 coppie delle due visite HST di S308, da cinque esposizioni del 6 maggio 2013 e quattro del 7 maggio 2013. Tutte le esposizioni durano almeno 300 s. La selezione Gaia e la soglia di 20 sorgenti per terzile restano quelle del censimento precedente. I FITS completi dei nove ingressi sono conservati su H:. Il registro degli ingressi riporta metadati e impronte.

La migliore coppia geometrica, ic2b01alq/ic2b02frq, conta 24/20/22 sorgenti. Applicando DQ=0 in entrambe le immagini, i migliori conteggi per raggio sono 13/12/14 a 1,85 px, 7/5/5 a 3 px e 0/0/1 a 5,6 px. Nessuna coppia raggiunge la soglia con DQ applicato. L'aggregazione dei chip riguarda il supporto geometrico e DQ. La fotometria tra chip rimane da calibrare.

A 3 px, 193 di 909 verifiche sorgente-coppia conservano l'intero supporto. Fra le 716 escluse, 41 riportano soltanto il bit 4096, 150 il bit 4096 insieme ad altri bit e 525 solo bit diversi da 4096. Le stesse sorgenti ed esposizioni compaiono in piu coppie. Il bit 4096 registra un rigetto in AstroDrizzle e il conteggio non identifica la causa fisica di ciascun pixel. [Documentazione STScI dei flag WFC3](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-2-the-stsci-reduction-and-calibration-pipeline).

Due esecuzioni hanno prodotto lo stesso SHA-256 per il riscontro, 49cba74002672dd403dd5c8c7864aee8b2d265441c1aa22407dab255944e4c0e. L'esito riguarda l'idoneita delle coppie al protocollo DQ e lascia aperta la validazione scientifica.
