# Master bias citati dalle pose InstCal DECam S12

Le sei pose v519 citano tre BIASFIL, uno per coppia. Nelle finestre temporali associate l'archivio restituisce 34 master zero pubblici. Nei candidati il campo FILENAME della primaria associa in modo univoco a ciascun BIASFIL un prodotto archivistico.

| BIASFIL | Identificatore MD5 in archivio |
| --- | --- |
| CAL21B_20210905_9b895a8-59462Z_23.fits | d6d9d877c156d08a0153a416babf12d7 |
| DEC21A_20210305_9a0eb83-59281Z_23.fits | 8171fdaacfaf6b1c62e699f428a941ab |
| DEC21A_DB20210415_9a64d45-59320Z_23.fits | b4cb1be5e07745058ee57e175a9aad48 |

I tre estratti contengono l'HDU primario e S12. Tutti superano CHECKSUM e DATASUM in entrambi gli HDU. Gli array del CCD 23 misurano 4088 × 2040 pixel. Le repliche di catalogo, alias ed estrazione coincidono byte per byte.

La corrispondenza identifica l'ingresso additivo dichiarato da InstCal. Dimensioni ed etichette del rivelatore sono evidenza limitata per la registrazione pixel a pixel. Restano da verificare la geometria del bias e il suo contributo quantitativo separato. Nessuna prova PixInsight.
