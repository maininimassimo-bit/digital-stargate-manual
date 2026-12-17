# BKL-051 — scansione H: completata dal checkpoint

La scansione con il percorso UNC esteso ha esaminato 2.283.384 file ordinari senza errori di lettura. Dopo la scadenza, sono state riprese le 37 directory in coda e la directory parzialmente letta. La ripresa ha esaminato 20.145 file, con possibili riletture nella directory parziale, e si è conclusa a coda vuota e senza errori. Un elemento collegato oppure offline risulta escluso. I membri degli archivi e gli oggetti Git non fanno parte di questa scansione.

Il solo oggetto recuperato è la specifica XISF già verificata. Il totale BLU06 rimane 2.725 su 2.749, con 24 oggetti mancanti e 26 associazioni storiche residue. Ventiquattro associazioni puntano alle radici DSG051-CAL-R5 e DSG051-CAL-R6. Il replay nativo resta aperto. [Riconciliazione H: e J: precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/37860315b4034c8f7e11643e639dbb022a99bce0)

I dettagli di checkpoint e l'oggetto recuperato rimangono su K:. Due esecuzioni del verificatore hanno prodotto lo stesso rapporto con SHA-256 5ec1fcf2ed82f1d73e2cc0041319dbe624693b4a476f18dc45748079658834a9.
