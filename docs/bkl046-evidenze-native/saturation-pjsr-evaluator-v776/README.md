# BKL-046 — Valutatore PJSR CAL-9560

Il valutatore usa l’adattatore Image/File riutilizzato dal fascicolo IGAPS. Legge il manifest con impronta fissata, apre i piani da 64 × 64 verificati e misura la regione utile da 45 × 45. Verifica 32 scenari e 160 esiti, inclusi due rifiuti DQ. I risultati numerici sono sigillati dal chiamante soltanto dopo tutte le verifiche.

Il collaudo emula le API PJSR e verifica anche letture corte, impronte difformi, mancata apertura dello storage, rilascio incerto e ricevuta di sigillo difforme. Un’immagine con rilascio incerto rimane in custodia. La replica usa lo ZIP di fixture pubblicato. Il ramo nativo richiede il collegamento al supervisore, revisione dell’ingresso e ammissione R4. Nessuna esecuzione PixInsight è attestata.
