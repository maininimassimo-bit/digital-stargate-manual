# BKL-046 · Custodia dello XISF calibrato prima di MGC

Il padre confronta il prodotto SPFC con il FITS prima di autorizzarne l’uso in MGC. Per la verifica finale accetta una sola rilettura con la stessa attesa di dimensione e SHA-256, dallo stesso handle Win32 mantenuto aperto. Un esito intermedio fallito o un’impronta finale diversa consumano il tentativo. I prodotti privi del controllo iniziale mantengono la lettura singola.

Due repliche con il FITS Orion verificato e uno XISF sintetico hanno confrontato tutti gli 8.376.324 campioni e 1.089 coordinate WCS. Windows ha rifiutato la scrittura concorrente. Il collaudo ha anche respinto un riscontro intermedio invalido, un digest finale diverso, il replay e il rilascio senza conferma di uscita.

Lo XISF era sintetico e il collaudo non ha avviato PixInsight. Restano da collegare il callback SPFC al processo padre e da osservare la produzione nativa dopo ammissione R4.
