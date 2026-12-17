# BKL-046 · Supervisione della finestra originale IGAPS

Il supervisore lega richiesta, prenotazione, PID, FILETIME, sessione, HWND e impronte del deposito al processo posseduto. Acquisisce i pixel solo dopo la verifica del sigillo numerico e lo rilegge prima della chiusura. Richiede un solo invio di WM_CLOSE. L'esito positivo richiede codice zero sull'handle originale e la scomparsa della stessa finestra.

Il collaudo riusa i moduli Windows fissati del precedente pacchetto CFA. Due repliche in una sessione interattiva di DSG‑Shared aprono una finestra testimone e una finestra omonima estranea. Il caso positivo verifica i pixel, l'unico WM_CLOSE, l'uscita e il rifiuto di una seconda chiusura. I quattro casi negativi riguardano HWND estraneo, sigillo alterato, impronta della cattura errata e stesso PID con istante di creazione diverso. La finestra estranea rimane sempre viva durante la prova.

Le finestre e gli handle sono reali, mentre il sigillo numerico è sintetico. Gli screenshot sono conservati nell'archivio locale e sullo storage, senza pubblicarli su GitHub. Il launcher deve ancora legare questo supervisore al terminale PixInsight e alla prova di uscita autenticata. Nessun avvio PixInsight e nessuna richiesta al coordinatore.
