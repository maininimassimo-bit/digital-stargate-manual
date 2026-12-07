# BKL-046 · Compatibilità del Python del firmatario con il bootstrap API probe

Il collaudo usa gli esatti byte del bootstrap, del caricatore e del comando iniziale vincolati nel descrittore storico verificato. Il manifesto di prova sostituisce il percorso, la versione esatta e l'impronta di Python e seleziona un modulo testimone in una directory temporanea. Nessun codice scientifico viene eseguito.

Per due volte, due avvii positivi raggiungono il testimone. I sette casi negativi verificano percorso storico, impronta storica, versione alterata, impronta del manifesto alterata, opzione di isolamento assente, modifica del modulo e hard link. Tutti sono respinti prima del testimone. I due rapporti hanno SHA-256 637cea21377c9278be6bb2212671ae2ece7d9a1ac28483548b9b4d7f3fcab7ff.

Riproduzione su DSG-Shared con il Python installato con il firmatario e `-I -S -B collauda.py`. I descrittori congelati servono da sorgente verificata. La prova non cambia pin installati e non accede al gate. La candidata completa richiede ancora l'allineamento delle impronte, il collaudo della catena padre-custode e le revisioni applicabili.