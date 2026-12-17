# BKL-046 — Confronto della forma del fondo in banda r su IC 1805

Il test usa le 136 aperture comuni già misurate nelle tre pose CFHT, nelle quattro pose PS1 e nel mosaico IGAPS corretto per offset. Riusa le cinque partizioni spaziali congelate. Per ogni coppia stima guadagno positivo e offset sui punti esterni al blocco di verifica e al margine. Sul blocco trattenuto confronta le forme dopo aver sottratto una costante indipendente da ciascun vettore. Un secondo calcolo favorisce il confronto scegliendo sui punti di verifica il miglior singolo fattore positivo. Il minimo teorico è verificato numericamente impostando quel fattore al rapporto delle norme dei vettori centrati.

| Coppie | Confronti per partizione | Fit fuori campione valutabili | Fit entro 5% | Miglior limite di forma anche scegliendo la scala sui punti di verifica |
| --- | ---: | ---: | ---: | ---: |
| CFHT / CFHT | 15 | 15 | 5 | 3,2% |
| CFHT / IGAPS | 15 | 15 | 0 | 30,4% |
| CFHT / PS1 | 60 | 56 | 0 | 66,0% |
| PS1 / IGAPS | 20 | 20 | 0 | 74,3% |
| PS1 / PS1 | 30 | 30 | 0 | 41,0% |

I cinque esiti CFHT entro il 5% provengono dalla stessa coppia, 2235320 e 2235540. Nei 95 confronti tra osservatori la tolleranza resta fuori portata anche consentendo il fattore ottimale sui punti di verifica. Togliendo a turno un blocco dal punteggio, il limite più basso tra osservatori scende al 24,7%. Quattro confronti CFHT/PS1 non raggiungono la copertura minima di fit a guadagno positivo. Gli esiti e le astensioni sono conservati nel rapporto. I confronti riusano le stesse pose e non valgono come repliche indipendenti.

La diversa risposta spettrale, la PSF, le condizioni di posa e gli effetti spaziali non sono separati da questo test. Il limite vale per il modello additivo a costante per blocco e un singolo guadagno positivo. Le due pose CFHT più coerenti sono candidate per un controllo relativo della stessa banda, con una calibrazione indipendente ancora da verificare. Nessuna soglia assoluta in ADU, chiusura scientifica o prova in PixInsight.

Riproduzione su DSG-Shared con Python, NumPy 2.3.5 e cache vuota. Il programma misura.py riceve una nuova directory di output con il protocollo, la radice degli archivi su H e la directory delle librerie. Due esecuzioni hanno prodotto gli stessi byte. [Conservazione della struttura associata a MDW](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/8ac36537fd5c2b2da19e16fdd6daa3e733891def)

Rapporto SHA-256 `c5c4a7feff98c8e27cdfca4713c66355fcaf963744b0ac9675994eb089e73cf9`. Il fascicolo `BKL046-MARS-IC1805-banda-r-limite-scala-v1.zip` è stato verificato su H fisico. SHA-256 `5d31ecdb94cf28bd8be36da6cf8274e4aeea3bbfbe170f4f3820b7b8a708e59f`.
