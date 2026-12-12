# BKL-046 · Formula del continuo DeMCELS nella zona appaiata di 30 Doradus

Si aggiungono quattro ritagli N673 ai prodotti N662 e r delle due tessere. Tutti i 44 casi conservano esattamente il supporto comune già verificato per WFPC2, WFC3, DeMCELS e le pose MUSE più brevi. Il calcolo usa la formula 6 del rilascio, con le larghezze nominali da 1480, 160 e 100 Å per r, N662 e N673. [Metodo DeMCELS](https://arxiv.org/html/2409.04846v1#S4.SS3)

| Metodo | Errore mediano T09 | Errore mediano T08 |
| --- | ---: | ---: |
| N662 prima della sottrazione | 177,73 DN | 662,40 DN |
| N662 meno r | 9,11 DN | 67,87 DN |
| Formula 6 con N673 da 60 s | 3,57 DN | 16,04 DN |
| Formula 6 con N673 da 400 s | 3,69 DN | 16,22 DN |

In entrambe le tessere il N662 ha segno opposto al prodotto con continuo sottratto in tutti i casi. La sottrazione semplice e le due ricostruzioni con N673 riproducono il segno pubblicato nei 44 casi. La formula pubblicata riduce anche l'errore di ampiezza rispetto alla semplice sottrazione di r. I casi riusano immagini e una sola posizione. Il confronto isola il ruolo della trasformazione fra prodotti e lascia aperti la PSF, la calibrazione del flusso e l'esatta combinazione delle esposizioni. Nessuna prova PixInsight.

I quattro FITS N673 sono verificati su H:. Per riprodurre usare verifica.py con cartella dei ritagli, runtime Python con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
