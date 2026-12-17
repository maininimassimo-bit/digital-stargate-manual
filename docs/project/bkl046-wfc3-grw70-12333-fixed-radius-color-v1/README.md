# BKL-046 · Ripetibilità dei colori a 5 pixel nel programma WFC3 12333

Ho riprodotto le 33 somme fotometriche delle 11 triplette valide a 5 pixel. Uso la calibrazione PHOTFLAM delle intestazioni e le stesse maschere, gli stessi centroidi e la stessa mediana del fondo. Propago ERR e, in due varianti, l’errore della mediana del fondo stimato con MAD oppure rimuovendo settori. Per i confronti fra visite medio prima i colori dei dither validi e confronto poi solo visite sullo stesso chip. [Supporto delle aperture](../bkl046-wfc3-grw70-12333-nested-aperture-veto-v1/README.md) · [Protocollo](protocollo.json)

Fra visite, la differenza assoluta mediana è 7,18 mmag e la massima è 31,74 mmag. Dieci dei 48 confronti superano tre volte l’incertezza stimata in ciascun modello. Tutti i superamenti ricadono su UVIS1, che contribuisce 45 confronti. Su UVIS2 è disponibile una sola coppia di visite, dalla quale derivano tre confronti di colore. Entro visita, la differenza assoluta massima è 17,97 mmag e due dei nove confronti superano la soglia in ciascun modello. [Riscontro](riscontro.json)

I conteggi condividono visite, dither e filtri e non sono prove statisticamente indipendenti. Le incertezze escludono termini sistematici di centratura e calibrazione. Il controllo riguarda unicamente l’apertura da 5 pixel. FILTER_COLOR/2 resta aperto e la correzione fra raggi richiede ancora un confronto valido a entrambe le aperture.

