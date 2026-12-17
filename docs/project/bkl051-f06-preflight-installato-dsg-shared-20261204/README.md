# BKL-051 F06 · Verifica della candidata installata su DSG-Shared

I 158 membri dello ZIP sul K fisico coincidono byte per byte con il montaggio su O, inclusi i 24 moduli launcher e i 125 moduli Python. Coincidono anche le impronte di Python, Node, dell'eseguibile PixInsight 1.9.6 e dei due wrapper. Il controllo installato del coordinatore rilegge sei file fra cui CURRENT.json, manifesto, due sorgenti e due ricevute. [Dossier della candidata](../bkl051-f06-dossier-ingressi-qualifica-20261204/README.md)

In tre chiamate per ciascuna delle due riletture, il modulo preflight della candidata ha visto la sessione 0. Ha confermato il PID del padre e la sessione interattiva 2 per il processo Python. Il risultato F06_RUN_PROCESS_INVENTORY è stato restituito perché il conteggio PixInsight era 1, mentre il controllo richiede zero istanze. L'istanza già presente e la prenotazione MARS trattenuta risultano ancora presenti a fine lettura.

La verifica usa una copia locale degli script di sola lettura dopo averne confrontato le impronte con l'archivio. I report delle due esecuzioni sono identici. Il controllo riguarda inventario e installazione. Fiducia di produzione, acquisizioni reali della camera e del monitor e ammissione R4 restano richieste per la prova scientifica. [Rapporto](riscontro.json)
