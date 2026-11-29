# BKL-046 — Ricostruzione remota delle maschere sperimentali

Questa consegna contiene le otto maschere DQ256 ricalcolate che servono per applicare le differenze binarie già pubblicate. Il manifest associa ogni maschera FITS all'impronta del replay originale e fissa le impronte delle sedici maschere attese.

Per ogni detector, il bit a uno nella differenza indica un pixel da accettare. Il programma verifica le dimensioni, l'assenza di sovrapposizioni con pixel già accettati e il numero di pixel riammessi. Ricostruisce un FITS a 8 bit con i valori 0 o 1, conservando l'intestazione semplice dell'originale. Il percorso di ripristino scarica le fonti da GitHub e lavora nella cartella di destinazione senza leggere H: o il precedente archivio di lavoro.

Il perimetro documenta la recuperabilità delle maschere. Le immagini SCI e gli altri componenti del corpus storico sono richiesti per ripetere gli esperimenti scientifici e la consegna integrale.
