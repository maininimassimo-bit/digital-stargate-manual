# BKL-046 | Le sei pose J-PLUS riprocessate in DR4

Due interrogazioni SIAP DR4 ridotte, centrate separatamente sulle sorgenti 567 e 626 con SIZE=0.01 gradi, restituiscono gli stessi sei identificativi nelle bande J0378 e J0395. La regione di ricerca più ampia interseca anche campi del 23 marzo e 17 aprile 2021. Le interrogazioni puntuali sulle sorgenti restituiscono soltanto le sei pose del 30 dicembre 2019. I nomi di acquisizione coincidono con quelli DR2 a parità di orario, camera e indice, con versione di riduzione v202505 al posto di v202006. [Archivio CEFCA DR4](https://archive.cefca.es/catalogues/jplus-dr4)

Il campo Image_FileSize annuncia 103023000 byte per ciascuna posa. Gli HTTP FITS completi misurano da 75741120 a 100238400 byte. L’ultima estensione termina esattamente a EOF, il filtro e l’ora concordano con i metadati SIAP, e CHECKSUM e DATASUM sono validi in tutte le 30 HDU. I sei FITS effettivi sono archiviati su H con SHA-256 nel manifest. Il problema dei checksum osservato in DR2 non compare in questi FITS DR4.

Per DR4 i pixel di cielo richiedono la coppia (MASKED_PIXELS, MASK_MODEL) pari a (0,0). Nei nuclei si osserva anche (64,320), ammessa condizionatamente. Il confronto usa le stesse coordinate, annuli e raggi di DR2. L’interpretazione della maschera resta empirica.

| Raggio | Tre coppie DR4, mag | Dispersione DR4, mag | Dispersione DR2, mag |
| --- | --- | ---: | ---: |
| 1,50″ | +0,227 / +0,098 / +0,309 | 0,106 | 0,097 |
| 2,25″ | +0,357 / −0,011 / +0,419 | 0,232 | 0,213 |
| 3,00″ | +0,475 / +0,080 / +0,428 | 0,216 | 0,180 |

La differenza massima rispetto alle nove misure DR2 corrispondenti è 0,052 mag. La dispersione resta simile nelle due riduzioni, su dati di una sola notte. Resta aperto il confronto con una notte indipendente e nessun criterio scientifico viene chiuso da questa prova. [Riscontro precedente DR2](../BKL046-JPLUS-pose-62598-20261203/README.md)
