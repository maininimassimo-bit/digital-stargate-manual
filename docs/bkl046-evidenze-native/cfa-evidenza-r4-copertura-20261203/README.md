# BKL-046 · Provenienza degli esporti CFA

Il verificatore associa l'intenzione di avvio, lo staging, la ricevuta e le impronte dei quaranta esporti all'identità osservata del processo originale. Prima della chiusura confronta la prenotazione R4, i record active/acquired/original, il frame ricevuto e l'handle ancora attivo. Dopo l'uscita rilegge gli stessi byte e richiede identità invariata e codice zero sia sull'handle sia sul Popen.

Il collaudo con record e handle simulati esercita i due passaggi positivi e sei rifiuti. Respinge frame difforme, PID diverso, uscita con errore, modifica del record originale, modifica della ricevuta e modifica di un export. I file FITS simulati in questo collaudo rappresentano soltanto byte da vincolare. Formato e contenuti numerici sono verificati dal [comparatore separato](../cfa-comparatore-copertura-20261203/).

Per riprodurre il collaudo eseguire collauda.py con il percorso di r4_drizzle.py dalla cartella BKL046-Drizzle-R4-evidence-v1. Il futuro supervisore deve fornire le osservazioni dagli handle reali e proteggere il digest restituito tra i due passaggi. Il verificatore non avvia processi, comanda la chiusura o rilascia il gate. Nessuna prova nativa eseguita.
