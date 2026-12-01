# BKL-046 · DECam g/r sullo stesso CCD (v324)

Su DSG-Shared sono stati acquisiti otto estratti FITS InstCal da NOIRLab, SCI e DQ per ciascuna delle quattro pose g individuate in v323. Ogni posa è stata abbinata alla corrispondente posa r sullo stesso CCD, verificando identità di esposizione e geometria SCI/DQ. Le coordinate del campione Gaia v292 sono state proiettate via WCS in entrambe le bande.

| Campo | CCD | Intervallo g–r (s) | Controlli validi |
|---|---|---:|---:|
| NGC 1291 | N27 | 119,765 | 18/18 |
| NGC 1291 | N18 | 453,410 | 18/18 |
| NGC 1291 | N31 | 118,002 | 18/18 |
| NGC 253 | N25 | 119,216 | 12/13 |

Complessivamente passano 66 controlli stella-coppia su 67. Le tre coppie NGC 1291 riusano le stesse 18 stelle. L'esclusione è dovuta alla maschera DQ in g per la sorgente Gaia 2343879067789159680. Sono stati controllati bordo, valori finiti, DQ e soglia di saturazione nelle regioni previste dal protocollo. Le intestazioni storiche hanno prodotto avvisi Astropy. Gli otto HDU degli estratti dotati di CHECKSUM e DATASUM li hanno superati. Negli altri otto HDU entrambi i campi erano assenti. Ogni file acquisito ha un SHA-256 nel registro di acquisizione. La replica offline ha restituito un riscontro identico.

L'esito qualifica la copertura e la validità locale dei pixel per il successivo confronto cromatico. Restano da misurare PSF e fotometria con controlli per seeing, massa d'aria e fondo. Nessuna chiusura scientifica. Sette famiglie restano aperte.
