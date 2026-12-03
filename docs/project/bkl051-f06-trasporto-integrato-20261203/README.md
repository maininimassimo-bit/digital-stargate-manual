# BKL-051 F06 · Trasporto del pacchetto integrato con autorità di prova

Il collaudo ricompone le due correzioni F06 e usa il vero canale FD4 fra Node e il Python originario con 125 sorgenti fissati. La fixture modifica il binding all'osservatore per leggere solo il proprio registro sintetico. Le quattro chiavi effimere identificano ruoli di prova e nessuna chiave privata è scritta su disco. Gli script Node sono eseguiti da una replica verificata su O: per evitare il limite già osservato del resolver CommonJS sui percorsi UNC.

| Caso | Esito |
| --- | --- |
| STATUS seguito da EXIT | Chiusura del driver confermata, uscita zero |
| Grant firmato per un altro piano | Rifiutato dall'autorità del parent |
| RQ firmata ma collegata a un altro verbale ARB | Rifiutata dall'autorità del parent |
| Grant coerente con la richiesta, file del piano con hash diverso | Rifiutato dal lettore vincolato all'impronta |

Nei tre rifiuti il parent termina con codice 1 prima di creare staging o supervisore. Un comando EXIT già scritto nella pipe non equivale a una ricevuta di uscita ordinaria. Le directory output e ledger della fixture sono vuote. La replica con chiavi e soggetti distinti ha prodotto gli stessi esiti. Il piano della fixture è un file inerte, e il registro canonico è rimasto invariato.

Il controllo attesta il trasporto isolato e l'ordine dei rifiuti. Non è stato inviato START, non sono stati letti ingressi scientifici e non è stata richiesta alcuna ammissione R4. La fiducia di produzione, le revisioni e il preflight nel contesto autorizzato restano prerequisiti. [Pacchetto integrato](../bkl051-f06-pacchetto-candidato-20261203/README.md)
