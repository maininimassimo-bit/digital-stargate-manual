# BKL-046 — Coppie DECam per il controllo esterno v403

La ricerca pubblica dell'archivio NSF NOIRLab usa le sei visite r fissate nel controllo indipendente precedente. Per ciascuna visita cerca coppie InstCal in g dello stesso programma, nel riquadro di puntamento e nei 20 minuti precedenti o successivi. Tutti i sei ancoraggi r compaiono con entrambe le identità SCI/DQ attese. M83 restituisce zero coppie g nelle finestre cercate. NGC1365 restituisce tre candidate per visita r, nove in totale.

Per NGC1365 si fissa la candidata g più vicina per ciascuna visita r. Entrambe le bande hanno 55 s di esposizione. Le interrogazioni HDU e le evidenze r già fissate confermano CCDNUM e dimensioni concordi fra SCI e DQ e fra g e r per N4, N12, S4 e S12. Le chiavi WCS essenziali sono presenti nella SCI di entrambi i filtri.

| Visita r | Visita g scelta | Distanza tra i tempi centrali | CCD con metadati idonei |
| --- | --- | ---: | ---: |
| c4d_230105_021035 | c4d_230105_021159 | 84,30 s | 4 |
| c4d_230108_013439 | c4d_230108_013604 | 85,15 s | 4 |
| c4d_230129_034118 | c4d_230129_034243 | 85,08 s | 4 |

La replica dalle risposte conservate è identica sia per la ricerca sia per i controlli HDU. I pixel della candidata g, l'intersezione WCS effettiva, la disponibilità di stelle SkyMapper e l'accuratezza del trasferimento restano da verificare. Zero chiusure scientifiche.

[Manuale DECam e ricerca in archivio](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=20)
