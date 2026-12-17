# BKL-046 — Varianza di fondo applicata alla fotometria IGAPS

Ho misurato somme 7×7 per stelle Gaia isolate in quattro coppie di pose IGAPS del 2013. La prima posa fornisce la griglia. La seconda è ricampionata sulla prima con il WCS. La misura sottrae il piano di fondo stimato in un anello e confronta la differenza fra le due pose, divisa per radice di due, con la varianza misurata in riquadri di fondo separati. L'incertezza trasferita e quella locale sono entrambe stime del solo fondo.

| Campo | Stelle | Entro due sigma del fondo locale | Entro due sigma del fondo trasferito | Differenza mediana con segno tra le pose |
|---|---:|---:|---:|---:|
| 7299 | 64 | 1 | 1 | −9,26% |
| 7585 | 147 | 0 | 0 | +5,14% |
| 2127 | 326 | 7 | 3 | +2,19% |
| 3079 | 155 | 0 | 0 | −18,50% |

Il conteggio aggregato è 8 su 692 per il fondo locale e 4 su 692 per il fondo trasferito. La mediana con segno è un riscontro esplorativo, coerente con differenze sistematiche fra le pose. La prova non attribuisce queste differenze a una causa. La varianza di fondo da sola non descrive la ripetibilità fotometrica nelle aperture osservate. Restano da misurare il rumore della sorgente, gli effetti della PSF, il centraggio e le differenze di scala fotometrica. Le somme riguardano un'apertura fissa su due pose, senza riferimento assoluto di flusso.

Il piano rimane limitato ai quattro campi del 2013 già caratterizzati e alle sorgenti ammesse dai criteri del protocollo. I conteggi aggregati sono descrittivi. Il rendiconto v107 collega questa misura anche al confronto fra 2003 e 2013. NOISE_FLUX/3 resta aperto. Nessun avvio PixInsight, nessuna chiusura scientifica.

Dati della missione ESA Gaia elaborati da Gaia DPAC e distribuiti tramite Gaia@AIP. [Catalogo Gaia DR3](https://gaia.aip.de/metadata/gaiadr3/gaia_source/) · [Indice IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/)