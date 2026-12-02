# BKL-046 — Testimone interattivo del terminale v612

La finestra testimone WinForms è stata osservata tramite Computer Use nella sessione interattiva di DSG-Shared. PID, FILETIME e HWND concordano con il processo osservato da Windows e con l'handle originario mantenuto dal padre fino a uscita zero. Il testimone si è chiuso con il proprio timer, senza input sul desktop.

Il provider non restituiva document_text. Il terminale compariva come Value di un campo nell'albero di accessibilità, con prefisso e ID del controllo. Un parser che cerca il terminale solo a inizio riga lo perderebbe. Il parser candidato riproduce l'estrazione sul riscontro effettivo e respinge cinque alterazioni. La cattura e l'albero originali sono conservati su H:. Il testimone non qualifica i controlli grafici o la console di PixInsight.
