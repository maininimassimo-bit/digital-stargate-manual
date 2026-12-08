# BKL-046 · Preflight della cattura dello startup

Windows Performance Recorder su DSG-Shared espone FileIO.Light e Network.Light. Il tentativo di avviare i due profili a memoria con il token standard ha restituito 0xc5585011 prima di iniziare. Lo stato WPR risultava inattivo prima e dopo. Process Monitor presente in locale ha firma Authenticode valida. Il banco non ha avviato Procmon né modificato firewall, privilegi, configurazione di audit o impostazioni PixInsight. [WPR](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/introduction-to-wpr) · [Process Monitor e registrazione dello startup](https://learn.microsoft.com/en-us/troubleshoot/windows-client/shell-experience/troubleshoot-apps-start-failure-use-process-monitor)

Il testimone Python è stato eseguito senza raccolta. Produce una scrittura nel proprio work, una in una directory sorella temporanea e una connessione TCP esclusivamente a 127.0.0.1. Rilegge i file, controlla il contenuto ricevuto e restituisce PID del padre, PID del figlio, radice e porta per confrontare una futura traccia. Pulisce le proprie directory temporanee.

Il verificatore CSV rifiuta avvio mancante, uscita mancante, PID riusato e padre inatteso. Nei casi sintetici associa l'evento di rete e la scrittura esterna al figlio corretto. L'esportazione Process Monitor storica è stata letta localmente e rifiutata per l'assenza dello startup del testimone richiesto. Il rapporto esportato non include dati della traccia storica.

Per una qualifica reale, la cattura deve iniziare prima del testimone, includere processi, file, registro e rete, conservare tutti gli eventi pertinenti senza drop e fermarsi dopo l'uscita. Occorre confrontare gli eventi con il riscontro del testimone e quindi verificare lo stesso perimetro nel futuro avvio PixInsight ammesso. Il CSV riporta percorsi lessicali e candidati a scrittura; la risoluzione di alias, mapping, accessi indiretti, eventi persi e l'identità di processo per tempo di creazione richiedono il PML/ETL e riscontri indipendenti. Il parser non convalida la copertura della raccolta e non equivale a un isolamento.

Prova logica ripetibile offline con Python, omettendo il percorso facoltativo di un CSV storico se indisponibile:

    python -I -S -B collauda.py replica.json

La raccolta privilegiata sul testimone resta aperta. Nessuna ammissione canonica e PixInsight chiuso.
