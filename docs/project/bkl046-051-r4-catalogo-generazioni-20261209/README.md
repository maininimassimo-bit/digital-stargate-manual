# Catalogo di pubblicazione R4 per F06 e MARS

Il compositore usa il candidato F06 con il limite M51 di 240 secondi. Richiede le impronte attestate del soggetto F06, del soggetto comune, della fiducia e del riscontro sotto blocco. Verifica le ricevute ARB e RQ nell'ordine previsto e confronta l'identità del registro precedente e dell'archivio con le verifiche già raccolte. Costruisce in memoria `CURRENT.json`, il selettore, la policy macchina e l'intento a cui dovrà riferirsi il mandato.

Il collaudo ha verificato 17 file del pacchetto e 24 fasi del mandato, terminando nell'ordine selettore, policy macchina, `CURRENT.json`. Ha respinto 13 casi, tra cui il vecchio soggetto F06, una prenotazione precedente ancora presente, un selettore con l'identità del lock e una ricevuta RQ priva del legame ARB. La ripetizione con gli stessi ingressi ha restituito gli stessi byte.

Il collaudo ha usato firme effimere e identità fittizie per gli oggetti nuovi. Per usare il compositore sul rilascio servono le ricevute autentiche e il riscontro dell'identità di servizio sui nuovi oggetti protetti. Nessuna scrittura sul registro di produzione e nessun avvio di PixInsight.
