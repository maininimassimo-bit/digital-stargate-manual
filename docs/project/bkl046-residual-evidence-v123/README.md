# BKL-046 · Replica delle ali della PSF su GRW+70°5824

Il confronto usa tutte le 24 esposizioni HST WFC3/UVIS di otto visite già qualificate del programma 11907. I dati delle ali restano fuori dal fit. L'ampiezza e la posizione sono stimate entro 4 pixel con pesi ERR e correzione PAM. Tra 4 e 10 pixel si confrontano 6.332 misure. La replica ricalcola le aperture archiviate a 5 e 10 pixel con lo stesso fondo e gli stessi criteri DQ.

| Chip | Banda | Visite | Circolare | Ellittica | ePSF standard | ePSF a fuoco variabile |
|---|---|---:|---:|---:|---:|---:|
| 1 | F438W | 2 | 78,14% | 78,14% | 14,60% | 17,25% |
| 2 | F438W | 6 | 41,32% | 37,03% | 4,68% | 20,85% |
| 1 | F606W | 2 | 3,66% | 3,66% | 18,00% | 28,17% |
| 2 | F606W | 6 | 7,53% | 7,53% | 17,99% | 16,31% |
| 1 | F814W | 2 | 21,41% | 13,27% | 7,12% | 15,10% |
| 2 | F814W | 6 | 16,87% | 14,61% | 16,48% | 15,80% |

La tabella riporta l'errore assoluto mediano sulla somma delle ali. Il vantaggio empirico in F438W osservato su GD153 si ripete su entrambi i chip. F606W favorisce i modelli analitici. In F814W la graduatoria cambia tra chip. Target, visite, epoca e posizione sul sensore limitano l'attribuzione di queste differenze.

Il riferimento CALSPEC usa la risposta nominale dell'epoca MJD 55008. La stessa apertura da 10 pixel, energia racchiusa specifica del chip e conversione FLUXCORR si applicano a tutti i modelli e alla misura diretta. In tutte le sei celle la misura diretta ha lo scarto mediano minore (0,43–1,26%). In F438W UVIS2 la migliore predizione da modello è 3,61%, contro 0,74% per l'apertura misurata. La ripetizione produce gli stessi byte e il verificatore ricalcola gli errori dai valori archiviati. Rimangono aperte la validazione astrometrica subpixel e la separazione degli effetti di chip, fuoco ed epoca. Zero nuove esecuzioni native e zero chiusure scientifiche.
