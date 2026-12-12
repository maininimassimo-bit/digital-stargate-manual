# BKL-046 · Renderer e ticket G191B2B

Il renderer fissa l'operazione R4 BKL046_G191B2B_9661_DSG_SHARED_001, la fixture e i dodici moduli. Genera uno script per la build 1719, un descrittore dedicato alla richiesta e un ingresso Node che rifiuta i byte alterati. L'emittente e il consumatore del ticket usano un dominio di firma G191B2B distinto. Il ticket viene pubblicato solo dopo le due verifiche dei record trattenuti e della vitalità del processo originale.

Il collaudo ha generato lo script e ne ha verificato la sintassi dopo la direttiva PJSR. Un processo Node reale ha rifiutato il descrittore alterato. Un altro ha consumato il ticket controllando il PID del proprio padre. Una seconda lettura operativa ha trovato il claim già presente e si è fermata. Sono stati respinti anche l'operazione CAL-9560 sostituita, una fixture diversa, un modulo alterato, una directory di richiesta incoerente, un padre diverso, un record originale alterato e una scadenza superata.

Le due esecuzioni hanno dato gli stessi riscontri. La chiave è effimera e i record R4 e la verifica di vitalità sono emulati. Rimangono da qualificare la custodia reale del firmatario, l'osservazione della finestra e il rilascio del processo originale nella catena completa. Nessun avvio PixInsight e nessuna ammissione canonica.

Per riprodurre, passare a genera.py le cartelle del renderer CAL-9560 v783 e del suo emittente e una destinazione nuova. Aggiungere i moduli invariati dal renderer, i moduli numerici dalla fixture G191B2B e quelli del bridge dall'integrazione G191B2B. Eseguire collauda.cjs con lo staging completo e una nuova directory di lavoro locale. [Verifica post-uscita](../g191b2b-postuscita-20261203/README.md)
