# BKL-046 — Argomenti di avvio CAL-9560 per una nuova istanza

La candidata rilegge l'eseguibile e i tre file del renderer e verifica che gli argomenti avviino una nuova istanza con il solo script generato. Il percorso usa --run come nella verifica ImageAnalysis. Prima dell’avvio il ticket e il claim devono essere assenti. Il ticket firmato potrà essere emesso dopo l’associazione del processo originale sotto la prenotazione R4.

La verifica usa uno staging NTFS nuovo e il renderer v783. Il caso integro passa. I sette casi mutati riguardano modalità automatica, istanza esistente, script aggiunto, uscita forzata, prenotazione diversa, entry alterata e segnale di ticket anticipato. La prova non avvia PixInsight. Restano da qualificare il comportamento di --run, il tempo di associazione e i controlli grafici con il processo nativo ammesso.

Per riprodurre, concatenare startup-check.cjs e test-tail.cjs ed eseguire il file con Node 24, passando il percorso degli input v783 e uno staging locale vuoto.
