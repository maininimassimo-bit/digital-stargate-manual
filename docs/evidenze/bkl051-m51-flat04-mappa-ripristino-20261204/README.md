# BKL-051 M51 — Mappa delle fonti per il ripristino di FLAT04

La mappa conservata su K associa ogni dipendenza dichiarata alla copia verificata. Delle 125 righe, 114 risolvono nello ZIP FLAT04, dieci nello storage Work e una, PixInsight build 1706, nell'archivio di recupero.

Il controllo ha verificato anche le 26 impronte esplicite dei file e del bootstrap nel piano finale. Il runbook storico vincola un eseguibile Python distinto. Anche quel binario è stato ritrovato negli archivi e confrontato per SHA-256. L'impronta di ingresso del bootstrap è stata ricalcolata dal suo letterale, senza eseguirlo. Due letture hanno prodotto la stessa mappa. Variazioni di dimensione o impronta di PixInsight sono state respinte.

La mappa copre i file e i vincoli espliciti del piano. Le dipendenze del runtime oltre agli eseguibili fissati, la ricostruzione dell'ambiente e la riesecuzione nativa restano da verificare.
