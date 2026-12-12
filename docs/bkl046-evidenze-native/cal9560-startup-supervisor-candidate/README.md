# BKL-046 — Supervisione CAL-9560 dopo l'avvio con script

La candidata ammette la cattura dopo un claim di avvio coerente con il ticket, la prenotazione e PID e FILETIME della finestra originale. La verifica richiede l’autorità del chiamante sul ticket firmato. Rilegge il ticket e il claim e ricontrolla lease e finestra prima di accettare il passaggio. Il lettore Win32 salta i controlli Edit vuoti quando cerca il marcatore, conservando i limiti e l’identificazione della finestra.

Nel caso valido il testimone apre la finestra, deposita lo ZIP e consente cattura e chiusura senza invio nella console. Con un claim di PID diverso il supervisore arresta il flusso prima di cattura e chiusura. Ticket, claim e ammissione sono simulati. Il testimone è WinForms e riutilizza le metriche v785.

Riproduzione su DSG-Shared. Preparare gli input del testimone v782 e il verificatore dell’archivio v785 come in bkl046-saturation-window-bound-archive. Nello staging usare native_parent.py, owned_console.py, testimone.ps1 e replay.py di questa cartella. Passare a replay.py gli input, una nuova destinazione vuota e lo ZIP v785.
