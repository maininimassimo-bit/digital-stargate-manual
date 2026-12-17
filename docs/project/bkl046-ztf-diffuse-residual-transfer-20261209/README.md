# BKL-046 — Trasferimento del test sul fondo ZTF a Orione e M20

Si trasferisce il test del Cigno alle quattro visite già archiviate per ciascun campo, mantenendo le coppie del manifest precedente e il codice di stima ancorato con SHA-256. I sedici FITS e i metadati corrispondenti sono verificati. Le coordinate del rivelatore si ricavano dai CRPIX originali IRSA e dai CRPIX dei ritagli. Vengono controllati CRVAL, matrice CD, visita, geometria e accordo tra immagine scientifica e maschera DQ. Orione e M20 condividono CCD08 Q1. Il Cigno usa CCD02 Q4. [Metadati ZTF/IRSA](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)

| Campo | Celle comuni con soglia 80% | Esito |
| --- | ---: | --- |
| Cigno, riscontro di origine | 123 | Supporto inferiore alle 128 celle richieste |
| Orione | 999 | Quattro settori misurati |
| M20 | 0 | Supporto insufficiente anche al 60%, con sette celle |

In Orione, con illuminazione imposta 0,95/1,05, il condizionamento ed entrambi gli errori assoluti dei coefficienti migliorano in 4/4 settori rispetto al disegno con illuminazione uguale. La previsione del contributo iniettato nel settore escluso migliora in 2/4. Per questa previsione, il residuo originale supera il 95° percentile della permutazione in 6/8 combinazioni settore–disegno. Alla soglia primaria i residui affini delle due coppie hanno RMS 2,145 e 0,587 DN. Le correlazioni delle celle adiacenti sono 0,487–0,677. Tra le quattro soglie esplorative la previsione migliora in 6/16 confronti, con celle in parte sovrapposte.

La correlazione osservata e il contrasto di illuminazione imposto riproducono il disaccordo tra stima dei coefficienti ed errore spaziale fuori campione. I residui tra visite comprendono anche cielo, sorgenti e calibrazione. La qualificazione scientifica richiede ancora l’isolamento della covarianza strumentale e una prova nativa con flat e fondo controllati. L’esito di M20 resta formalmente insufficiente.

Per riprodurre, eseguire `trasferisci.py` passando la directory delle visite archiviate, quella della prova del Cigno, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. Le due esecuzioni hanno prodotto SHA-256 `5abad2092d2762264ddcbd7afda9109692c4bb100934aea2496f5479c025fd86`. Nessun avvio di PixInsight o chiusura scientifica.
