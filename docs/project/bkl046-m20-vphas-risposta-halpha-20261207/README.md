# BKL-046 · Segnale di riga nella sottrazione VPHAS+ NB_659/r

Il controllo usa la curva VPHAS+ NB_659 e la curva OmegaCAM r_SDSS pubblicate da SVO. Per ciascuna banda integra un continuo Fλ proporzionale a λ^α e valuta la risposta alle righe Hα e [N II] come righe strette. Le risposte sono normalizzate alle integrali CALSPEC di Vega e ai punti zero degli header, riferiti all'esposizione. Il modello prevede quanta riga verrebbe sottratta usando r per stimare il continuo. Confronta la sottrazione alla scala del continuo sintetico e quella con le quattro pendenze osservate a confidenza 90.

Per Hα sola, continuo piatto e velocità zero, sottrarre r alla scala del continuo rimuove circa l'8,0% di Hα in NB_659. Usando le pendenze empiriche, il modello rimuove circa l'8,9–12,2%. Nei 162 scenari con velocità fino a ±100 km/s, pendenze del continuo −2, 0 e +2, tre rapporti [N II]/Hα e traslazione illustrativa di NB_659 fino a ±10 Å, gli intervalli sono 7,0–10,2% e 8,6–14,4%. SVO assegna codici di rivelatore diversi alle due curve. Il calcolo conserva sia il peso fotonico per entrambe sia i pesi indicati nei metadati e usa la stessa convenzione per la risposta della sorgente e per Vega.

Gli intervalli quantificano una sensibilità del modello. Mancano la risposta effettiva dei singoli segmenti sul campo e una misura indipendente della composizione spettrale spaziale. Una frazione di flusso sottratto non predice da sola il cambiamento di una correlazione di rango. Il criterio scientifico resta aperto. I replay alle risoluzioni di integrazione previste e le due ricostruzioni del rapporto sono verificati.

Per riprodurre, salvare Halpha.xml, r_SDSS.xml, vega.fits e i due rapporti JSON indicati dal programma accanto a modello.py. Eseguire `python -I -S -B modello.py <runtime-astropy>`. I file con impronte sono inclusi nell'archivio H/K.

- [Profilo SVO VPHAS+ NB_659](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=Paranal%2FOmegaCAM.Halpha)
- [Profilo SVO OmegaCAM r_SDSS](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=Paranal%2FOmegaCAM.r_SDSS)
- [STScI CALSPEC](https://www.stsci.edu/hst/instrumentation/reference-data-for-calibration-and-tools/astronomical-catalogs/calspec)
- [Drew et al., risposta dei segmenti NB_659](https://doi.org/10.1093/MNRAS/STU394)
- [Pendenze osservate](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/2204369678c3ee85847617ad5aecd2b80fb0fae9)
