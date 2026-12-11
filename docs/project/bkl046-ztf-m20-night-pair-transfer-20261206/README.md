# BKL-046 · Trasferimento tra coppie di notti ZTF su M20

Il confronto usa quattro notti distinte e le stesse 34 stelle Gaia presenti nei controlli catalografici PSF di entrambe le coppie. Per ogni metà spaziale si stima la mediana dei residui dopo lo zero point FITS sulla coppia sorgente. Si sottrae poi quella costante alle stelle della metà opposta nella coppia destinazione. Gli identificativi di verifica sono esclusi da entrambe le stime. Rileggiamo anche il confronto già congelato prima di calcolare il trasferimento. [Definizione ZTF di MAGZP](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=37)

Le celle mostrano il P90 dei residui assoluti, in magnitudini. La differenza è calcolata come trasferimento meno zero point FITS.

| Sorgente → destinazione | Stelle di verifica | FITS | Stima sulla coppia destinazione | Trasferimento | Differenza |
| --- | ---: | ---: | ---: | ---: | ---: |
| 19–22 giugno → 8–9 luglio 2018 | 10 | 0,06816 | 0,04430 | 0,06736 | −0,00081 |
| 8–9 luglio → 19–22 giugno 2018 | 10 | 0,03046 | 0,03110 | 0,04416 | +0,01370 |
| 19–22 giugno → 8–9 luglio 2018 | 24 | 0,07196 | 0,04420 | 0,06316 | −0,00881 |
| 8–9 luglio → 19–22 giugno 2018 | 24 | 0,02348 | 0,02840 | 0,04946 | +0,02598 |

L'esclusione, a turno, di un settore dalla stima sorgente conserva il peggioramento luglio → giugno in tutti e dieci i casi. Per giugno → luglio, il miglioramento si mantiene in otto casi su dieci. I risultati riguardano il trasferimento di una correzione scalare tra queste due coppie, nello stesso campo. Il confronto non assegna una soglia di accettazione scientifica e non include esecuzioni PixInsight.

Il calcolo è riproducibile con Python 3.12 eseguendo verifica.py con il riscontro del dossier BKL046-MARS-ZTF-M20-cataloghi-PSF-20261206 e un nuovo percorso di uscita. Le due esecuzioni hanno entrambe prodotto SHA-256 4e356e8f973d5b42221734117678cb1a95c2e3a5dc33ed71a723a2cb9af566fe. Fonte dei dati fotometrici: ZTF/IPAC.

## Supporto e fonti

Le stelle ammissibili erano 39 per giugno e 50 per luglio. Il loro insieme comune contiene 34 stelle. Le metà sono le due parità dei settori, non regioni contigue. La calibrazione usa il solo termine MAGZP senza coefficiente di colore. Le quattro notti formano due coppie sullo stesso campo e condividono le stelle.

Osservazioni del telescopio Samuel Oschin di Palomar per ZTF. Fotometria PSF elaborata da ZTF/IPAC. Identificazione mediante Gaia DR3, missione ESA con dati elaborati da Gaia DPAC. [ZTF Science Data System](https://doi.org/10.1088/1538-3873/aae8ac) · [Crediti ZTF](https://irsa.ipac.caltech.edu/Missions/ztf.html) · [Crediti Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/)
