# BKL-046 · Orion ZTF, esito congiunto su forma e fotometria

Il confronto rilegge gli stessi 57 e 47 identificativi Gaia dalle due parità di settore del precedente controllo. Per ogni stella, in ciascuna coppia di notti, confronta il residuo assoluto del momento PSF e i residui frazionari di flusso a 3 e 7 pixel. Le scale sono quelle già stimate nelle porzioni di addestramento. L'analisi riproduce prima i P90 congelati e non ristima le scale.

Un esito congiunto richiede che tutti e tre gli errori siano strettamente minori del riferimento per la stessa stella. La colonna finale richiede che ciò valga in entrambe le coppie.

| Controllo | Parità di addestramento | Stelle | Esiti congiunti nella prima coppia | Esiti congiunti nella seconda coppia | Stesse stelle in entrambe |
| --- | ---: | ---: | ---: | ---: | ---: |
| Senza filtro | 0 | 57 | 6 | 7 | 1 |
| Senza filtro | 1 | 47 | 5 | 9 | 0 |
| Kernel nominale | 0 | 57 | 4 | 6 | 0 |
| Kernel nominale | 1 | 47 | 4 | 12 | 1 |

Il P90 dei momenti diminuisce in ciascuno dei quattro confronti rispetto a entrambi i riferimenti. Questo segno si mantiene in tutte le omissioni di una stella tranne due omissioni nella seconda coppia, parità 0, rispetto al caso senza filtro. Il P90 del flusso a 3 pixel non migliora in alcuno dei quattro confronti rispetto al caso senza filtro. Nessuna stella migliora tutte e tre le misure in entrambe le coppie rispetto a entrambi i riferimenti.

Le quattro notti condividono campo e stelle. I conteggi e le omissioni sono descrittivi e non stabiliscono soglie d'accettazione. Nessuna esecuzione nativa o chiusura scientifica. [Dati e crediti ZTF](https://irsa.ipac.caltech.edu/Missions/ztf.html) · [Dati e crediti Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/)

Per riprodurre, eseguire verifica.py con Python 3.12 passando il riscontro di BKL046-MARS-ZTF-notti-indipendenti-20261206, quello di BKL046-MARS-ZTF-Orion-supporto-inter-notti-20261206 e un nuovo percorso di uscita. Le due uscite hanno SHA-256 3014ba53f1a0f208825c6c697f52838ae0bf3ddd09c84fbcfea8767029a289de.