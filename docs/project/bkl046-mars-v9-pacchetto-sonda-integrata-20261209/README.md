# BKL-046 MARS v9 con impronta della sonda assemblata

La candidata integra le quattro correzioni dell'assemblatore e dei moduli di hashing nel pacchetto da 59 file. Il manifesto candidato ha SHA-256 `957321e33ae305c7445c3707fa9ccf5348ec10eb6019c8a81d2d366756a43cb1`.

`prepara.py` ricostruisce la base con le dipendenze vincolate per impronta e aggiorna le quattro voci interessate. `collaudo.py` verifica il manifesto e tutti i file con il loader della candidata. Il testimone usa i byte effettivamente prodotti dall'assemblatore per chiedere il permesso di avvio in replica. Il riscontro di osservazione, il permesso di chiusura e la prova finale di rilascio usano la stessa impronta. Il collaudo verifica anche che la sostituzione di questa impronta nella ricevuta trattenga la prenotazione, così come una firma di rilascio corrotta.

Sono stati esercitati un testimone grafico Windows, PrintWindow, WM_CLOSE, una prova di uscita, firme Ed25519 effimere e un registro R4 isolato. Le osservazioni astronomiche sono simulate. Il testimone non esegue il codice PJSR. Per una prova nativa servono le revisioni della candidata esatta e l'ammissione del coordinatore di produzione.
