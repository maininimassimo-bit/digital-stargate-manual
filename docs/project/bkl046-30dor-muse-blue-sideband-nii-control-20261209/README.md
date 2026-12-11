# BKL-046 | Sensibilità del continuo MUSE alla banda blu in 30 Doradus

Per 30 Doradus, una velocità sistemica di 267 km/s sposta la riga [N II] da 6548,05 Å a circa 6553,9 Å in aria. Due canali della banda blu precedente cadono nella finestra di controllo 6552,25–6556,95 Å. Abbiamo quindi ricalcolato il continuo affine mantenendo la banda rossa e la stessa integrazione Hα, prima con i tre canali superiori della banda blu e poi con due canali a lunghezza d'onda inferiore alla finestra di controllo. [Lunghezze d'onda SDSS](https://sdss.org/dr18/tutorials/conversions/) · [Velocità sistemica di 30 Doradus](https://doi.org/10.1093/mnras/stx976)

| Banda blu | Canali | Massima variazione assoluta del contrasto Hα | Contrasti Hα positivi |
| --- | ---: | ---: | ---: |
| 6554–6560 Å, originale | 5 | – | 16/16 |
| 6557–6560 Å, ristretta | 3 | 0,0492% | 16/16 |
| 6549–6552 Å, inferiore | 2 | 0,4169% | 16/16 |

Il confronto riusa le aperture da 3″ e 5″, le due pose MUSE, le due selezioni spaziali e gli stimatori dell'anello già congelati. I campioni restano gli stessi e tutti gli esiti sono misurabili. Con le bande alternative il contrasto residuo nella finestra di controllo, integrato su quattro canali, resta entro lo 0,483% del contrasto Hα in valore assoluto. Questo è un controllo sulla sensibilità delle finestre. L'identificazione della riga, la calibrazione fra strumenti, la PSF comune e la verifica nativa restano aperte.

Due esecuzioni hanno prodotto lo stesso JSON. Riprodurre con Python `-I -S -B misura.py`, passando in ordine le cartelle NumPy/Astropy e SciPy, la radice dell'archivio coordinatore, le cartelle Nuove-Aperture-MUSE e MUSE-Controllo-Continuo e un nuovo output.
