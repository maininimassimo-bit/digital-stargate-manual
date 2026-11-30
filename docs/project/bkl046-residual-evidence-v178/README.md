# BKL-046 · Scrittura esclusiva delle uscite Drizzle

L'endpoint riceve frame sequenziali su pipe. Prima di ogni operazione confronta l'identità della directory e l'autorità fornita dall'host. Ammette soltanto i nomi di output del test centrato, verifica digest e dimensioni e richiede le sentinelle prima dei piani. Una richiesta valida crea il file in modo esclusivo, forza la scrittura e rilegge gli stessi byte. Un errore chiude la sequenza e conserva quanto già depositato.

Il collaudo ha usato processi Node distinti, pipe Windows reali e file su O. Il caso riuscito ha riletto dal canale un piano da 16.384 byte. Gli otto casi negativi hanno coperto prenotazione estranea, sequenza obsoleta, piano corto, nome fuori perimetro, sentinelle mancanti, collisione, perdita di autorità e frame troncato. Il file preesistente è rimasto identico.

L'autorità usata nel collaudo viene da una fixture. Prima dell'uso nativo deve provenire dal supervisore che verifica la prenotazione attiva e il processo originale. Rimane da qualificare il client PJSR sullo stesso canale, insieme all'identità delle viste e alla cattura nella build installata. PixInsight è rimasto chiuso e il gate è rimasto intatto.
