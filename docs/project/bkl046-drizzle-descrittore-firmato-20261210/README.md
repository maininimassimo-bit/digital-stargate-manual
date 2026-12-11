# BKL-046 Drizzle. Descrittore della prova vincolato alle firme

La verifica retrospettiva ha mostrato che v8 accettava un'impronta di descrittore diversa nel profilo operativo. La candidata v9 include un descrittore versionato e richiede la stessa impronta nel manifest, nel profilo, nelle approvazioni ARB e RQ, nel mandato di distribuzione e nell'iscrizione del provider. Anche il processo padre e il lettore della ricevuta verificano il legame con il manifest.

Due compilazioni hanno prodotto archivi identici. Le prove con chiavi effimere hanno verificato le firme dei tre ruoli e il rifiuto di impronte diverse o assenti. Il collaudo con una finestra testimone su DSG-Shared ha respinto anche il descrittore sostituito nei file NTFS della prova.

Il descrittore riguarda una prova tecnica del layout di 12 byte su PixInsight build 1719. Non prevede chiamate a DrizzleIntegration né accettazione scientifica. Restano le revisioni reali, il profilo operativo protetto e l'ammissione R4. PixInsight è rimasto chiuso.
