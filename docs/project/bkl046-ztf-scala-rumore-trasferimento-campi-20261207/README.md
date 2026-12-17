# BKL-046 · Trasferimento della scala di rumore ZTF fra M20 e Orione

Cinque coppie di M20 e due di Orione, per 14 notti distinte. La scala robusta si stima sulle coppie di un campo e si valuta sull'altro. Le 332 posizioni di M20 e le 581 di Orione sono quelle dei riscontri congelati. I riferimenti WCS si confrontano secondo l'ordine cronologico delle esposizioni.

Da M20 a Orione, la correzione peggiora l'errore di scala in entrambe le coppie per tutti i percorsi. In direzione opposta, per le pile GLS migliora una coppia su cinque in ciascuna combinazione di griglia e peso. Con i pesi inversi alla varianza degli ingressi, l'errore mediano della pila passa da 0,153 a 0,132 sulla griglia precedente e da 0,117 a 0,157 su quella successiva. Per il fit congiunto sui pixel originali nessuna coppia migliora in alcuna direzione. La voce native nel JSON indica il fit sui pixel originali.

I percorsi condividono esposizioni. Il cambio di campo coincide con cambi di epoca, coorte e selezione delle posizioni. Le misure sono limitate a questi campi, allo stesso rivelatore e alla stessa banda. Per la prossima qualifica della scala, occorre un campo di verifica distinto all'interno di condizioni comparabili, oppure una calibrazione indipendente sul campo bersaglio prima di misurare gli esiti.

Per riprodurre, passare a misura.py i due riscontri originali del fit congiunto contro la pila, nell'ordine M20 e Orione. Il programma controlla entrambi gli SHA-256. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna esecuzione PixInsight e nessuna chiusura scientifica.