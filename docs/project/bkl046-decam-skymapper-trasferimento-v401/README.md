# BKL-046 — Trasferimento di offset DECam e SkyMapper v401

Il protocollo usa le misure archiviate v400 per ricostruire gli offset mediani per esposizione e le stelle di verifica v392 per misurare gli errori. Rimuove l'intera coppia di esposizioni in esame dalla stima e impone almeno due altre coppie nello stesso campo. La verifica fra campi usa le coppie dell'altro campo e misura la sensibilità a quel trasferimento.

**RMS grezzo → corretto, in magnitudini**

| Campo | Esposizione g | Origine offset | g | r | g−r |
| --- | --- | --- | --- | --- | --- |
| NGC1291 | 514178 | Stesso campo | 1,193 → 0,036 | 0,058 → 0,098 | 1,140 → 0,108 |
| NGC1291 | 704234 | Stesso campo | 1,147 → 0,074 | 0,064 → 0,074 | 1,202 → 0,053 |
| NGC1291 | 791385 | Stesso campo | 1,175 → 0,046 | 0,039 → 0,058 | 1,152 → 0,094 |
| NGC253 | 570482 | Stesso campo | Coppie donatrici assenti | — | — |
| NGC1291 | 514178 | Altro campo | 1,193 → 1,479 | 0,058 → 0,175 | 1,140 → 1,306 |
| NGC1291 | 704234 | Altro campo | 1,147 → 1,432 | 0,064 → 0,073 | 1,202 → 1,368 |
| NGC1291 | 791385 | Altro campo | 1,175 → 1,461 | 0,039 → 0,147 | 1,152 → 1,318 |
| NGC253 | 570482 | Altro campo | 0,258 → 1,461 | 0,090 → 0,086 | 0,217 → 1,398 |

Il trasferimento tra esposizioni NGC1291 migliora g e il colore in tutte le coppie e peggiora r in tutte le coppie. Fra campi l'RMS g e g−r peggiora in tutte le coppie. Il colore dipende da entrambi gli offset e va riportato insieme alle singole bande. Le stesse stelle bersaglio ricorrono nelle esposizioni dello stesso campo e le stime riusano alcune esposizioni donatrici. I risultati identificano il limite di un offset comune in questo campione. Per verificare la trasferibilità servono coppie aggiuntive e una verifica indipendente dal campo.

La replica dai riscontri fissati riproduce esattamente il JSON. Analisi offline, zero chiusure scientifiche.
