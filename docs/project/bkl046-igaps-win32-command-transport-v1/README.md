# BKL-046 · Trasporto Win32 del comando IGAPS

Il trasporto riceve l'intento del launcher e ne verifica l'impronta. Rilegge ticket, script e ricevuta di consegna, ricontrolla la prenotazione e conferma PID, FILETIME, sessione, HWND e controllo Edit. La richiesta è diretta esclusivamente al controllo posseduto. Il trasporto registra una ricevuta esclusiva prima di impostare il testo, verifica il testo riletto e invia un solo keydown Enter. La ricevuta di inoltro rimanda all'impronta dell'intento e resta in attesa del marcatore nativo.

Due repliche WinForms nella sessione interattiva di DSG‑Shared registrano un solo comando nel testimone originale. La finestra omonima estranea non riceve il comando. I casi negativi coprono autorizzazione mancante, prenotazione persa, controllo estraneo, ticket alterato e tentativi ripetuti. Anche una seconda istanza del trasporto con campo tornato vuoto viene bloccata dalla ricevuta persistente. Il testimone registra il testo e non esegue lo script.

Il collaudo usa il formato d'intento e la ricevuta attesi dal launcher IGAPS. Il controllo della console Qt dell'istanza PixInsight e il cablaggio del trasporto nel padre nativo restano da qualificare. PixInsight non è stato avviato.
