# BKL-046 · SMP31 · Recupero delle due pose escluse dalla ricerca per HDU

Una seconda interrogazione dell'archivio NOIRLab a livello di
file trova le immagini InstCal e le maschere DQ delle due pose
che la ricerca SIA per HDU aveva restituito senza maschera.
Per ciascuna posa sono state verificate le coppie della stessa
versione, req e vx. Le maschere complete coincidono con gli
MD5 dell'archivio. Le immagini del CCD sono identificate da
SHA-256 e associate per numero di esposizione, CCD e WCS.

| Posa | Durata | HDU effettivo | DQ del pixel centrale | DQ entro 1,5″ |
| --- | ---: | ---: | ---: | ---: |
| c4d_190109_045932 (810107) | 30 s | 37 / N6 | 0 | 102 pixel DQ0 |
| c4d_190109_050549 (810113) | 800 s | 37 / N6 | 3 | 2 pixel DQ0, 37 DQ3, 63 DQ4 |

I conteggi DQ coincidono nelle due versioni. Il picco
calibrato della posa breve differisce tra req e vx, per cui
le due versioni non sono repliche indipendenti né ingressi
intercambiabili. A queste condizioni l'archivio verificato
contiene una settima posa breve con DQ0 entro 3,5″ e una
nona posa da 800 s con nucleo saturo. Non emerge una seconda
posa lunga con nucleo integralmente misurato.

Le nuove pose non sono incluse nei confronti precedenti con
sei pose brevi e otto pose lunghe. L'appartenenza al mosaico
pubblicato non è stata verificata. FITS, risposte e replica
sono conservati su H:. Il replay produce lo stesso SHA-256:
8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21.

- [NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/)
- [Descrizione dei flag DQ DECam](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=97)
