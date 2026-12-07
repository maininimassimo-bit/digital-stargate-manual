# Collaudo NTFS di prepare per l’API-probe R4

Il collaudo esegue il provider R17 e il suo archivio delle evidenze su DSG-Shared, sul volume NTFS O: ospitato sul disco fisico K:. Usa i due descrittori congelati della candidata BKL-051 condivisa con il lavoro BKL-046. Carica i moduli con verifica SHA-256 e usa il runtime Python verificato del servizio di firma.

Per ogni descrittore, il provider crea e rilegge 21 file, inclusi la dichiarazione di presa in carico, lo script generato, 18 copie di sorgenti attestate e il relativo indice. Il risultato contiene 20 pin per il successivo blocco delle letture. Il collaudo verifica che la ripetizione di prepare venga respinta, che una directory o un file preesistenti conservino i loro byte e che una modifica ai soli metadati produca un rifiuto persistente anche dopo il ripristino del timestamp.

I percorsi di output e la destinazione d’archivio del provider sono directory temporanee sullo stesso volume. La callback di ammissione verifica il perimetro del dato di prova e quella per il percorso nativo o grafico fallisce se invocata. Le due esecuzioni usano processi Python separati e i loro JSON devono coincidere byte per byte.

Questa prova verifica il provider base e le primitive di I/O effettive. Restano da verificare il prepare end-to-end con l’estensione della factory che copia le fonti comuni e le preimmagini della prenotazione, le revisioni applicabili alla candidata e l’ammissione canonica. Il test non ha aperto il registro canonico, richiesto ammissioni, inviato comandi prepare al bridge, eseguito lo script generato o avviato PixInsight. Nessuna validazione scientifica è attribuita a questo esito.
