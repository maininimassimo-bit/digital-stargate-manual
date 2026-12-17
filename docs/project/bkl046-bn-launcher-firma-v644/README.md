# BKL-046 — Firma del peer nella composizione del launcher nativo

Dopo la verifica delle revisioni e della disponibilità del peer, il launcher può emettere un'assegnazione firmata per il figlio osservato dal padre sotto R4. Prima di restituire la custodia alla barriera di rilascio, verifica la firma del peer del preflight, rilegge l'assegnazione e i sei artefatti della finestra, esige 24 XISF e rilegge nuovamente tutti gli artefatti firmati. Una ricevuta finale con creazione esclusiva lega l'attestazione alla custodia dei reperti. La barriera riceve l'impronta di questa ricevuta.

Il banco offline ha riusato i reperti della finestra e i record R4 del testimone reale v642. Le nuove firme e i metadati in formato nativo sono simulati. Il banco ha prodotto una ricevuta nel caso integro e l'ha negata con assegnazione o figlio alterati, firma di un altro peer, 23 XISF o modifiche successive alla verifica.

L'audit del launcher ha verificato i file puntati e si è fermato prima dell'ammissione. Mancano ancora un'installazione di fiducia con ruoli qualificati e l'integrazione dell'ingresso per l'autorità. La prenotazione MARS resta trattenuta. PixInsight è rimasto chiuso.

[Riscontro](riscontro.json) · [Launcher](launcher.cjs) · [Vincolo della finestra](vincolo-finestra.cjs)
