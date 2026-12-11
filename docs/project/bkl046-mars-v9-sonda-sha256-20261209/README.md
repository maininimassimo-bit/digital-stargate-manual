# BKL‑046 · Selezione SHA‑256 nella sonda MARS v9 assemblata

La sonda di orientamento usa il selettore SHA‑256 `256` dichiarato nell'header PJSR installato. I tre moduli dell'ingresso che calcolano impronte usano lo stesso valore per il canale di ammissione, i FITS e le ricevute. L'assemblatore verifica le impronte aggiornate dei moduli.

Il replay esegue tutto l'ingresso assemblato con API PJSR e pipe simulate. Il codice precedente si ferma nella replica che omette la proprietà statica `CryptographicHash.SHA256`. Con il selettore numerico, l'ingresso produce la stessa sequenza con o senza la proprietà. Rilegge i due FITS reali, pubblica otto blocchi di campioni e il messaggio finale e chiude le due viste. Il verificatore seleziona il layout diretto con offset zero nei due modelli Astropy. Un token di ammissione errato è respinto prima dell'apertura delle immagini.

Il replay non determina se la proprietà statica sia presente nella build installata. Il risultato qualifica assemblaggio e gestione del caso in replica. I moduli candidati devono essere inclusi nel manifesto revisionato prima della prova nativa. PixInsight e il coordinatore canonico sono rimasti intatti.
