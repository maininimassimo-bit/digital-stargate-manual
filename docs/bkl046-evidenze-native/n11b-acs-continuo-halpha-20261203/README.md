# BKL-046 · Separazione di continuo, Hα e [N II] in due visite ACS di N11B

Le visite 01 e 02 di HST 9419 coprono entrambe le aperture e l’anello in F550M, F658N, F660N e F814W. Ho verificato la corrispondenza esatta dei valori dei ritagli SCI e WHT con le otto immagini complete dell'archivio HLA. Il confronto campiona la griglia congelata di N11B e applica WHT positivo e l’esclusione Gaia. [Catalogo delle esposizioni HST](https://www.stsci.edu/files/live/sites/www/files/home/hst/proposing/approved-programs/_documents/cycle-11-exposure-catalog.pdf#page=21) · [Metodo di separazione con ACS](https://iopscience.iop.org/article/10.1086/423479)

La risposta delle quattro bande permette di stimare, per posizione, un continuo lineare in densità di flusso e due contributi di riga. Il rapporto 6583/6548 di [N II] è fissato a 2,96. A 300 km/s il contrasto Hα, in 10⁻¹⁵ erg cm⁻² s⁻¹ arcsec⁻², è il seguente.

| Apertura | ACS visita 01 | ACS visita 02 | DeMCELS T11, nominale | DeMCELS T12, nominale |
| --- | ---: | ---: | ---: | ---: |
| 3″ | −3,42 | −2,12 | −2,84 | −3,07 |
| 5″ | +1,28 | +1,62 | +1,44 | +1,30 |

Il cambio di segno si ripete in entrambe le visite a 250, 300 e 350 km/s. A 3″ la differenza fra visite ACS è 1,30 × 10⁻¹⁵ erg cm⁻² s⁻¹ arcsec⁻² a 300 km/s, quindi lo scarto fra immagini HST resta importante anche dopo aver separato il continuo. Le ampiezze DeMCELS sono equivalenti nominali ottenuti con la conversione del rilascio. [Calibrazione DeMCELS](https://arxiv.org/html/2409.04846v1#S4)

La stima usa passabande ACS/WFC nominali e assume un continuo lineare nell’intervallo. I residui da allineamento, le PSF e la propagazione delle incertezze fra pixel restano aperti. Il rapporto registra i risultati per visita, senza mediare la differenza. Nessuna prova PixInsight.

I manifest riportano URL e SHA-256 per immagini complete, ritagli e passabande. Le immagini e i ritagli FITS verificati sono su H:. Per riprodurre usare `confronta.py` con cartella dei ritagli e delle passabande, runtime con NumPy e Astropy, cartella SciPy e radice dell’archivio coordinatore. `verifica-ritagli.py` controlla in modo indipendente i ritagli contro le immagini complete.
