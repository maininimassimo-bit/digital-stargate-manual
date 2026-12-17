# BKL-046 N11B · Codice breve legato alla ricevuta

Il punto di ingresso candidato stampa un codice breve dopo il marker terminale completo. JavaScript e Python ricavano il codice dalla prenotazione R4, dall'impronta dello script e dall'impronta della ricevuta numerica. Il controllo esige una sola occorrenza attesa sia nel registro PJSR custodito sia nelle righe osservate. I marker completi restano obbligatori nel registro. Un codice alterato, mancante o ripetuto e un registro riferito a un'altra ricevuta sono respinti.

La replica Node/Python ha superato 21 casi, inclusi 19 rifiuti. Ha trovato nel registro emulato il codice calcolato indipendentemente da Python. Con codici realmente derivati da tre ricevute di prova, l'OCR locale ha letto correttamente la coppia prevista in 2 configurazioni su 6, entrambe con Consolas a 18 pixel. Le sostituzioni e le righe mancanti hanno prodotto zero corrispondenze. Il risultato estende il precedente benchmark con codici fissi e mostra che l'OCR esatto dipende anche dalle cifre e dalla dimensione.

L'OCR resta un ramo sperimentale che puo fermare una prova valida. Prima dell'uso su PixInsight occorre verificare la resa della console Qt e il collegamento al supervisore. La candidata non e stata eseguita in PixInsight. Nessuna ammissione canonica e nessuna chiusura scientifica.
