# BKL-046 · SMP31 · Confronto PSF sulle ricostruzioni di pose sature

Si ricalcolano le 17 coppie ammesse delle otto pose da 800 s.
La maschera DQ3/4, il modello gaussiano usato per il riempimento
nativo, la scala fotometrica e gli spostamenti stellari restano
fissi. Si riproducono le 51 misure integrate archiviate entro
1e-12. Successivamente, sulla griglia tangente comune di 0,26 arcsec,
ogni ricostruzione e la posa di riferimento da 590,7106 s vengono
convolute ciascuna con la PSF dell'altra. Entrambe le famiglie
di kernel sono stimate da stelle non sature. Le stelle di
verifica restano escluse dalla stima e dal modello del kernel.

| Confronto a raggio 2,5″ | RMS mediano gaussiano | RMS mediano empirico | Casi migliorati |
| --- | ---: | ---: | ---: |
| Forma della nebulosa con flusso rinormalizzato | 4,42% | 1,27% | 16/17 |
| Nebulosa a scala fotometrica fissa | 5,36% | 2,36% | 14/17 |
| Forma nelle stelle di verifica | 4,98% | 1,42% | 85/86 |
| Stelle di verifica a scala fissa | 5,53% | 2,80% | 86/86 |

Il valore assoluto della differenza di flusso integrato della
nebulosa diminuisce in 8/17 casi. La sua mediana passa da 1,37%
a 1,77%. La misura di forma usa un flusso unitario separato per
ciascun ritaglio. Gli RMS a scala fissa conservano la calibrazione
stellare della procedura originaria.

La prova cambia solo il confronto finale delle ricostruzioni,
verificando che gli scarti misurati dipendono dalla rappresentazione
della PSF anche per pose realmente sature. Il riferimento lungo è
unico e le 17 coppie riusano alcune pose. Non viene verificata una
PSF empirica nella sostituzione del nucleo né la fedeltà spaziale
alla posa da 800 s prima della saturazione.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
5f4fdc21d104d3fef463d38d0ac99aed1477b8c5ec62ca6f8954fec6ad8ee86d.
