# BKL-046 · Generazione delle sorgenti Variable15

Il renderer genera lo script per il motore PJSR e il bridge Node per BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001. Il descrittore vincola l’operazione, il manifest candidato, il binding dei percorsi e i moduli. Il formato del binding sul canale resta quello verificato dal ticket. L’endpoint passa allo storage la stessa verifica di autorizzazione.

Il collaudo ha confrontato due render, verificato la sintassi con Node e avviato il bridge di prova su due copie alterate. Il bridge ha rifiutato il descrittore e il modulo ticket quando le impronte non coincidevano. Il renderer ha rifiutato inoltre operazione, manifest candidato, modulo e directory della richiesta difformi. Il rapporto riporta l’impronta del soggetto e i dodici moduli verificati.

Per riprodurre, usare collauda.cjs con lo staging dei moduli, una nuova directory di lavoro e il percorso assoluto del runtime Node. Il test usa un descrittore di fiducia fittizio per verificare i rifiuti prima dell’avvio. La verifica della sintassi sotto Node lascia da collaudare l’esecuzione nel motore PJSR. Il collaudo non ha richiesto ammissioni, letto il registro canonico o avviato PixInsight.
