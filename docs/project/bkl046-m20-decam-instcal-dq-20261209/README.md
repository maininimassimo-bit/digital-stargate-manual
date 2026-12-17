# BKL-046 — campioni InstCal nelle lacune ZTF di M20

Sono state verificate nove coppie DECam r InstCal con immagine e maschera DQ, da tre notti. Gli hash dei FITS sono verificati contro i manifest di acquisizione. Il controllo collega EXPNUM, filtro, durata, coppia di prodotti, identificativo del CCD e WCS. In alcuni FITS il WCS della maschera ha uno scarto intero di un pixel rispetto alla scienza. L'indice della maschera viene quindi calcolato dal suo WCS e confrontato con la traslazione prevista. [Campioni celesti dalle pose ZTF](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/46ab621089d087ec27f0a072ed36a01663cb0a8e)

| Supporto finito, DQ zero | Saturazione ZTF (40) | Alone ZTF (54) |
| --- | ---: | ---: |
| Quattro pixel in almeno una posa | 34 | 54 |
| Riquadro 6 × 6 in almeno una posa | 33 | 53 |
| Riquadro 6 × 6 in almeno due pose | 31 | 53 |
| Riquadro 6 × 6 in almeno due notti | 30 | 53 |

Delle tre pose grezze del controllo precedente è stata verificata nei dati locali una sola controparte InstCal completa, EXPNUM 320505, che copre 19 punti del gruppo saturato e 53 del gruppo alone con riquadri DQ zero. La ricerca NOIRLab per nome ha trovato peso e maschera per il token 140606_052442, senza immagine InstCal nello stesso risultato. Per il token dec050439 restituisce il RAW. La ricerca per intervallo orario restituisce zero righe anche per un controllo noto positivo e quindi non prova l'assenza di prodotti. [Documentazione dell'archivio NOIRLab](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html)

Le due repliche restituiscono JSON identici. Le misure si limitano a copertura, finitezza e DQ. La DQ zero non attesta assenza di luce diffusa o comparabilità fotometrica. Restano da qualificare risposta locale, PSF, fondo e trasferimento tra bande strumentali. Zero avvii nativi e zero chiusure scientifiche.