# BKL-046 · NGC 1850, controllo SOAR a larghezza PSF uniforme

La verifica riparte dai bias, dai flat e dai sette FITS Goodman di cui sono state già verificate le impronte. La larghezza della PSF è stimata con profili gaussiani ellittici e fondo locale affine. L'insieme comune comprende 144 stelle di campo. Si usano 95 stelle per scegliere la convoluzione e 49 stelle disgiunte per controllarne il risultato. Sono state congelate due larghezze nominali, 1,15″ e 1,40″. Le mediane sulle stelle trattenute dopo la convoluzione sono rispettivamente 1,160–1,184″ e 1,430–1,445″.

| Larghezza nominale | Doppio rapporto H-alfa / [S II] | Doppio rapporto H-alfa / continuo rosso |
| --- | ---: | ---: |
| 1,15″ | 0,781–0,897 | 0,722–0,886 |
| 1,40″ | 0,754–0,873 | 0,697–0,858 |

Ogni valore confronta il rapporto 617/61 in due bande con la stessa apertura e la stessa corona. Tutte le combinazioni strumentali mantengono il rapporto minore in H-alfa dopo aver pareggiato la larghezza della PSF. Il pareggiamento riguarda le larghezze misurate della PSF, con la sensibilità aggiuntiva delle due convoluzioni.

La misura direzionale su stelle di controllo usa aperture spostate della separazione della coppia. Le dispersioni comprendono ali della PSF, residui di fondo ed eventuali contaminanti prossimi. Applicando gli estremi empirici alle due sorgenti, alcuni denominatori diventano compatibili con zero. Il test non produce quindi un limite utile sulla contaminazione per [S II]. Anche gli intervalli del continuo comprendono l'uguaglianza del doppio rapporto. La misura resta da validare con una stima del fondo e delle ali che separi i due contributi. Le curve dei filtri necessarie per il confronto HST/MUSE restano da identificare. [Documentazione dello strumento SOAR Goodman](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1523_2.pdf)

I due rapporti coincidono. Nessuna prova PixInsight o chiusura scientifica.

[Misura strumentale precedente al pareggiamento](../bkl046-ngc1850-goodman-calibrazioni-20261204/README.md)

SHA-256 del rapporto archiviato su H: 150e00f7405cc21bb892d1d10e3032764f031a2372ef2f9d115d1fda3381664f.
