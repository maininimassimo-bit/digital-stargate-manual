# NGC288 · Verifica della ricevuta di console

Il modulo rilegge il ticket del testimone FITS, lega i byte della console all'impronta dichiarata dal processo padre e verifica prenotazione, operazione, PID, sessione e tempo di creazione. Accetta una sola riga di esito per la sonda. Richiede un esito esplicito per tutti i dodici FITS e ricalcola l'orientamento comune e i limiti dei residui ammessi dal piano.

Due collaudi offline hanno prodotto lo stesso rapporto. Una lettura fallita ma coerente resta registrabile. Dieci casi vengono respinti, fra cui esito positivo non sostenuto, marker duplicato, campione oltre il limite, PID o sessione diversi e replica dichiarata nativa.

Il modulo verifica l'evidenza fornita dal processo padre. L'origine effettiva della console, l'uscita sullo stesso handle e la lettura in PixInsight richiedono ancora una sessione ammessa. Nessun avvio o richiesta R4 in questo collaudo.
