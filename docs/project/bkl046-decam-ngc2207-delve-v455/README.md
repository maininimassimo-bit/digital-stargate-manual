# BKL-046 — Controllo DELVE DR2 su NGC2207

DELVE DR2 copre 294 delle 303 stelle Gaia XP già fissate. Sono state valutate le notti del 2023-04-08, 2024-03-31 e 2024-04-27, successive alla diffusione di DELVE DR2 nel 2022. Gli offset sono stimati sui tre CCD donatori con SkyMapper trasferito al sistema DECam. DELVE è usato esclusivamente per misurare i residui sul quarto CCD. Le immagini del confronto sono distinte per data. La fotometria DELVE fuori dall'area DES usa ATLAS Refcat2, legato a PS1 a queste declinazioni, quindi può condividere parte della calibrazione con le riduzioni DECam. [Articolo DELVE DR2](https://arxiv.org/abs/2203.16565) · [Catalogo DELVE su NOIRLab](https://datalab.noirlab.edu/data/delve)

| RMS rispetto a DELVE (mag) | Dati grezzi | Correzione storica in g | Correzione a due bande |
| --- | ---: | ---: | ---: |
| g | 0,013–0,033 | 0,112–0,135 | 0,015–0,048 |
| r | 0,053–0,079 | 0,053–0,079 | 0,013–0,027 |
| g−r | 0,051–0,090 | 0,166–0,206 | 0,019–0,053 |

Con la traccia centrale, la correzione a due bande migliora tutte e tre le metriche in 12/12 verifiche rispetto alla correzione storica. Rispetto alle misure grezze, migliora r in 12/12, g−r in 11/12 e g in 3/12. Variando la lettura delle bande SkyMapper, il miglioramento simultaneo rispetto ai dati grezzi varia da 2/12 a 6/12. La banda g grezza è già vicina a DELVE e i dati non sostengono l'applicazione automatica della correzione a entrambe le bande. Le stesse stelle ricorrono nelle tre notti. Calibrazione assoluta generale e prova nativa restano aperte.

Per l'estensione DES, la ricerca dei prefissi dei file nell'archivio a singola epoca ha trovato entrambe le esposizioni di NGC300 e NGC55. La presenza dei file documenta il rischio di riutilizzo. Per verificare l'indipendenza della fotometria DES DR2 serve la genealogia delle coadd pertinenti. La query e la risposta sono allegate. [Archivio DES a singola epoca](https://datalab.noirlab.edu/sia/des_dr2_se)

