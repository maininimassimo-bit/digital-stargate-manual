# BKL-046 MARS ZTF v9 — Permessi sugli handle dei processi

Una concessione temporanea per il SID previsto aggiunge al descrittore del
processo i soli diritti SYNCHRONIZE e PROCESS_QUERY_LIMITED_INFORMATION.
Il lettore può controllare il PID, il tempo di creazione e la sessione. La
DACL originale viene riletta dopo il ripristino.

Nel collaudo con token ristretto la lettura era negata prima della concessione e
dopo il ripristino. Durante la concessione il peer atteso ha letto il processo,
mentre un altro SID è stato respinto. Anche il peer atteso non ha potuto
ottenere i diritti di terminazione, lettura o scrittura della memoria,
duplicazione dell'handle o modifica della DACL.

Il collaudo ha usato un processo testimone e token temporanei. Non ha
registrato un servizio o avviato PixInsight.
