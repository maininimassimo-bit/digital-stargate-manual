# BKL-046 · Estensione spaziale dello scarto F660N nei FLC ACS di N11B

Sugli stessi otto FLC MAST, sono state valutate 169 aperture da 1,20″ su un reticolo attorno a t30, con seeing aggiunto da 1″. Le 87 aperture riportate nella mappa hanno almeno l'80% di copertura comune nella selezione DQ. Le celle grigie rappresentano copertura insufficiente e il cerchio bianco indica t30. La scala di colori è comune alle due bande.

| Banda | Minimo del rapporto visita 02 / 01 | Mediana | Massimo | Rapporto separato al centro scientifico |
|---|---:|---:|---:|---:|
| F658N | 1,056 | 1,065 | 1,072 | 1,058 |
| F660N | 1,363 | 1,894 | 2,323 | 1,639 |

La posizione al centro scientifico usa la stessa apertura da 1,20″ e si trova fuori dal reticolo illustrato. Il rapporto F660N è maggiore di uno in tutte le aperture con copertura accettata. Confrontando i quadranti esclusi dal fit uno alla volta, un modello con solo fattore moltiplicativo dà in F660N un residuo RMS medio di 0,287 volte la mediana della visita 01. Il modello additivo dà 0,188 e quello affine 0,181. In F658N il solo fattore moltiplicativo dà 0,0030. La migliore previsione tra i modelli testati riguarda il campione selezionato e lascia aperta l'origine strumentale o osservativa.

I due filtri sono nelle configurazioni nominali ACS. I FITS ricalibrati indicano lo stesso riferimento di flat per ciascuna banda nelle due visite. La geometria del rivelatore e il riferimento dark differiscono. [Manuale strumenti ACS](https://hst-docs.stsci.edu/acsihb/chapter-3-acs-capabilities-design-and-operations/3-5-acs-quick-reference-guide).

Eseguire verifica.py con una directory nuova, i runtime Astropy/NumPy e SciPy e la radice dell'archivio. Usare grafico.py con il JSON e Matplotlib per riprodurre la mappa. Nessuna prova nativa eseguita.