# BKL‑046 · Ellitticità e orientamento della PSF su immagini DECam

Il controllo estende la diagnostica `PSF_PIXEL` con iniezioni gaussiane e Moffat sui fondi archiviati del sensore S12 nei campi M83 e NGC 1365. Il disegno usa due larghezze maggiori, due rapporti assiali e tre posizioni subpixel. Per il rapporto assiale 0,6 confronta orientamenti di 0°, 45° e 90° sulla stessa porzione di esposizione, con sottrazione della misura del fondo senza iniezione.

| Campo | Misure valide / tentate | Massimo P90 dell’escursione tra angoli |
| --- | ---: | ---: |
| M83 | 2.304 / 2.304 | 1,025 punti percentuali |
| NGC 1365 | 2.256 / 2.304 | 0,991 punti percentuali |

I massimi si osservano con un profilo Moffat di FWHM maggiore 3 pixel, rapporto assiale 0,6 e centro al pixel. Il confronto include 48 terne in M83 e 47 in NGC 1365. Gli scarti ricadono nel filtro per qualità del dato o valori non finiti. La replica ha riprodotto il riscontro numerico integrale.

Le iniezioni hanno flusso fissato e non aggiungono rumore di conteggio. Il criterio scientifico resta aperto in attesa di misure della PSF strumentale, valutazione delle incertezze e riscontri nativi riproducibili. Le impronte del riscontro dettagliato e dell’archivio sono nel [riscontro aggregato](DECam-PSF-Orientamento-riscontro.json).
