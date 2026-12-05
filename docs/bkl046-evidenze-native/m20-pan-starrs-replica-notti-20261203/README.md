# BKL-046 · M20, copertura delle esposizioni singole Pan-STARRS1

Verifica delle 14 acquisizioni r Pan-STARRS1 con prodotti completi in comune fra il centro e le zone [0,1] e [1,1] nel catalogo MAST consultato. Le tre già misurate sono nel fascicolo precedente. Le altre undici sono state controllate prima con i FITS scientifici e il supporto DECam già verificato, senza pesi, maschere Pan-STARRS1 o taglio Gaia aggiuntivo. Il criterio richiede almeno otto sottotessere in almeno una delle due coppie, usando gli stessi indici al centro e in periferia. Sei acquisizioni hanno superato questo controllo preliminare.

| MJD Pan-STARRS1 | Sottotessere appaiate [0,1] | Sottotessere appaiate [1,1] |
| --- | ---: | ---: |
| 55355.46498 | 4 | 5 |
| 55823.24981 | 5 | 6 |
| 56486.41469 | 6 | 7 |
| 56486.42458 | 7 | 6 |
| 56488.39002 | 6 | 6 |
| 56488.39910 | 6 | 6 |

La tabella include la verifica finale di WCS, maschere intere, peso, taglio Gaia e supporto comune con le quattro esposizioni DECam e le due epoche SkyMapper. Nessuna singola acquisizione raggiunge la soglia già stabilita. Gli stack precedenti conservano rispettivamente dieci e undici sottotessere. Il risultato limita la replica con esposizioni singole in queste due zone e sul reticolo fissato. I risultati restano descrittivi e la causa del disaccordo periferico resta aperta. Nessuna prova nativa o chiusura scientifica.

I FITS sono conservati su H:. Su O: sono disponibili codice, manifest e riscontri. Il controllo preliminare è stato riprodotto byte per byte dai FITS già acquisiti con `copertura.py --replay`. [Servizio ritagli FITS Pan-STARRS1](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService)

## Riproduzione

`copertura.py` controlla il supporto preliminare con i FITS scientifici e la maschera DECam. `candidati.py` acquisisce i prodotti accessori per le sei esposizioni ammissibili. Gli script nella sottocartella `candidati` verificano le maschere originali e i valori sui punti. `confronta.py` associa i campioni ai fascicoli DECam e SkyMapper già archiviati, usando Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5.

