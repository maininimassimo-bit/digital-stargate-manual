# BKL-046 DECam V4. Pacchetto operativo per revisione

`runtime.zip` raccoglie i moduli dell’ingresso del broker, del firmatario, del consumo persistente, della rilettura R4 e dell’osservatore. Il manifest associa ogni file al blob pubblicato o al membro corrispondente dell’archivio congelato del padre scientifico. Riferisce anche l’archivio del padre e le 22 dipendenze esterne rilette su DSG-Shared, fra cui il coordinatore R4 e il runtime Windows.

Due ricostruzioni hanno prodotto gli stessi byte. Un’estrazione in una directory nuova ha caricato l’ingresso e il canale dell’osservatore, riletto i riferimenti R4 e ottenuto l’impronta del manifest dell’osservatore. L’ingresso e il figlio Node hanno respinto il token ordinario. La sostituzione di un file nella copia di prova è stata respinta.

Il pacchetto è destinato alla revisione e all’installazione protetta. Il punto d’ingresso Windows SCM deve consegnare al broker la richiesta, le prove autenticate, la configurazione delle directory protette e il manifest osservato. Restano da verificare la configurazione con il SID reale in sessione 0 e l’abbinamento all’osservatore interattivo. Servono l’attestazione, le revisioni e il mandato di deployment previsti prima della qualifica operativa. Il pacchetto non contiene chiavi private e non è stata richiesta l’ammissione R4.
