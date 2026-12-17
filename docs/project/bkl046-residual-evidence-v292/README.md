# BKL-046 · Rendiconto v292 e addendum di conoscenza

Il rendiconto aggiunge sette rapporti al registro v291. Gli ingressi sono stati riletti ai commit fissati in fonti.json e verificati contro le copie locali. L'addendum è vincolato all'impronta di v291.

- Nei calibratori RGGB la varianza d'apertura prima del debayer dipende dalla direzione e dal campione. La covarianza empirica delle pose scure conserva il vantaggio di varianza del debayer anticipato nei modelli a pari scala. Quando si includono bias del profilo e rumore modellato della sorgente, l'ordinamento dell'errore dipende dalla scala del segnale e dal guadagno ipotizzato.
- Le differenze di flusso R−G e B−G conservano in quasi tutti i casi l'ordinamento dei metodi dopo l'aggiunta della covarianza empirica fra colori. Nei mosaici reali, il rapporto in magnitudini B−G mostra esiti di ripetibilità diversi nei due campi.
- Il confronto B−R con Gaia XP usa coorti separate per lo zero e il controllo. Il vantaggio del debayer in M8–M20 si inverte omettendo il settore 14. Su IC 1805 il deposito CFA diretto rimane favorito nelle esclusioni con zero cromatico condiviso. La risposta spettrale e il guadagno dei sensori restano da qualificare.

L'aggiornamento collega cinque assi scientifici e tre criteri Owner. Restano aperti 25 assi in sette famiglie e 19 criteri Owner, con zero chiusure scientifiche. Servono ancora validazione nativa, accettazione del file di conoscenza finale e prova di trasferimento integrale.

Per riprodurre, salvare i byte di ogni oggetto GitHub indicato in fonti.json sotto il relativo nome leaf nella cartella fonti e avviare Python 3.12 con `consolida-v292.py fonti.json fonti NUOVA_CARTELLA`. Due esecuzioni hanno prodotto gli stessi byte. Il pacchetto di archivio include le fonti congelate.
