# BKL-046 — Ricevuta terminale M20 vincolata agli oggetti NTFS

La candidata V2 trasporta l'identificativo NTFS insieme al digest e alla lunghezza di baseline, snapshot e console. Il server confronta la baseline con il pin già custodito per la stessa richiesta. Richiede tre identificativi distinti, confronta i pin dichiarati con quelli riletti dagli handle e conserva il vincolo al processo originale, alla continuazione, alla richiesta e alla prenotazione. Il lettore posteriore rifiuta pin mancanti, alias, snapshot con contenuto diverso e schema terminale V1.

Il collaudo ha usato una pipe Win32 locale, processi distinti e tre file su NTFS mantenuti aperti. Il controllo della pipe verifica il PID e il tempo di creazione del processo client. Sono stati eseguiti dodici casi terminali e quattro alterazioni del verbale nel lettore indipendente. L'assenza del riscontro diagnostico produce una ricevuta inconclusiva. Le dichiarazioni alterate o di un'altra richiesta sono respinte.

La diagnosi MARS, il consenso precedente di Orione e l'ammissione R4 sono simulati. Il chiamante candidato è stato aggiornato e verificato a livello sintattico. Restano da qualificare il launcher composto e la produzione di questi pin nella prova nativa. Nessuna esecuzione PixInsight o chiusura scientifica.
