# BKL-046 — Coppie DECam candidate per il confronto bordo-centro

La ricerca pubblica NOIRLab ha restituito 91 immagini r InstCal nell'intervallo e nell'area congelati. Ho confrontato i metadati dei file e del singolo HDU S12. Con le soglie definite dal codice, 670 delle 800 coppie ordinate considerate hanno copertura approssimata nei primi 64 pixel del bersaglio e nel centro della posa di riferimento.

Per il primo controllo sono state congelate le due coppie in cima alla graduatoria. Sono quattro esposizioni da 55 s di due notti del programma 2023A-248307. Per ciascuna coppia la proiezione approssimata prevede 1.260 blocchi da 16 pixel nella fascia bordo-centro richiesta.

L'ordinamento usa TAN con i termini lineari degli header TPV disponibili nei metadati. Restano da verificare la proiezione FITS completa e il supporto DQ, da acquisire con gli estratti SCI della stessa posa. I conteggi contengono coppie ripetute e orientate, non visite indipendenti. Nessun pixel scientifico è stato letto in questa fase.

[NOIRLab Astro Data Archive, esempi delle API](https://github.com/NOAO/nat-nb)