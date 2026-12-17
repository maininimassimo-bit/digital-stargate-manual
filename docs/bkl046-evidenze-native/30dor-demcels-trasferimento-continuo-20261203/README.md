# BKL-046 · Trasferimento della scala del continuo DeMCELS

I 176 coefficienti per tessera, già stimati nell'anello di [224,288], sono stati applicati senza aggiustamenti a [160,288]. La seconda apertura usa i punti WFC3 e DeMCELS comuni delle 16 coppie fissate, a 3″ e 5″ e senza sfocatura. Il confronto aggiunge N662 ed r verificati e conserva la soglia del 50%.

| Tessera | Raggio | Segno ricostruito | Errore mediano di contrasto sulle coppie |
| --- | ---: | --- | ---: |
| T09 | 3″ | Positivo in 2816/2816 valutazioni | 36,7 DN |
| T09 | 5″ | Positivo in 2816/2816 valutazioni | 35,2 DN |
| T08 | 3″ | Positivo in 2816/2816 valutazioni | 21,7 DN |
| T08 | 5″ | Positivo in 2816/2816 valutazioni | 25,9 DN |

Il segno coincide con quello pubblicato in tutte le valutazioni, dopo che la zona usata per stimare i coefficienti aveva dato contrasto negativo. Le ricostruzioni sottostimano sistematicamente il contrasto di T09. La prova verifica il trasferimento del segno a una seconda posizione del campo nelle stesse tessere. Le valutazioni riusano coefficienti e immagini e non sono osservazioni indipendenti. La scala assoluta, la PSF, il contributo delle righe nella banda r e la trasferibilità a campi indipendenti restano aperti. Nessuna prova PixInsight.

Per riprodurre usare verifica.py con cartella di uscita, runtime con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
