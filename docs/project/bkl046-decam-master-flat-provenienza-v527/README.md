# Provenienza dei master flat DECam S12 usati da InstCal

Le intestazioni S12 delle sei pose v519 citano tre valori FLATFIL, uno per coppia, e lo stesso STARFIL. Il catalogo pubblico restituisce 23 master candidati nelle tre finestre. Il nome pubblicato in catalogo da solo non dà una corrispondenza. Il campo FILENAME nell'intestazione primaria dei candidati produce invece un solo abbinamento per ciascun FLATFIL dopo avere ricondotto il suffisso di CCD al prodotto multi-HDU.

| FLATFIL | Identificatore MD5 in archivio |
| --- | --- |
| CAL21B_20210905_9b895a8-59462rF_23.fits | 0a5fcd98d7b1eb21bef7d6418dba6b8b |
| DEC21A_20210305_9a0eb83-59281rF_23.fits | edba3dc2e50ce2d3b2cffb1ff9a49494 |
| DEC21A_DB20210415_9a64d45-59320rF_23.fits | fc65ac2523156ff363f4e7bdebf42858 |

Sono stati acquisiti e verificati i tre estratti S12, tutti da 4088 × 2040 pixel. Gli HDU primario e S12 superano CHECKSUM e DATASUM in tutti e tre i casi. La replica rilegge gli estratti e conferma le impronte del riscontro. Il collegamento identifica il prodotto citato, mentre restano aperte la geometria dei master rispetto a InstCal, la composizione dei singoli ingressi e la misura causale del contributo del flat. STARFIL è stato inventariato dalle intestazioni, senza acquisirne il prodotto.

[Guida NOIRLab ai file di calibrazione](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=29)
