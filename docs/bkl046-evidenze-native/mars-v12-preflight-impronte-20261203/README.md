# BKL-046 · Verifica in sola lettura prima dell’installazione MARS v12

Su DSG-Shared, il verificatore ha ricalcolato le impronte di tutti i 2.500 file di staging, collegato le 82 sorgenti del launcher al loro inventario e riletto gli otto file già installati. La funzione di controllo del launcher ha verificato anche 9.450 file Python, 3.824 dipendenze FITS e 119 strumenti del custode. Per i soli strumenti del custode il percorso viene tradotto nella cartella di staging e gli hash sono quelli del manifest di produzione.

I verbali Ed25519 ARB e RQ della sequenza 1 sono validi sul soggetto congelato. RQ lega l’impronta di ARB e le due firme respingono un corpo alterato. I tre script sono stati analizzati da Windows PowerShell 5.1. Le identità delle directory di custodia e di lavoro coincidono con i riferimenti approvati.

Il controllo è stato eseguito con il token ordinario. La verifica della sintassi precede il collaudo dell’installazione elevata. Al momento del controllo il registro R4 era libero, programma e controllo v12 erano assenti e PixInsight era chiuso. L’iscrizione e l’ammissione restano da richiedere.

Per riprodurre usare il Node del piano con `verifica.cjs` e passare il percorso della cartella contenente l’attivatore verificato. Il comando produce il riscontro su standard output.
