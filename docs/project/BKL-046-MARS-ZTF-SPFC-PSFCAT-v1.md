# BKL-046 · Riscontro dei candidati SPFC con i cataloghi PSF ZTF r

La coppia di immagini Orion e M20 e il campione Gaia XP sono descritti nel [preflight](BKL-046-MARS-ZTF-SPFC-PREFLIGHT-v1.md). Ogni candidato è stato confrontato con il catalogo PSF dell'esatta esposizione. Alle coordinate a base 1 del catalogo è stata applicata la conversione verificata sul WCS SCI. Il filtro conserva una sola controparte per sorgente, esclude i flag di difetto e richiede SNR PSF ≥ 20. [Specifica colonne ZTF](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_explanatory_supplement.pdf#page=81)

| Campo | Riscontri univoci a 0,75, 1,5 e 2,5 px | Distanza mediana | Campione con entrambi gli anelli e apertura integra fino a 7 px |
| --- | ---: | ---: | ---: |
| Orion | 256/256 | 0,385 px | 255 |
| M20 | 311/311 | 0,390 px | 311 |

La crescita dell'apertura misura in DN le stesse sorgenti con raggi da 3 a 7 px. L'apertura a 3 px con anello 8–12 px riproduce i 567 flussi del preflight. La differenza riportata è la mediana di −2,5 log10(apertura/PSF) sullo stesso campione per tutti i raggi e per entrambi gli anelli.

| Anello di fondo | Orion r=3 / r=7 | M20 r=3 / r=7 |
| --- | ---: | ---: |
| 8–12 px | +0,272 / +0,023 mag | +0,174 / +0,040 mag |
| 10–15 px | +0,271 / +0,018 mag | +0,174 / +0,043 mag |

La differenza fra i campi a raggio 3 si riduce da circa 0,098 a 0,017 mag in valore assoluto a raggio 7 con l'anello originale. Ciò impone di fissare lo stesso metodo di misura quando si confronteranno le uscite SPFC con e senza MARS. Il catalogo PSF misura la stessa posa e il confronto lascia aperta l'accuratezza fotometrica esterna. Non vengono applicate correzioni di apertura, zero point o colore.

Il fascicolo interno BKL046-MARS-ZTF-SPFC-psfcat-v1.zip, SHA-256 `178364c379e5344899dc420db3477287e31645e0c5598a38aefeb2e22c0f7009`, conserva entrambi i cataloghi PSF, le misure e i programmi. I due JSON sono stati riprodotti byte per byte dall'archivio sullo storage di progetto. PixInsight è rimasto chiuso e non è stata richiesta alcuna ammissione.
