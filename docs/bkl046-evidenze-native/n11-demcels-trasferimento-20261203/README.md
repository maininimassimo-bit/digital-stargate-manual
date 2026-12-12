# BKL-046 · Trasferimento del continuo DeMCELS al complesso N11

I 352 coefficienti ricavati a 30 Doradus sono stati applicati senza ricalibrazione ai quattro centri N11F, N11B, N11C e N11E definiti in letteratura. Sono state misurate le aperture da 3″ e 5″ e l'anello 6–8″, con esclusione entro 0,8″ dalle sorgenti Gaia. I 12 casi coprono sei combinazioni centro/tessera. [Centri delle regioni N11](https://doi.org/10.1093/mnras/stv2773) · [Rilascio DeMCELS](https://datalab.noirlab.edu/data/demcels)

Applicati direttamente ai valori dei prodotti pubblicati, i coefficienti riproducono il segno in tutte le 4224 valutazioni per ciascuna variante r. La mediana dei 12 errori per caso vale 3,41 DN con r da 8 s e 0,70 DN con r da 60 s. In N11B, entrambe le tessere restano negative a 3″ e positive a 5″. Le valutazioni condividono le stesse immagini e la stessa famiglia di coefficienti.

Il test verifica il trasferimento del segno a un complesso diverso della Grande Nube di Magellano. Le esposizioni N662 e r sono diverse da quelle di addestramento. L'uso diretto delle unità pubblicate è una verifica di sensibilità e lascia aperte la scala fotometrica fisica, la PSF, le incertezze e la replica nativa. Nessuna prova PixInsight.

I 24 FITS verificati sono su H:. Per riprodurre usare verifica.py con cartella dei ritagli, runtime Python con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
