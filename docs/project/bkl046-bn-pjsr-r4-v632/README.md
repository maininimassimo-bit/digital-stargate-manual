# BKL-046 — Reperti PJSR vincolati al rilascio R4

Il banco esegue in Node il programma PJSR preparato dal padre sotto prenotazione R4, usando sostituti delle API PixInsight. Il normalizzatore lega i file di avvio e fine, il messaggio di console e i reperti XISF alla richiesta, alla prenotazione e all'identità del processo testimone. Verifica tutti i campioni prima di scrivere e rileggere il rapporto che precede il rilascio.

| Scenario | XISF verificati | Chiamate di rilascio | Registro isolato |
| --- | ---: | ---: | --- |
| Reperti completi | 24 | 1 | Rilascio confermato |
| Prenotazione alterata nel messaggio di console | 0 | 0 | Prenotazione trattenuta |
| Record di un caso mancante | 0 | 0 | Prenotazione trattenuta |
| Risposta di rilascio persa | 24 | 1 | Rilascio confermato alla rilettura |

Il programma PJSR viene eseguito dopo l'uscita del testimone in questo banco. Messaggio di console e XISF sono prodotti mediante sostituti di test. Resta da collegare l'osservazione della finestra prima della chiusura del processo originale. PixInsight è rimasto chiuso e l'impronta di active.json di produzione è stata verificata prima e dopo.

[Riscontro](riscontro.json) · [Banco R4](collauda.cjs) · [Normalizzatore e sigillo](sigilla-pjsr.py)
