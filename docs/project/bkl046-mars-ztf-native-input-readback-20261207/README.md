# BKL-046 — Rilettura degli input per la prova MARS Orione–M20

Il verificatore legge per intero i file dichiarati nel soggetto scientifico congelato, i due FITS codificati per l'ingresso SPFC e il componente PJSR v3. Controlla lunghezza, SHA-256 e stabilità del file durante la lettura. Rifiuta file ripetuti sotto ruoli distinti, percorsi esterni alla radice dichiarata e file con attributo reparse. Il collaudo di unità verifica separatamente il rifiuto di digest, lunghezza e percorso alterati.

Il riscontro documenta i byte a riposo sulla VM. Nella prova ammessa restano da osservare i cataloghi caricati da Gaia, la risposta ZTF r e la QE effettive, il salvataggio XISF e la custodia del processo. Il riscontro SCM separato documenta un tentativo di qualifica annullato durante l'elevazione di Windows. Nessun servizio temporaneo risulta installato e PixInsight è rimasto chiuso.
