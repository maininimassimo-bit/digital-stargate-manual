# BKL-046 · Orion, replica Pan-STARRS1 su notti distinte

Verifica di tutte le 15 acquisizioni r con prodotti completi in entrambe le posizioni nel catalogo MAST consultato. Le due già studiate restano nel fascicolo precedente. Tre notti ulteriori sono state sottoposte ai controlli completi e in periferia hanno restituito ritagli scientifici vuoti. Per le altre dieci acquisizioni, i pixel finiti prima delle maschere hanno individuato quattro candidati. Su questi sono stati verificati WCS, maschere intere, peso, Gaia e supporto identico nei tre strumenti.

| MJD Pan-STARRS1 di catalogo | Sottotessere appaiate | Centro con SkyMapper, grezzo | Centro con DECam, grezzo |
| --- | ---: | ---: | ---: |
| 55573.29852 | 2 | — | — |
| 55910.42223 | 8 | +0,893 | −0,810 |
| 56331.30044 | 8 | +0,893 | −0,774 |
| 56636.38997 | 8 | +0,512 | −0,286 |

Tutte e tre le esposizioni con supporto sufficiente replicano il segno delle correlazioni centrali già osservate. La prima è della stessa notte dell'esposizione già analizzata 55910.41125. Le ultime due appartengono a notti distinte. Dopo il controllo del fondo per colonne, le due correlazioni centrali Pan-STARRS1 diventano o rimangono positive in tutti e tre i casi.

Su otto sottotessere comuni alle notti 55910.41125 e 56636.38997, la ripetibilità Pan-STARRS1 è +0,929 al centro e +0,333 in periferia nei valori grezzi. Nei residui vale +0,833 al centro e −0,548 in periferia. L'unione con la notte 56331.30044 lascia cinque sottotessere comuni e non supera la soglia già fissata. La replica rafforza l'accordo centrale fra SkyMapper e Pan-STARRS1. La periferia resta sensibile alla notte e al fondo. Nessuna prova nativa o chiusura scientifica.

I FITS e i CSV sono archiviati su H: e O:. Le analisi e le impronte sono in questo fascicolo. [Dati e maschere Pan-STARRS1](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812349/PS1%2BMask%2BImage)

## Riproduzione

`acquisisci.py` scarica tre notti ulteriori. `copertura.py` controlla i ritagli scientifici rimanenti e `candidati.py` aggiunge maschere e pesi ai casi con copertura geometrica utile. I due gruppi conservano i manifest e gli script per rileggere le maschere originali. `confronta.py` usa il confronto WCS già archiviato, gli stessi criteri e i campioni Pan-STARRS1 di entrambi i fascicoli.

