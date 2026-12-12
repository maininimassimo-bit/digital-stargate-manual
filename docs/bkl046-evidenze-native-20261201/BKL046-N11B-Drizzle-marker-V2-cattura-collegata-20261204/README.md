# BKL-046 N11B · Cattura WinForms collegata ai marker V2

Il collaudo ha usato una finestra WinForms di prova viva, associata per PID, HWND, sessione e tempo di creazione. Il parser ha lavorato sui byte BMP acquisiti dalla sua area client e ne ha verificato l'impronta prima e dopo l'OCR. Il supervisore ha riletto il registro testuale di laboratorio, collegato alla ricevuta, e ha verificato di nuovo l'identità della finestra. Il registro del banco è preparato come fixture e la cattura proviene dalla finestra di test.

| Caso | Esito |
|---|---|
| Due marker V2 in ordine | Evidenza accettata in sola lettura |
| Duplicato | Tre righe fisiche, rifiuto |
| Marker mancante | Una riga fisica, rifiuto |
| Marker invertiti | Ordine discordante, rifiuto |
| Risposta col digest di un altro fotogramma effettivamente acquisito | Rifiuto del binding |
| Risposta con altro HWND | Rifiuto del binding |

Il controllo è stato ripetuto e ha prodotto lo stesso rapporto e le stesse impronte delle quattro catture. Il digest del rapporto è 1B4D7F6F79FF99F96EF6053A5CC7901FF745894AE7D3D227C71480FC73E526A9. Le immagini e i ritagli sono su H:. Il testimone è uscito correttamente e le tre impronte canoniche R4 sono rimaste invariate.

Il caso conforme riguarda un singolo vettore e una configurazione WinForms. La resa Qt, il registro PJSR custodito nel percorso operativo e il completamento scientifico restano da qualificare nella prova ammessa. L'esito non autorizza la chiusura. Nessuna nuova ammissione canonica e nessun nuovo avvio PixInsight.
