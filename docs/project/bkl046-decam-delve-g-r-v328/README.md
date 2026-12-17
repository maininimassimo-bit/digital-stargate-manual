# BKL-046 · Riscontro DECam g/r con DELVE DR2 (v328)

Il TAP NOIRLab non ha restituito una risposta entro il limite. Ho usato due partizioni Parquet DELVE DR2 della distribuzione HATS registrata presso NAVO. Ho verificato la copertura HEALPix dei coni Gaia e applicato gli stessi tagli geometrici e fotometrici congelati. I file grezzi restano archiviati con SHA-256 nel manifest di trasporto.

| Campo | Stelle Gaia richieste | Associazioni accettate | Stelle con entrambe le esposizioni DELVE distinte dalle pose di prova |
|---|---:|---:|---:|
| NGC 1291 | 18 | 16 | 0 |
| NGC 253 | 12 | 9 | 9 |

Per NGC 253, l'uso diretto del punto zero degli header dà scarti mediani DECam−DELVE di +0,049 mag in g, +0,147 in r e −0,096 nel colore. L'RMS sul colore è 0,094 mag. Ogni magnitudine DELVE proviene dall'esposizione migliore nella sua banda secondo il catalogo. Ho usato le magnitudini osservate senza sottrarre l'estinzione galattica.

Per NGC 1291, tutte le corrispondenze accettate riusano almeno una delle pose r del pilota. Nelle nove corrispondenze in cui la posa g DELVE è invece distinta dalle tre pose g del pilota, le mediane DECam−DELVE sono −1,345, −1,303 e −1,314 mag nelle coppie N27, N18 e N31. Questa verifica secondaria sulla singola banda conferma che lo scarto in g riscontrato in v327 si osserva anche con un catalogo e un'esposizione differenti. Le tre coppie riusano le stesse sorgenti. La sovrapposizione in r esclude un confronto indipendente del colore per NGC 1291. Il campione NGC 253 resta privo di coefficienti XP.

Replica identica byte per byte. Sette famiglie scientifiche restano incomplete. Il test non identifica la causa dello scarto o una calibrazione assoluta trasferibile.

Fonti: [DELVE DR2](https://doi.org/10.3847/1538-4365/ac78eb), [servizio HATS registrato presso NAVO](https://vao.stsci.edu/directory/getRecord.aspx?id=ivo%3A%2F%2Fdata.lsdb%2Fuw%2Fdelve_dr2).
