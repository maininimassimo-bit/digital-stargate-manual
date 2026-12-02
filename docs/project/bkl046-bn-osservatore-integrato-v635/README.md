# BKL-046 — Osservatore grafico riutilizzabile per il launcher R4

L'adattatore conserva in memoria la finestra osservata, il comando Chiudi e le impronte della schermata e dell'albero di accessibilità. Verifica PID, ora di creazione, immagine del processo, sessione e HWND usando il componente Windows già collaudato per BKL-051. Il clic richiede una valutazione esplicita della stessa osservazione e una nuova verifica dell'identità. Dopo un clic dall'esito incerto l'istanza rifiuta ulteriori azioni. Prima di pubblicare il record finale attende il riscontro del padre e verifica la scomparsa della finestra.

Nel banco live su DSG-Shared, Computer Use ha letto il terminale del testimone WinForms, inviato un solo clic e verificato la scomparsa della finestra. Il padre ha osservato uscita zero sull'handle originale 644,1 ms dopo il clic. Il rapporto associa la finestra ai 24 XISF sintetici e R4 ha confermato un solo rilascio nel registro isolato.

Il banco offline ha verificato nove casi, inclusi una conferma ricevuta da un contesto JavaScript diverso, un'identità cambiata, un terminale duplicato, un clic incerto e un'uscita diversa da zero. Durante la prima acquisizione live il confronto rifiutava l'oggetto di conferma passato da un altro contesto JavaScript. Il confronto aggiornato verifica campi e valori e il secondo tentativo ha usato una nuova osservazione prima dell'unico clic.

La valutazione visiva della finestra resta esplicita nel kernel interattivo. PixInsight è rimasto chiuso e il collaudo non ha richiesto ammissione di produzione. La qualificazione su PixInsight e la revisione del launcher di produzione restano aperte.

[Riscontro live](riscontro-live.json) · [Casi offline](riscontro-offline.json) · [Adattatore](osservatore.cjs)
