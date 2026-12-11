# BKL-046 · Riscontri R18 R9 e preparazione della cattura di startup

La replica del custode e del launcher R9 arriva a START con entrambi i descrittori. Ciascun testimone verifica il permesso, resta associato all’handle originale ed esce con codice 0. Le due prenotazioni di replica restano trattenute. I descrittori fissano 79 riferimenti e 30 moduli Python. Il banco usa firme effimere.

ARB e RQ hanno approvato tecnicamente il solo osservatore di prenotazioni precedenti e hanno verificato 25 pin. RQ ha rilevato che il chiamante non limita ancora l’attesa di uscita del processo osservatore. La qualifica del launcher completo, la fiducia per la produzione, lo startup nativo e la supervisione grafica restano aperti.

Il preflight WPR ha verificato la firma Microsoft, i profili FileIO.Light, Network.Light e Registry.Light e la presenza di eventi di processo in ciascun profilo. Il testimone ha scritto dentro e fuori dalla sua directory di lavoro, aperto una connessione su loopback e letto una chiave pubblica di Windows in sola lettura. Il suo riscontro non contiene il valore del registro. Il token ordinario è stato respinto prima della cattura e WPR risultava inattivo dopo il controllo.

Il blocco Capture richiede una PowerShell elevata di DSGSetup in DSG-Shared. Lo script avvia una sessione WPR dal nome univoco e arresta o annulla soltanto la propria sessione. L’ETL resta sul volume O. La verifica della copertura e degli eventi persi richiederà l’ETL e il log della sessione. [Opzioni WPR](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/wpr-command-line-options)

Per riprodurre il preflight usare il blocco Collauda-Wpr-Testimone.ps1 in modalità Inspect nella directory O:\BKL046-R18-WPR-Testimone-Nominato-20261208. Il banco R9 è riproducibile con il soggetto pubblicato e node collauda.cjs su DSG-Shared. Nessuna cattura privilegiata, installazione, ammissione canonica o esecuzione PixInsight.