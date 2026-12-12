# BKL-046 · NGC 1850, copertura e luminosità dei controlli MUSE

La verifica riproduce tutte le righe della selezione congelata entro una magnitudine G. Esamina poi la copertura anche fuori da quel limite, lasciando invariati raggio, isolamento, esclusione delle stelle del fit, centratura e requisito dei 25 pixel finiti. L’ampliamento serve a capire quanto distano i controlli disponibili dal requisito fissato.

| Differenza massima rispetto alla magnitudine G della 617 | Controlli con supporto in almeno due visite | Controlli con supporto in tutte e quattro |
| --- | ---: | ---: |
| 1,0 | 0 | 0 |
| 1,5 | 3 | 1 |
| 2,0 | 11 | 4 |
| 2,5 | 14 | 7 |
| 3,0 | 19 | 12 |
| Senza limite di magnitudine | 21 | 13 |

Il candidato con copertura comune più vicino è Gaia DR3 4661271076629288576, con G 16,156 contro G 17,494 per la 617. La differenza di 1,339 magnitudini lo colloca fuori dalla selezione congelata. Il rapporto conserva le coordinate per visita dei tre candidati più vicini, per verificare in seguito se la copertura vale anche nei ritagli spettrali. In questa analisi si misura soltanto il supporto nel continuo a 517–519 nm.

L’indice VizieR identifica lo spettro individuale 617 come ngc1850id000000617.fits. Le richieste ai link di scaricamento e visualizzazione del catalogo hanno restituito HTTP 404. Il file rimane da acquisire per un confronto indipendente. [Indice VizieR per la sorgente](https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FMNRAS%2F518%2F1505%2Flist&ID=617&-out.all)

Per ripetere il conteggio usare verifica.py con la radice dell’archivio coordinatore, le dipendenze Astropy/NumPy, le dipendenze SciPy e un output nuovo. Le due repliche producono la stessa matrice dei candidati. Nessuna prova PixInsight è stata eseguita.

[Selezione congelata nelle quattro visite](../bkl046-ngc1850-muse-controlli-visite-estese-20261203/README.md)
