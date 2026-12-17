# BKL-046 | Prova di trasferimento della correzione differenziale ZTF da M20 a Orione

Il protocollo fissa quattro visite di Orione già archiviate, otto prodotti FITS e le stesse forme, ampiezze e soglie adottate sul campo M20. La prova applica la WCS celeste per confrontare campioni sullo stesso cielo e usa solo i pixel validi con maschera DQ zero in tutte le visite. Delle 1.305 celle geometricamente comuni, 1.185 rispettano il criterio dell'80%. I quattro settori contengono 291, 288, 289 e 317 celle. Entrambe le aperture di iniezione contengono 43 celle valide.

| Modello | Massimo aumento P90 | Minimo trattenuto a 1 DN | 2 DN | 4 DN | 8 DN |
| --- | ---: | ---: | ---: | ---: | ---: |
| Minimi quadrati | 0,00% | 96,03% | 96,04% | 96,03% | 96,04% |
| Huber 1× | 6,69% | 96,15% | 96,53% | 97,22% | 98,10% |
| Huber 0,75× | 7,40% | 96,01% | 96,48% | 97,18% | 98,10% |

Tutti i modelli superano il criterio combinato in tutte le ampiezze su Orione. Il massimo trasferimento osservato tra visite resta sotto 1,57%. Sul campione M20 da 154 celle nessun braccio raggiungeva le soglie a 1 e 2 DN. Il trasferimento usa un campo e quattro notti distinti, sullo stesso CCD08 Q1 e con iniezioni sintetiche. La base di supporto è più ampia su Orione. Una prova a copertura appaiata e un campo su un altro rivelatore servono a isolare l'effetto del supporto. Restano aperti il recupero del flusso su sorgenti reali, il fondo assoluto, il guadagno strumentale e la prova nativa.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando la cartella BKL046-MARS-ZTF-notti-indipendenti-20261206, BKL046-ZTF-Fondo-Residui-M20-Modello-Robusto-20261209, il runtime scientifico NumPy/Astropy e un percorso JSON assente. I FITS e la funzione Huber sono vincolati per SHA-256. [Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html) · [Astropy WCS](https://docs.astropy.org/en/stable/wcs/wcsapi.html)
