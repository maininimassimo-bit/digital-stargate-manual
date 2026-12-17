# BKL-046 N11B · OCR a partire da catture di un testimone WinForms

Una finestra WinForms di prova, con stile senza attivazione, ha mostrato una coppia ordinata di codici visivi derivati da impronte di laboratorio. Un altro processo ha catturato la sua area client dopo aver verificato il PID proprietario dell'HWND. L'OCR WinRT it-IT ha letto ogni cattura originale e la stessa cattura ingrandita due volte, senza correzioni dei caratteri. Si sono provati font Consolas di 14, 18 e 22 pixel su fondo chiaro e scuro.

Entrambe le varianti hanno riconosciuto esattamente **4 dei 6** casi validi. Sono riusciti i tre casi su fondo scuro e quello chiaro a 18 pixel. L'ingrandimento non ha recuperato gli altri due. Nessuna variante ha accettato i 24 casi di prova con codice estraneo, mancante, invertito o duplicato. Il confronto verifica la coppia e l'ordine per questi vettori. La legatura indipendente dei ruoli al protocollo operativo resta da qualificare.

I due rapporti replicati coincidono byte per byte, comprese le impronte delle catture, conservate su H:. Il testimone è uscito correttamente. Le letture prima e dopo hanno confermato il medesimo HWND in primo piano e gli stessi record R4 trattenuti. Il banco ha catturato solo la propria finestra. Nessun input o cattura sulla finestra PixInsight, nessun avvio applicativo e nessuna nuova ammissione.

Il risultato riguarda una finestra WinForms e mostra ancora un rischio di rifiuto di coppie valide. La qualifica del canale N11B sulla console Qt reale resta aperta.
