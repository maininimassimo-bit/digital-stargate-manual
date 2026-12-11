# Allineamento al limite dei frame del banco Qt R3

Nel primo collaudo combinato v2 tutte le otto fasi di firma di replica hanno avuto esito zero. Il driver ha poi riportato Invalid argument scrivendo verso il figlio. La diagnosi conferma che il piano e stato prodotto e che il worker SCM della fase Qt non ha ricevuto una richiesta. L'esecutore passava a read_reply un massimo di 65536 byte mentre l'implementazione R3 impone 32768. Il test di regressione ha riprodotto il rifiuto del massimo precedente e verificato la lettura del frame con il nuovo limite. Padre e osservatore usano ora il limite effettivo e l'invio rifiuta preventivamente i frame troppo grandi.

I servizi temporanei della prima prova sono risultati assenti. La replica e rimasta conservata. La v3 ha superato PlanOnly e non ha ancora avviato servizi, testimone o PixInsight. Il collaudo congiunto resta da ripetere dopo il controllo del delta.
