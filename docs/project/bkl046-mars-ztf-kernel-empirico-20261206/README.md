# Flusso ZTF dopo la correzione empirica della larghezza

Il test stima la differenza mediana dei momenti stellari a 6 pixel in una metà dei settori e la usa per costruire un kernel a varianza discreta controllata. Nell'altra metà verifica il momento residuo e il flusso. Il confronto include l'immagine senza filtro e il kernel determinato dal seeing nominale. Le tre misure condividono centroidi, stelle, supporto valido e anello di fondo. Per ogni variante il fattore fotometrico è stimato soltanto sui settori di addestramento.

Su Orion sono valutabili entrambe le metà in tutte le tre epoche. Il P90 della differenza assoluta dei momenti scende in tutti e sei i confronti rispetto a entrambe le alternative. A raggio 7 pixel il P90 dell'errore di flusso migliora in quattro casi su sei rispetto sia all'immagine senza filtro sia al kernel nominale. A raggio 3 pixel migliora in due casi su sei rispetto all'immagine senza filtro e in tre su sei rispetto al kernel nominale. Nella prima notte e prima metà verificata il P90 dei momenti passa da 0,833 a 0,241 arcosecondi quadrati, mentre il P90 fotometrico a 3 pixel sale dal 2,46% al 3,15%.

Per M20 rimangono rispettivamente 8, 11 e 9 stelle sul supporto comune. In ogni epoca una metà ha meno di cinque stelle. Si conservano il conteggio e le misure individuali, senza calcolare il P90 aggregato per metà.

Le epoche condividono la stessa immagine di riferimento in ogni campo. Il test misura la trasferibilità fra settori del medesimo rivelatore e non qualifica una PSF assoluta, una soglia di accettazione o un processo nativo PixInsight/MARS.

Per riprodurre usare l'ambiente e i dossier pubblici delle misure dei momenti. Passare alla riga di comando la radice dei dossier e un file di uscita nuovo. Le due esecuzioni hanno prodotto lo stesso SHA-256 fb50b49495cd4a25ff7af9939ce5e1d0ee5c612d7d91a4f292aebae2a7a48343.
