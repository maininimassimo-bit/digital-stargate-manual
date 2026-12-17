# BKL-046 MARS · Lettura diretta dei FITS Orion dal K: fisico

Nella sessione Windows interattiva di DSG-Shared, gli stessi lock di sola lettura usati dal launcher candidato hanno trattenuto i tre FITS sullo storage K: esposto via SMB. Un secondo processo nella stessa sessione ha riletto e verificato tutti i 100.552.320 byte. L'apertura in sola lettura esclusiva è stata respinta con Win32 32 mentre i lock erano aperti ed è riuscita dopo il rilascio. Le identità dei file sono rimaste identiche.

Il risultato evita una copia di circa 100,6 MB su O: per il contesto Windows collaudato. Lo spazio osservato va confrontato con i 506.757.120 byte previsti per prodotti e risposte. Temporanei e log richiedono un margine ulteriore da verificare prima del lancio. La prova ha usato il lettore Python di Windows. L'apertura degli stessi percorsi dal processo PixInsight ammesso resta da qualificare.

Per riprodurre, passare a `verifica.py` un nuovo percorso di rapporto, la radice dei moduli di custodia Windows e la cartella dei FITS sul K: fisico. [Fascicolo del piano](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4a7c884831c58faabd66e3856f38fb4c45c5c576)
