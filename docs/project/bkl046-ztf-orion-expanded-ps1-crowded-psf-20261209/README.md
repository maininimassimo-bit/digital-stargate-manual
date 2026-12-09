# BKL-046 | Catalogo PS1 esteso per le coppie di Orione

La nuova query pubblica PS1 DR2 porta il raggio da 0,185° a 0,335°. Le 2.000 righe della precedente query sono presenti e identiche fra le 6.509 della nuova risposta. I candidati sono limitati a 1.190″ dal centro, con 16″ di margine nominale per il controllo dei vicini. Le quattro immagini ZTF, le maschere, i criteri delle coppie, le larghezze e gli zeri restano invariati.

| Separazione | Candidate | Complete in tutte le visite e a tutte le larghezze |
| --- | ---: | ---: |
| 2–3″ | 1 | 1 |
| 3–4,5″ | 5 | 4 |
| 4,5–6″ | 7 | 5 |
| Totale | 13 | 10 |

Si recuperano tutte le tre coppie del banco precedente. Tre delle nuove candidate falliscono la maschera. La soglia congelata di 12 coppie e tre in ciascuna fascia resta non soddisfatta. Sulle dieci coppie, per il fattore 0,90 la mediana dell'errore assoluto del totale scende da 0,0883 a 0,0281 mag con lo zero specifico. Per il fattore 1,10 scende da 0,1229 a 0,0455 mag. Il valore nominale è 0,0268 mag. I valori sono descrittivi e ottenuti come mediane delle quattro partizioni di calibrazione. Non qualificano il trasferimento alle coppie affollate.

L'archivio contiene il CSV originale e l'impronta del payload. Con OPENBLAS_NUM_THREADS=1, eseguire misura.py con Python -I -S -B passando Orion-Poisson-GLS/fonti, Orione-Coppie-PS1-PSF, M20-Coppie-PS1-Osservate, Orion-PSF-Stelle-Reali, Orione-PSF-Zero-Differenziale e un nuovo output. acquisisci.py ripete la query in una nuova directory con lo stesso protocollo; misura.py riproduce il risultato sul CSV congelato. [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
