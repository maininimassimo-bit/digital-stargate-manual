# BKL-046 · Formula del continuo DeMCELS verificata su N11

Si aggiungono 12 ritagli N673 ai prodotti N662 e r di N11. Tutti i 12 casi mantengono lo stesso supporto validato con Gaia. Il confronto usa la formula 6 del rilascio, con bande nominali da 1480, 160 e 100 Å per r, N662 e N673. Si confrontano il N662 pubblicato, la semplice sottrazione di r, il modello trasferito da 30 Doradus e la formula con le due esposizioni N673. [Metodo DeMCELS](https://arxiv.org/html/2409.04846v1#S4.SS3)

| Metodo | Errore mediano con r da 8 s | Errore mediano con r da 60 s |
| --- | ---: | ---: |
| N662 senza sottrazione | 13,02 DN | 13,02 DN |
| N662 meno r | 3,72 DN | 1,00 DN |
| Coefficiente trasferito | 3,41 DN | 0,70 DN |
| Formula 6 con N673 da 60 s | 1,70 DN | 0,67 DN |
| Formula 6 con N673 da 800 s | 1,58 DN | 0,66 DN |

Il N662 riproduce 10 segni su 12. Tutte le sottrazioni riproducono il segno in 12 casi su 12. La formula pubblicata con N673 riduce l'errore mediano rispetto al coefficiente trasferito. Il risultato riguarda i prodotti pubblicati e non qualifica una calibrazione assoluta. Restano aperti la PSF, l'incertezza e l'esatta combinazione delle esposizioni usata per ciascun prodotto del rilascio. Nessuna prova PixInsight.

I 12 FITS N673 sono verificati su H:. Per riprodurre usare verifica.py con cartella dei ritagli, runtime Python con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
