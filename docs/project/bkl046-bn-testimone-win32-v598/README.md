# BKL-046 — Testimone Win32 v598

Il collaudo su DSG-Shared ha letto l'identità di tre processi Python e i codici di uscita 0, 37 e 259 dagli handle originali ottenuti da Popen. Il segnale Windows dell'handle distingue l'uscita 259 (STILL_ACTIVE come valore convenzionale) da un processo ancora in esecuzione. Il lettore respinge un PID diverso, un timestamp di creazione diverso e la richiesta di uscita anticipata.

Collaudo infrastrutturale. Restano da integrare la lettura nel launcher nativo e il legame con il processo PixInsight effettivo, la prenotazione R4 e l'evidenza scientifica. Il test non accede al registro R4 e non avvia PixInsight.
