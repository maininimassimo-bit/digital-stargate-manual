# BKL-046 · Orion ZTF, rapporto fra le aperture stellari

Sulle stesse 57 e 47 stelle Gaia delle due metà di verifica, ho misurato la differenza di concentrazione fra trattamento e riferimento. La misura in millimagnitudini è −2500 log₁₀ del rapporto fra le due aperture appaiate. Un fattore di scala comune ai due raggi si cancella. Le due aperture restano a 3 e 7 pixel e usano i flussi già misurati sul supporto comune. La verifica non ha ristimato scale, kernel o coorte.

| Settori di addestramento | Coppia | Stelle | P90 assoluto senza filtro, mmag | P90 assoluto nominale, mmag | P90 assoluto empirico, mmag |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | 2018-09-04 / 2018-11-25 | 57 | 101,19 | 107,21 | 40,52 |
| 0 | 2018-12-28 / 2019-01-07 | 57 | 26,09 | 33,52 | 23,80 |
| 1 | 2018-09-04 / 2018-11-25 | 47 | 95,09 | 101,23 | 40,82 |
| 1 | 2018-12-28 / 2019-01-07 | 47 | 23,69 | 31,84 | 23,84 |

Il P90 della differenza di concentrazione diminuisce rispetto al kernel nominale in tutti e quattro i confronti e rispetto alle immagini senza filtro in tre. Lo stesso miglioramento rispetto alle immagini senza filtro compare in entrambe le coppie per 34 stelle su 57 e 26 su 47. Nel precedente controllo il P90 dei residui fotometrici a raggio 3 pixel, calcolato con scale stimate separatamente, non migliorava in alcun confronto con le immagini senza filtro. La concentrazione e i residui fotometrici assoluti misurano effetti diversi.

I numeri si riferiscono a coppie di notti sullo stesso campo e alle medesime stelle. Non definiscono numerosità indipendenti né soglie di accettazione. La differenza di concentrazione è una diagnostica da aggiungere alle misure separate su forma, flusso e fondo quando saranno disponibili le esportazioni della prova nativa. Il risultato rimane offline e non cambia il ruolo di M20 come controllo negativo della copertura.

Per riprodurre usare Python 3.12. Eseguire `verifica.py` con il riscontro di BKL046-MARS-ZTF-notti-indipendenti-20261206, quello di BKL046-MARS-ZTF-Orion-esito-congiunto-20261206, il metodo `collauda-flusso.py` di BKL046-MARS-ZTF-kernel-empirico-20261206 e un nuovo percorso di uscita. I tre ingressi devono rispettare gli SHA-256 nel verificatore.

Le esposizioni ZTF provengono da IRSA. Il campione usa dati della missione ESA Gaia elaborati dal consorzio DPAC, finanziato dalle istituzioni nazionali partecipanti al Gaia Multilateral Agreement. [Archivio ZTF](https://irsa.ipac.caltech.edu/Missions/ztf.html) · [Crediti e citazioni Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/)

Analisi precedenti sulla stessa coorte. [Forma e fotometria appaiata](../bkl046-ztf-orion-joint-metrics-20261206/README.md) · [Omissione dei settori](../bkl046-ztf-orion-sector-omission-20261206/README.md)
