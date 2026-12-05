# NGC288 · Variante candidata per il log nativo PJSR

La variante mostra la console senza animazione e registra una sola emissione del risultato mediante Console.beginLog, Console.flush e Console.endLog. Salva il ByteArray nella directory di esecuzione assegnata dal futuro processo padre. L'originale e i FITS congelati restano disponibili con le impronte già pubblicate.

Nel collaudo Node la variante ha mantenuto esattamente il risultato originale per i 12 FITS simulati. Ha respinto sei casi, inclusi un log già presente, un log vuoto, una dimensione oltre il limite e un errore di flush. Il nuovo script non fa parte del pacchetto congelato precedente. Occorrono un nuovo manifesto, una directory di esecuzione esclusiva controllata dal processo padre, la verifica dei byte e dei timestamp prodotti dal runtime reale e l'ammissione R4. Nessuna prova PixInsight è stata eseguita.

Riferimento locale verificato nella build 1719: documentazione PJSR Console, File e ByteArray.
