# BKL-046 | Propagazione degli ERR ACS nel confronto Drizzle di N11B

Il controllo usa gli ERR dei FLC in elettroni e li converte in deviazioni standard del tasso dividendo per la durata di ogni posa. Le 128 coppie simulate per configurazione riusano gli stessi numeri casuali del modello a varianza costante. Cambia l'ampiezza per pixel. Restano fissi i pesi del ricampionamento, il supporto DQ, i pixel di uscita, il fit del piano e le coppie di vicini. Gli ERR devono essere finiti e positivi su tutti i pixel validi di ingresso. [Controllo a varianza costante](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/221adebf8c973b667177384ebc8ebf22b44089fa)

| Distanza angolare | Valori osservati entro l'intervallo simulato, varianza costante | Valori osservati entro l'intervallo simulato, ERR per pixel |
| --- | ---: | ---: |
| 0,05″ | 44/48 | 44/48 |
| 0,10″ | 41/48 | 42/48 |

L'intervallo usa il 5° e il 95° percentile di ogni configurazione. Il massimo valore assoluto della variazione mediana appaiata del coefficiente di Pearson è 0,00130 fra i confronti. Sei misure a 0,10″ restano sotto il quinto percentile con gli ERR per pixel. In questo campione, la variazione della componente diagonale del rumore sposta poco la risposta e lascia persistenti quasi tutti gli scarti a 0,10″.

I conteggi riusano quattro coppie di esposizioni in tre ritagli. La simulazione mantiene indipendenti i pixel d'ingresso. Restano aperti la covarianza propria dei FLC, gli effetti di registrazione e struttura del cielo, l'estensione a campi indipendenti e il confronto con PixInsight.

Riproduzione con `python -I -S -B misura.py MODELLO_COSTANTE RISCONTRO_POSE SUPPORTO_IDENTICO BASELINE_DQ PIANO_ERR RUNTIME_ASTROPY RUNTIME_DRIZZLE ARCHIVIO OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.