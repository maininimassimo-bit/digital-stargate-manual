# BKL-046 · Calibrazione della larghezza gaussiana su stelle riservate

Settantanove stelle comuni alle quattro visite, divise in semipiani di stima e verifica. Si sceglie un fattore di larghezza per visita con i residui dei timbri di stima e si applica ai timbri riservati. Posizioni, maschere e modello del fondo restano gli stessi dei fit precedenti. Le correzioni di zero point non entrano nella prova.

I fattori scelti variano da 0,90 a 1,10 volte la FWHM del log e nessuno raggiunge il bordo della griglia. Nella prima coppia lo scarto mediano assoluto delle magnitudini tra visite varia da 0,218 a 0,248 mag con la larghezza del log. Con la larghezza stimata sui calibratori varia da 0,030 a 0,247 mag, a seconda del semipiano. Nella seconda coppia un semipiano in declinazione peggiora da 0,036 a 0,095 mag, mentre gli altri cambiano poco. La larghezza appresa riduce fortemente lo scarto in alcuni semipiani e non fornisce una correzione uniforme della scala tra visite.

La prova riusa le stelle nelle due partizioni e misura la trasferibilita in un solo campo. Restano aperti un modello spaziale addestrato su altri dati, l'accuratezza assoluta e il confronto PixInsight.

Riprodurre con Python 3.12 e OPENBLAS_NUM_THREADS=1, passando a larghezza.py la cartella fonti di BKL046-ZTF-Orion-Poisson-GLS-20261207 e il riscontro.json di BKL046-ZTF-Orion-PSF-Stelle-Reali-20261207. Due esecuzioni hanno prodotto lo stesso JSON.