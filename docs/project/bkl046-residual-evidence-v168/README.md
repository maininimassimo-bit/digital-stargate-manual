# BKL-046 · Verifica delle uscite per il controllo di precisione Drizzle

Il verificatore legge record normalizzati e piani Float32 little-endian. Prima di confrontare i pixel, lega ogni braccio ai digest dell'ingresso, del descrittore XDRZ e del pacchetto richiesto. Controlla dimensioni, percorso, hash, finitezza e intervalli. Nelle 3.600 posizioni interne di ogni braccio controlla il supporto e, al di fuori dei sei punti testimoni, il valore di fondo atteso. Le sei posizioni vengono poi confrontate esattamente con le predizioni.

Il collaudo statico ha distinto i due esiti attesi su file sintetici. Offset mancante, campione spostato, supporto mancante e controllo positivo alterato producono esito indeterminato. Sono rifiutati valore non finito, hash alterato, braccio mancante, formato errato, sorgente sostituita e percorso fuori dal nome atteso.

Il programma accetta soltanto l'origine simulata prevista dal collaudo. Le predizioni restano condizionate alla geometria e alla trasformazione centrata fissate in v167. Per un uso nativo serve qualificare l'adattatore dei piani e legarlo al processo originale e alla prenotazione. Il collaudo non ha chiesto l'ammissione e non ha avviato PixInsight.
