# BKL-046 · MARS · PSF stellare locale delle pose DECam

Il controllo usa stelle Gaia DR3 con G tra 12,5 e 17 e nessun vicino catalogato entro 18 arcsec. Per ciascuna posa verifica DQ, fondo locale, segnale e saturazione, poi adatta un nucleo gaussiano ellittico. Converte le larghezze in arcsec con la derivata locale del WCS. Accoppia i risultati per identificativo Gaia e conserva i motivi di esclusione. Una gaussiana sintetica con assi non allineati riproduce la larghezza circolarizzata attesa.

| Campo | Stelle abbinate | FWHM mediana prima / seconda | Differenza appaiata P05 / mediana / P95 |
| --- | ---: | ---: | ---: |
| Orion | 235 | 2,049″ / 1,916″ | −0,157″ / −0,132″ / −0,103″ |
| M20 | 16 | 0,994″ / 0,993″ | −0,006″ / +0,002″ / +0,014″ |

Tutti gli abbinamenti restano sullo stesso CCD. In Orion la seconda posa ha un nucleo più stretto per tutte le 235 stelle. Nel campione molto più piccolo di M20, le differenze delle larghezze sono vicine a zero. Questa misura definisce un controllo quantitativo per provare l'omogeneizzazione della coppia Orion senza ricavare il filtro dal residuo del fondo. La misura riguarda il nucleo stellare. Ali della PSF, copertura spaziale e trasferimento assoluto restano da verificare. Nessuna correzione PSF applicata, nessun avvio PixInsight e nessuna chiusura scientifica.

Dati Gaia DR3, ESA/Gaia/DPAC, via Gaia@AIP e ARI. Immagini NSF NOIRLab Astro Data Archive.

Il ricalcolo ha riprodotto il rapporto byte per byte.

SHA-256 archivio H a07040fa212e32f11a967f527458294d9c240e3c6b4ada1c52a0940ed18b1d76.
SHA-256 riscontro c679b8712d13cd8b1dcc81b5daf0536cc15713e0b619c1eb7bea2fb4a9287012.
