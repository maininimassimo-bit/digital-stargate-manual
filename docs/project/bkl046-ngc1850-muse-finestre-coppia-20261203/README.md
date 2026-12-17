# BKL-046 · NGC 1850, contributo delle finestre spettrali al colore della coppia

Il confronto rielabora gli otto ritagli delle stelle 617 e 61. Per ciascuna visita e per ciascuno dei cinque modelli, il colore è il doppio rapporto F673N/F502N della 617 rispetto alla 61. Il rapporto è poi diviso per quello del 6 febbraio 2021 usando lo stesso modello. Si sostituiscono le finestre indicate nel protocollo con un continuo lineare stimato sulle bande laterali. Per F673N si mantengono le finestre v689. Per F502N si includono i dintorni di [O III] 5006,843 Å in aria, considerando la velocità sistemica di circa 251 km/s. La sostituzione è una prova di sensibilità a intervalli di lunghezza d’onda. [Lunghezze d’onda SDSS](https://classic.sdss.org/dr5/products/spectra/vacwavelength.php) · [Velocità sistemica di NGC 1850](https://doi.org/10.1051/0004-6361/202142928)

| Visita UTC | Spettro intero | Dopo sostituzione, finestre strette | Dopo sostituzione, finestre larghe |
| --- | ---: | ---: | ---: |
| 7 dicembre 2020 | −7,07% … −2,26% | −7,14% … −2,69% | −7,30% … −3,28% |
| 18 dicembre 2020 | −4,52% … +12,46% | −4,58% … +12,29% | −4,87% … +11,66% |
| 20 dicembre 2020 | +0,93% … +16,74% | +0,74% … +16,68% | +0,60% … +15,96% |

Il segno resta uguale in tutti i 30 confronti appaiati per visita, modello e ampiezza della finestra. I contributi individuali più grandi in valore assoluto nelle finestre larghe sono 1,36% per F502N e 0,40% per F673N. I contributi si sommano in logaritmo e si compongono in modo moltiplicativo nelle percentuali. Le finestre testate, da sole, non spiegano la direzione dello scarto osservato.

I conteggi delle tre visite nuove coincidono con l’analisi archiviata. Per il riferimento storico lo scarto relativo massimo è 3,04 × 10⁻⁹. Il controllo numerico sul riferimento usa una tolleranza relativa di 10⁻⁶ dopo il confronto con l’archivio. Le finestre e i criteri di eleggibilità restano quelli fissati. Due esecuzioni del nuovo script hanno prodotto lo stesso JSON. Passare a verifica.py la radice dell’archivio, questa directory e i percorsi dei pacchetti Astropy e SciPy.

Gli intervalli riassumono configurazioni che riusano le stesse osservazioni. Restano aperti gli effetti del continuo, delle regioni esterne alle finestre, della PSF, della contaminazione e della calibrazione relativa delle visite. Nessuna prova PixInsight e nessuna chiusura scientifica. [Confronto sulle quattro visite](../bkl046-ngc1850-muse-visite-estese-20261203/README.md)