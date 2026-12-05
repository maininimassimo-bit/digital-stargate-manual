# BKL-046 — Prequalifica del provider Qt di PixInsight

Il trasporto Win32 collaudato con WinForms accetta soltanto Edit e WindowsForms10.EDIT.*. Le librerie installate attestano Qt 6 e non identificano la classe del campo di comando effettivo. Il launcher richiede l’osservazione della finestra PixInsight prima di qualificare un trasporto di invio.

La sonda prende PID, FILETIME e HWND del processo originale già ammesso e trattenuto dal launcher. Verifica eseguibile, sessione e identità UIA. Riporta solo metadati dei controlli e disponibilità dei pattern. È di sola lettura. Eseguirla in un sottoprocesso con timeout di 10 secondi e confermare la proprietà dell’handle nel chiamante prima e dopo.

Sono state verificate le impronte del binario e delle librerie, la sintassi della sonda e il rifiuto di un processo estraneo. Il contenuto della finestra Qt e il percorso effettivo di invio restano da qualificare in una prova ammessa.
