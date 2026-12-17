# BKL-046 — Stato delle evidenze CAL-9560

| Componente | Evidenza | Passaggio ancora necessario |
| --- | --- | --- |
| [Argomenti di avvio](../cal9560-startup-arguments/) | Renderer v783 e staging NTFS, sette rifiuti. | Verificare che --run esegua lo script nella nuova istanza PixInsight. |
| [Ticket](../cal9560-ticket-issuer-candidate/) e [ponte](../cal9560-ticket-live-replica/) | Il ponte attende il binding R4 in un registro temporaneo e consuma un solo ticket firmato. | Verificare l'avvio e il binding nel runtime PixInsight. |
| [Osservazione Qt](../cal9560-qt-provider-observation/) | Binario e librerie rilette, sonda di sola lettura. | Osservare la console e la finestra originali dopo l'ammissione. |
| [Firmatario](../cal9560-deployment-trust-candidate/) | Controllo di scope e firme con chiavi effimere. | Installare un ancoraggio autorizzato e qualificare le chiavi dopo la revisione del launcher integrato. |
| [Finestra e rilascio](../saturation-window-guard-signed/) | Cattura, ZIP, uscita e ricevuta verificati nella stessa replica WinForms/R4. | Ripetere la catena con PixInsight e ricalcolare i risultati scientifici. |

La prova scientifica richiede un'ammissione canonica e risultati riproducibili sullo stesso processo PixInsight. Su DSG-Shared, la prenotazione MARS 4cbfc473-7bd6-4314-a58c-92728127a9e8 resta trattenuta e il bootstrap v507 richiede accesso elevato. Questo aggiornamento documenta la preparazione e le repliche.
